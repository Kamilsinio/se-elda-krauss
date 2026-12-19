"""Diagnostyka offline przez python -B proby_vijeo.py. Bez połączeń z urządzeniami.

Interpreter wykonuje ST z repozytorium. Z instrukcji pobieramy kody gestów,
a zapis i restart HMI modelujemy. Skrypty Java nie są wykonywane w Vijeo.
Kod wyjścia 1 oznacza wykrytą niezgodność, także dla znanego błędu.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from check_plc_robot import config, context, plant
from plc_station_main import MainCell


class Panel:
    def __init__(self):
        self.cell = MainCell()
        self.cell.g["GVL_Robot"]["Cfg"].update(hmiTimeout=3000, manualHoldTimeout=500)
        self.hmi = self.cell.r.value("ST_RobotHmiV2")
        self.seq = 254  # Próba obejmuje przejście 255 -> 1.

    def scan(self, panel, group, code, new_sample=True):
        if code is None:  # When Release z rozdziału 2. Zero całej ramki.
            self.cell.g["GVL_HMI"]["diManualFrame"] = 0
        elif new_sample:
            self.seq = self.seq % 255 + 1
            self.cell.publish_manual_frame(panel, group, code, self.seq)
        self.cell.main.v["vijeoRead"].run(Hmi=self.hmi)
        return self.hmi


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


def check_buttons(doc):
    panel = Panel()
    seen = set()
    errors = 0
    for section in doc.split("\n## 4.")[0].split("\n### Ekran ")[1:]:
        page = int(section.split()[0])
        group = page - 110 if 111 <= page <= 115 else 6 if page == 201 else 7
        base = 20 if page == 3 else (page - 120) * 4 if 121 <= page <= 124 else 0
        for block in section.split("\n#### Commutateur")[1:]:
            name, label = block.splitlines()[0].split(" — ")
            owner = int(re.search(r"ManualOwner\.write\((\d+)\)", block)[1])
            actual_group, code = divmod(owner, 1 << 20)
            target = expected(page, int(name), label)
            ok = ((page, name) not in seen and actual_group == group
                  and f"ManualOwner.getIntValue() == {owner}" in block
                  and block.count(f"_CurPanelID.getIntValue() == {page} ") == 2
                  and f"ManualPanel.getIntValue() == {page} " in block)
            seen.add((page, name))
            for value, wanted in ((base, set()), (code, target),
                                  (code, set() if group == 7 else target), (base, set())):
                hmi = panel.scan(page, actual_group, value)
                ok = ok and hmi["manualFrameValid"] and decoded(hmi) == wanted
            if not ok:
                print(f"BŁĄD  ekran {page}, Commutateur{name}, {label}")
                errors += 1
    passed = len(seen) == 66 and not errors
    print("OK" if passed else "BŁĄD", f" dekoder FB_VijeoRead, {len(seen)-errors}/66 gestów.",
          "Sekwencja neutralna → nacisk → przytrzymanie → neutralna.")
    return passed


def check_arm(runtime, command):
    fb = runtime.instance("FB_RobotHmi")
    hmi = runtime.value("ST_RobotHmiV2")
    link, req = hmi["link"], hmi["cmd"][command]
    args = dict(Hmi=hmi, Context=context(runtime), DataValid=True, GenerationValid=True, Timeout=3000)

    def scan(arm=False, complete=False, heartbeat=True):
        link["xArmReq"] = arm
        if heartbeat:
            link["uiHmiHeartbeat"] += 1
        fb.run(**args, Complete=complete)

    scan()
    scan(arm=True)
    session = link["udiSessionId"]
    req.update(udiSessionId=session, udiRequestId=1, xReq=True)
    scan()
    scan(complete=True)
    if not hmi["rsp"][command]["xAck"] or hmi["rsp"][command]["uiResult"] != 1:
        raise RuntimeError(f"Nie przygotowano transakcji {command}")
    # Restart HMI gubi lokalny ComTx, PLC zachowuje xReq do zapisu z HMI.
    for _ in range(310):
        scan(heartbeat=False)
    scan()
    scan(arm=True)
    blocked = req["xReq"] and hmi["rsp"][command]["xAck"] and link["udiSessionId"] == session
    req["xReq"] = False  # Próba kontrolna po sprzątnięciu żądania przez HMI.
    scan()
    scan(arm=True)
    recovered = not hmi["rsp"][command]["xAck"] and link["udiSessionId"] != session and link["xArmed"]
    print("PROBLEM HMI" if blocked or not recovered else "OK", f" {command}.",
          "Po restarcie REQ=ACK=1 blokuje ARM." if blocked else "Brak blokady ARM.",
          "Po skasowaniu REQ i kolejnym ARM powstaje nowa sesja." if recovered else "Brak nowej sesji.")
    return not blocked and recovered


def blow(release):
    panel = Panel()
    runtime = panel.cell.r
    manual = runtime.instance("FB_RobotManual")
    gripper = runtime.instance("FB_RobotGripper")
    inputs = plant(runtime)
    sensors = dict(CylIn=inputs["cylinders"], VacIn=inputs["vacuum"])
    cfg = config(runtime)["gripper"]
    cfg.update(blowTime=300, releaseTimeout=600)  # Wyłącznie model w ms.

    def scan(code, new_sample=True):
        hmi = panel.scan(115, 5, code, new_sample)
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


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("Próby offline ST. Sygnały HMI i urządzeń są symulowane.")
    # Zachowaj warunki próby sprzed migracji. Aktualne akcje sprawdza check_review_vijeo.js.
    import subprocess
    guide = subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(), "show",
                                     "8ffb0fd:docs/commissioning-vijeo.md"], cwd=ROOT, encoding="utf-8")
    results = [check_buttons(guide)]
    runtime = MainCell().r
    for key in ("modeAuto", "robotDisable", "elevatorMaintenanceToggle"):
        results.append(check_arm(runtime, key))
    for value, label in ((None, "wyzerowanie całej ramki"), (0, "świeża ramka neutralna grupy 5")):
        fault, ack = blow(value)
        results.append(not fault and ack)
        print("OK" if results[-1] else "PROBLEM HMI", f" V509, {label}. Kod usterki {fault}.",
              "Przedmuch zakończony." if ack else "Brak potwierdzenia zakończenia przedmuchu.")
    sys.exit(0 if all(results) else 1)
