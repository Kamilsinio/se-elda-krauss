"""Regresje dekodera Vijeo i transakcji HMI. Wyłącznie rzeczywisty ST w modelu offline."""
import csv
import unittest

from check_plc_robot import config, context, plant
from plc_station_main import MainCell


# Kanały PLC według numeru obiektu, znak ujemny oznacza kierunek negative.
CHANNELS = {
    111: {13: 1, 10: 5, 8: -5, 9: 6, 2: -6, 3: 7, 5: -7, 7: 8, 6: -8, 12: 9, 11: -9},
    112: {11: 2, 12: -2, 9: 4, 10: -4, 3: 10, 2: -10, 6: 11, 5: -11, 8: 12, 7: -12},
    113: {12: 3, 3: 13, 2: -13, 6: 14, 5: -14},
    201: {2: 1, 1: 2, 4: 3, 5: 4},
}


def expected(page, number, label):
    if page in (1, 3):
        return {("manualSelect" if number == 1 else "manualReset", True)}
    if 121 <= page <= 124:
        return {("setupReload" if number == 9 else "setupApply", page - 120)}
    if page in CHANNELS:
        channel = CHANNELS[page][number]
        prefix = "immManual" if page == 201 else "stationManual"
        direction = "positive" if channel > 0 else "negative"
        return {(prefix + "." + direction, abs(channel))}
    valve = int(label.split()[0][1:])
    if valve <= 505:
        return {("manual.cylHome" if "HOME" in label else "manual.cylWork", valve - 500)}
    result = {("manual.vacValid", valve - 508)}
    if "Załącz" in label:
        result.add(("manual.vacHold", valve - 508))
    if "Przedmuch" in label:
        result.add(("manual.blowReq", valve - 508))
    return result


def decoded(hmi):
    fields = {"stationManual": ("positive", "negative"), "immManual": ("positive",),
              "manual": ("cylHome", "cylWork", "vacValid", "vacHold", "blowReq")}
    commands = {k for k in ("manualSelect", "manualReset", "setupReload", "setupApply") if hmi[k]}
    return {(k, hmi[k]) for k in commands} | {
        (block + "." + key, i) for block, keys in fields.items() for key in keys
        for i, on in hmi[block][key].items() if on}


class ManualFrameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cell = MainCell()

    def setUp(self):
        self.reader = self.cell.r.instance("FB_VijeoRead")
        self.reader.v.update(self.cell.g)
        self.hmi = self.cell.r.value("ST_RobotHmiV2")
        self.cell.g["GVL_Robot"]["Cfg"].update(hmiTimeout=100, manualHoldTimeout=50)

    def scan(self, seq, code, panel=112, group=2, *, valid=True):
        self.cell.publish_manual_frame(panel, group, code, seq)
        self.reader.run(Hmi=self.hmi)
        self.assertEqual(self.cell.g["GVL_HMI"]["diManualFrameAck"] & 0xFFFFFFFF,
                         self.cell.g["GVL_HMI"]["diManualFrame"] & 0xFFFFFFFF)
        self.assertEqual(self.hmi["manualFrameValid"], valid, (seq, panel, group, code))
        self.assertEqual(self.cell.g["GVL_Station"]["ManualFrameReady"], valid)
        if not valid:
            for name in ("stationManual", "immManual"):
                for direction in ("positive", "negative"):
                    self.assertFalse(any(self.hmi[name][direction].values()))
            for name in ("cylWork", "cylHome", "vacValid", "vacHold", "blowReq"):
                self.assertFalse(any(self.hmi["manual"][name].values()))
            for name in ("manualSelect", "manualReset", "setupApply", "setupReload"):
                self.assertFalse(self.hmi[name])

    def test_replay_skip_delayed_release_and_duplicate(self):
        self.scan(16, 0)
        self.scan(17, 256)
        self.assertTrue(self.hmi["stationManual"]["positive"][12])
        self.scan(18, 0)
        self.scan(17, 256, valid=False)  # stary WORK
        self.scan(19, 256, valid=False)  # wymagane zwolnienie
        self.scan(20, 0)
        self.scan(22, 256, valid=False)  # brak próbki 21
        self.scan(21, 0, valid=False)
        self.scan(22, 256, valid=False)
        self.scan(23, 0)
        self.scan(24, 256)
        self.scan(24, 256)  # kolejny skan PLC tej samej próbki HMI
        self.scan(24, 0, valid=False)  # inna treść z tym samym numerem
        self.scan(25, 256, valid=False)
        self.scan(26, 0)
        self.scan(27, 256)
        self.assertTrue(self.hmi["stationManual"]["positive"][12])

    def test_wrap_and_neutral_resynchronization_after_restart(self):
        self.scan(253, 256, valid=False)
        self.scan(254, 0)
        self.scan(255, 256)
        self.scan(1, 256)
        self.assertTrue(self.hmi["stationManual"]["positive"][12])
        self.scan(128, 0)  # +127 w kierunku rosnącym
        self.scan(1, 0, valid=False)  # +128 w cyklu modulo 255
        for n in range(2, 9):
            self.scan(n, 256, valid=False)
        self.scan(9, 0)
        self.scan(10, 256)
        self.assertTrue(self.hmi["stationManual"]["positive"][12])

    def test_held_command_cannot_change_owner_direction_or_panel(self):
        self.scan(1, 0)
        self.scan(2, 256)
        self.scan(3, 16, valid=False)
        self.scan(4, 16, valid=False)
        self.scan(5, 0)
        self.scan(6, 16)
        self.scan(7, 32, valid=False)
        self.scan(8, 0)
        self.scan(9, 1, 115, 5, valid=False)
        self.scan(10, 0, 115, 5)
        self.scan(11, 1, 115, 5)
        self.assertTrue(self.hmi["manual"]["cylWork"][1])
        self.scan(12, 3072, 115, 5, valid=False)

    def test_illegal_pairs_extra_channels_and_read_only_panel(self):
        cases = ((111, 1, (2, 3, 5, 4096)), (112, 2, (12, 272, 1024)),
                 (113, 3, (2, 3, 64)), (114, 4, (1, 2, 4, 8)),
                 (115, 5, (3, 3 << 8, 3073, 5 << 10)), (201, 6, (2, 3, 20, 128, 256)),
                 (1, 7, (3, 4, 20)), (3, 7, (0, 2, 21, 23)), (124, 7, (7, 19, 22)))
        n = 0
        for panel, group, bad in cases:
            neutral = {3: 20, 124: 16}.get(panel, 0)
            for code in bad:
                self.scan(n + 1, neutral, panel, group)
                self.scan(n + 2, code, panel, group, valid=False)
                n += 2
        self.scan(n + 1, 0)
        self.scan(0, 256, valid=False)
        self.scan(n + 2, 0)
        self.scan(256, 256, valid=False)  # ustawiony bit znaku DINT

    def test_blow_is_one_owner_and_group_seven_is_one_shot(self):
        for i in range(5):
            self.scan(2 * i + 1, 0, 115, 5)
            self.scan(2 * i + 2, 3 << (10 + 2 * i), 115, 5)
            for name in ("vacValid", "blowReq"):
                self.assertEqual([k for k, v in self.hmi["manual"][name].items() if v], [i + 1])
            self.assertFalse(any(self.hmi["manual"]["vacHold"].values()))
        self.scan(11, 12, 123, 7)
        self.scan(12, 14, 123, 7)
        self.assertEqual(self.hmi["setupReload"], 3)
        self.scan(13, 14, 123, 7)
        self.assertEqual(self.hmi["setupReload"], 0)
        self.scan(14, 13, 123, 7, valid=False)
        self.scan(15, 12, 123, 7)
        self.scan(16, 13, 123, 7)
        self.assertEqual(self.hmi["setupApply"], 3)

    def test_all_66_channels_match_the_independent_control_map(self):
        with (self.cell.r.root / 'tools/vijeo_controls.csv').open(encoding='utf-8', newline='') as f:
            controls = list(csv.DictReader(f, delimiter=';'))
        self.assertEqual(len(controls), 66)
        seq = 254
        for row in controls:
            page, group, code = (int(row[i]) for i in ('panel', 'grupa', 'kod'))
            number = int(row['obiekt'].removeprefix('Commutateur'))
            base = 20 if page == 3 else (page - 120) * 4 if 121 <= page <= 124 else 0
            target = expected(page, number, row['opis'])
            for value, wanted in ((base, set()), (code, target),
                                  (code, set() if group == 7 else target), (base, set())):
                seq = seq % 255 + 1
                self.scan(seq, value, page, group)
                self.assertEqual(decoded(self.hmi), wanted, row)

    def test_v509_neutral_release_completes_blow(self):
        self.cell.g['GVL_Robot']['Cfg'].update(hmiTimeout=3000, manualHoldTimeout=500)
        self.seq = 254
        self.assertEqual(self.blow(0), (0, True))

    def test_v509_link_loss_aborts_blow(self):
        self.cell.g['GVL_Robot']['Cfg'].update(hmiTimeout=3000, manualHoldTimeout=500)
        self.seq = 254
        self.assertEqual(self.blow(None), (60, False))

    def blow(self, release):
        runtime = self.cell.r
        manual = runtime.instance("FB_RobotManual")
        gripper = runtime.instance("FB_RobotGripper")
        inputs = plant(runtime)
        sensors = dict(CylIn=inputs["cylinders"], VacIn=inputs["vacuum"])
        cfg = config(runtime)["gripper"]
        cfg.update(blowTime=300, releaseTimeout=600)  # Wyłącznie model w ms.

        def scan(code, new_sample=True):
            if new_sample:
                self.seq = self.seq % 255 + 1
                if code is None:
                    self.cell.g["GVL_HMI"]["diManualFrame"] = 0
                else:
                    self.cell.publish_manual_frame(115, 5, code, self.seq)
            hmi = self.hmi
            self.reader.run(Hmi=hmi)
            ack = {i: gripper.v["Vac"][i]["blowAck"] for i in range(1, 6)}
            manual.run(Cmd=hmi["manual"], ActivePanel=115, FrameValid=hmi["manualFrameValid"],
                       Permit=True, BlowAck=ack, **sensors)
            commands = {k: manual.v[k] for k in ("CylHome", "CylWork", "VacValid", "VacHold", "BlowReq")}
            gripper.run(Cfg=cfg, Session=True, Permit=True, **sensors, **commands)
            return gripper.v["Vac"][1]

        scan(0)
        for i in range(9):
            scan(3072, i == 0)  # V509, Commutateur16, jedna próbka przez 9 skanów po 10 ms.
        if not gripper.v["Vac"][1]["blow"]:
            raise RuntimeError("Nie przygotowano przedmuchu V509")
        trace = [scan(release).copy()]
        trace.extend(scan(0, i % 10 == 0).copy() for i in range(50))
        return trace[-1]["faultCode"], any(row["blowAck"] and row["blowResult"] == 1 for row in trace)


    def test_retired_keys_return_explicit_denial_without_effect(self):
        r = self.cell.r
        fb = r.instance("FB_RobotHmi")
        args = dict(Hmi=self.hmi, Context=context(r), DataValid=True, GenerationValid=True, Timeout=500)
        link = self.hmi["link"]
        link.update(uiHmiHeartbeat=1)
        fb.run(**args)
        link["xArmReq"] = True
        fb.run(**args)
        self.assertTrue(link["xArmed"])
        link["xArmReq"] = False
        keys = ["modeManual", "resetFaults"]
        keys += [f"station{i}Param{op}" for op in ("Apply", "Reload") for i in range(1, 5)]
        for i, key in enumerate(keys, 1):
            req = self.hmi["cmd"][key]
            req.update(udiSessionId=link["udiSessionId"], udiRequestId=i, xReq=True)
            fb.run(**args)
            rsp = self.hmi["rsp"][key]
            self.assertTrue(rsp["xAck"], key)
            self.assertEqual((rsp["uiResult"], rsp["uiReason"]), (2, 130))
            self.assertIn("diManualFrame", rsp["sReason"])
            self.assertEqual((rsp["udiSessionId"], rsp["udiRequestId"]), (link["udiSessionId"], i))
            self.assertFalse(fb.v["Pending"])
            self.assertFalse(fb.v["StationKey"])
            self.assertFalse(fb.v["Cmd"]["manual"] or fb.v["Cmd"]["reset"])
            req["xReq"] = False
            fb.run(**args)
            self.assertFalse(self.hmi["rsp"][key]["xAck"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
