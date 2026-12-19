"""Próby offline w interpreterze ST. Kod wyjścia 1 oznacza wykrytą niezgodność."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from plc_station_main import MainCell
from plc_station_cosim import StationCell


class Uklad:
    """Łączy rzeczywisty dekoder ST ze sterownikiem stacji w modelu."""
    def __init__(self):
        self.p = MainCell()
        self.p.g["GVL_Robot"]["Cfg"].update(hmiTimeout=3000, manualHoldTimeout=500)
        self.h = self.p.g["GVL_HMI"]
        self.c = c = StationCell(bootstrap=False)
        self.v = c.controller.v
        c.inp["robot_Rx"].update(link_version=2, production_home=True, production_loadKnown=True)
        c.inp["station_ManualInterlocks"]["allowPositive"].update({4: True, 10: True, 12: True})
        c.inp["station_ManualInterlocks"]["allowNegative"][4] = True
        for seq in range(1, 13):
            self.skan(seq, 1, 7)

    def skan(self, seq, panel=112, grupa=2, kod=0, b201=True):
        c = self.c
        c.inputs()
        c.inp["io_di"]["ind_elevator_in_top_pos"] = b201
        c.inp["robot_Rx"]["link_heartbeat"] += 1
        self.p.publish_manual_frame(panel, grupa, kod, seq)
        self.p.main.v["vijeoRead"].run(Hmi=c.hmi)
        c.controller.run(Cfg=c.cfg, Inp=c.inp, Context=c.c, Proposal=c.proposal, Hmi=c.hmi)
        return self.v["Outp"]

    def manual(self):
        self.skan(13, 1, 7, 1)
        self.skan(14)
        if not self.v["xHmiManualMode"]:
            raise RuntimeError("Model nie wszedł w Manual")


def proba_ramek():
    u = Uklad()
    # Wyłącznie przykład rozróżniający reakcje w modelu. Nie jest nastawą zaworu.
    u.c.cfg["station_ActuatorReaction"][7]["onLoss"]["home"] = True
    u.manual()
    def cewki(seq, kod=0):
        out = u.skan(seq, grupa=2 if seq else 0, kod=kod)["station_Coils"]
        return out[7]["work"], out[7]["home"], out[6]["work"]
    if not cewki(15, 256)[0]:
        raise RuntimeError("Model nie uruchomił WORK V203")
    cewki(0)
    zero = cewki(16)
    cewki(17, 256)
    neutral = cewki(18)
    ponowienie = cewki(17, 256)
    cewki(19)
    dwa = cewki(20, 272)
    yield zero == neutral, f"V203 po puszczeniu (WORK, HOME). Zero i neutralna {zero[:2]}, sama neutralna {neutral[:2]}."
    yield not ponowienie[0], f"Stara próbka 17 po neutralnej 18. V203 WORK={ponowienie[0]}."
    yield not (dwa[0] or dwa[2]), f"Kod 272. V203 WORK={dwa[0]}, V201 WORK={dwa[2]}."


def proba_windy():
    u = Uklad()
    u.manual()
    pierwszy = u.skan(15, kod=4)["drive"]["forward"]
    drugi = u.skan(16, kod=4, b201=False)["drive"]["forward"]
    yield not pierwszy and not drugi, f"Trzymana Góra na B201 i po zaniku B201. Napęd {pierwszy} → {drugi}."
    u = Uklad()
    u.manual()
    for seq in range(15, 19):
        u.skan(seq, b201=False)
    pierwszy = u.skan(19, kod=8, b201=False)["drive"]["reverse"]
    drugi = u.skan(20, kod=8, b201=False)["drive"]["reverse"]
    hz = u.c.inp["drive"]["actualHz"]
    yield pierwszy and drugi, f"Trzymany Dół. Napęd {pierwszy} → {drugi} przy {hz} Hz, transferBusy={u.v['plantNow']['transferBusy']}."


def proba_zlecen():
    u = Uklad()
    link = u.h["hmiV2"]["link"]
    link["xArmReq"] = True
    u.skan(13, 1, 7)
    link["xArmReq"] = False
    u.skan(14, 1, 7)
    for i, (klucz, cel) in enumerate((("modeManual", "xHmiManualMode"), ("resetFaults", "xResetAll")), 1):
        req = u.h["hmiV2"]["cmd"][klucz]
        req.update(xReq=True, udiSessionId=u.c.hmi["link"]["udiSessionId"], udiRequestId=i)
        u.skan(12 + i * 3, 1, 7)
        skutek = u.v[cel]
        u.skan(13 + i * 3, 1, 7)
        rsp = u.c.hmi["rsp"][klucz]
        yield rsp["xAck"] and (rsp["uiResult"] == 2 or skutek), (
            f"Stary klucz {klucz}, ACK={rsp['xAck']}, wynik={rsp['uiResult']}, {cel}={skutek}.")
        req["xReq"] = False
        u.skan(14 + i * 3, 1, 7)


def proba_nastaw():
    u = Uklad()
    c = u.c
    u.h["vijeo"]["stationEdit"][0].update(sensorStableMs=22, stopDelayMs=30, moveTimeoutMs=10000, actuatorTimeoutMs=3000)
    u.skan(13, 121, 7, 4)
    u.skan(14, 121, 7, 5)
    def stan():
        return c.c["stationParamRevision"][1], c.c["stationParameters"][1]["sensorStableMs"]
    po = stan()
    przyjeto = c.hmi["setupResult"] == 1
    print(f"INFO  Apply ST.1 bez Wczytaj, recovery={c.hmi['state']['xRecoveryRequired']}, przyjęto={przyjeto}.")
    if not przyjeto:
        return
    u.skan(15, 121, 7, 4)
    zgoda = c.hmi["permit"]["station1ParamApply"]["xAllowed"]
    walidacja = u.v["parameters"].v["Sts"]["canApply"][1]
    yield zgoda == walidacja, f"Po Apply. HMI xAllowed={zgoda}, walidacja canApply={walidacja}."
    # Osobno badamy zatwierdzenie starszego Proposal w bloku uzgodnienia.
    r = c.r.instance("FB_RobotRecovery")
    cmd = c.r.value("ST_RobotCommands")
    cmd["recover"] = True
    c.proposal["occupancyKnown"] = True
    r.run(Context=c.c, Proposal=c.proposal, Plant=c.inp["robot_Plant"], Rx=c.inp["robot_Rx"],
          Cmd=cmd, AtRecovery=True, Neutral=True)
    yield stan() == po, f"Uzgodnienie przyjęte={r.v['Approved']}. (rewizja, ms) {po} → {stan()}."


class ZajeteP6(StationCell):
    def inputs(self):
        if self.step == 1:
            self.positions[6] = {"boxes": 1}
        super().inputs()


def proba_stop():
    c = ZajeteP6(2)
    c.physicalStop = True
    przyjeto, ruch = [], []
    for i in range(10):
        c.inp["io_di"]["ind_button_start_emptying_process"] = i == 2
        c.scan()
        out = c.controller.v["Outp"]
        if out["robot_singleUnloadRequest"]:
            przyjeto.append(i)
        if out["io_dout"]["ctrl_turn_on_bottom_conveyor"]:
            ruch.append(i)
    yield not przyjeto and not ruch, f"Trzymany S4, S7 w skanie 2. Żądanie w skanach {przyjeto}, dolna taśma w {ruch}."


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("Próby offline ST. Sygnały i zezwolenia pochodzą z modelu.")
    bledy = 0
    for proba in (proba_ramek, proba_windy, proba_zlecen, proba_nastaw, proba_stop):
        for wynik, opis in proba():
            print("OK" if wynik else "PROBLEM", opis)
            bledy += not wynik
    raise SystemExit(int(bledy > 0))
