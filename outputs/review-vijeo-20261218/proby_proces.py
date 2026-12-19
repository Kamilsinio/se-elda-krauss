"""Próby offline ST. Uruchom z se-elda-krauss przez
python -B outputs/review-vijeo-20261218/proby_proces.py

Kod wyjścia 0 oznacza spełnienie kryteriów, 1 wykrytą rozbieżność.
Modele zastępują urządzenia. Skrypt nie łączy się ze sprzętem.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from plc_station_cosim import StationCell
from plc_station_main import MainCell

def stanowisko(ol=True):
    c = MainCell()
    st, rob, io = c.g['GVL_Station'], c.g['GVL_Robot'], c.g['GVL_IO_RAW']['di']
    rob['stationIoBound'] = True
    rob['Cfg'].update(hmiTimeout=60, manualHoldTimeout=60)
    rob['Plant']['retentionVerified'] = True
    st.update(StopPolarityVerified=True, StopHighWhenPressed=True, ElevatorCfgVerified=True,
              ElevatorServiceMotionPermitted=True, ElevatorServiceMotionPermitValid=True)
    st['ElevatorCfg'].update(xFwdIsUp=True, rMaxSpeed_Hz=40, rStopSpeedThreshold_Hz=1,
                             wStsMask_Fault=8, tVfdResetPulse=20)
    st['Inputs']['beltsStopped'].update({1: True, 2: True, 3: True})
    c.g['GVL_RobotRetain']['Context']['stationParameters'][2].update(
        verified=True, slowHz=5, sensorStableMs=10, moveTimeoutMs=1000, stopDelayMs=30, actuatorTimeoutMs=1000)
    io.update(ind_mcm_ready=True, ind_robot_cell_doors_closed=True, ind_robot_cell_doors_locked=True,
              doorDeviceStatusValid=True, doorLockStatusValid=ol)
    c.main.v['station'].v['fbSafetyDoor'].v['Cfg'].update(tStable=10, tDeviceResetPulse=30)
    c.eip_health[257] = 1
    return c

def skan(c, panel, grupa, bity=0):
    c.g['GVL_Robot']['EipInWords'][5] += 1
    seq = (c.g['GVL_HMI']['diManualFrame'] >> 23) % 255 + 1
    c.publish_manual_frame(panel, grupa, bity, seq)
    c.scan()


def raport(nazwa, zgodne, wynik, kryterium):
    print(f"[{'OK' if zgodne else 'ROZBIEŻNOŚĆ'}] {nazwa}\n  {wynik}\n  Oczekiwano {kryterium}", flush=True)
    return int(not zgodne)


def box(pauza):
    # Pełna sekwencja BOX z symulacją mechaniki i programów robota.
    c = StationCell(1)
    c.start()
    c.until(lambda: c.topTransit is not None)
    if c.topTransit[:2] != [3, 4]:
        raise RuntimeError("Próba wymaga transferu P3 do P4.")
    if pauza:
        c.command('pause')
    else:
        c.physicalStop = True
        c.scan()
        c.physicalStop = False
    for _ in range(32):
        c.scan()
    v = c.controller.v
    top = v['fbTopFlow'].v
    order = v['Outp']['robot_Sts']['order']
    hmi = c.hmi['station']
    model = tuple(int(c.positions[i] is not None) for i in (3, 4))
    ekran = tuple(int(hmi['occupied'][i]) for i in (3, 4))
    id_start, id_koniec = top['Outp']['AcceptedId'], top['Outp']['CompletedId']
    wazne = hmi['dataValid'] and hmi['materialKnown']
    postoj = order['stopped'] and order['settled']
    return raport('BOX / ' + ('Pauza HMI' if pauza else 'Stop S4'),
                  postoj and wazne and model == ekran == (0, 1) and id_start == id_koniec != 0,
                  f"P3/P4 w modelu {model}, HMI {ekran}, dane ważne={int(wazne)}, "
                  f"postój rozliczony={int(postoj)}, Start={int(order['canStart'])}, "
                  f"krok={top['Sts']['State']}, ID przyjęte/zakończone={id_start}/{id_koniec}.",
                  "rozliczenia transferu i zgodności P3/P4 przed zgłoszeniem postoju.")


def atv():
    c = stanowisko(ol=False)
    st, rob, io = c.g['GVL_Station'], c.g['GVL_Robot'], c.g['GVL_Festo']
    st['IoCfg'].update(configured=True, stable=10)
    st['ActuatorReaction'][7]['configured'] = True
    st['ManualInterlocks']['allowPositive'][12] = True
    st['AlarmCfg']['critical'][14] = False
    io['EipInBytes'][9] = 0x10  # V203 w HOME
    c.connect_festo_scanner()
    rob['EipInWords'][2] = 0x28  # HOME i znany ładunek
    c.connect_robot_scanner()
    for _ in range(3): skan(c, 1, 7)
    skan(c, 1, 7, 1)
    for _ in range(3): skan(c, 112, 2)
    hmi = c.g['GVL_HMI']
    if not hmi['vijeo']['allowManualPositive'][11]:
        raise RuntimeError("Brak gotowości V203 przed zanikiem ATV320.")
    wyjscie = []
    for link in (0, 0, 1, 1, 1):
        c.eip_health[257] = link
        skan(c, 112, 2, 256)  # WORK od pierwszego skanu utraty łączności.
        wyjscie.append(int(bool(io['EipOutWords'][1] & 0x1000)))
    return raport("112 / V203, alarm 14 niekrytyczny", not any(wyjscie),
                  f"Łączność ATV320 [0, 0, 1, 1, 1], komenda AP14 WORK {wyjscie}.",
                  "braku WORK od pierwszego skanu zaniku do ponownego naciśnięcia.")


def reset():
    c = stanowisko()
    c.g['GVL_IO_RAW']['di']['ind_robot_cell_door_fault'] = True
    c.g['GVL_Robot']['EipInWords'][2] = 0x120  # Robot pracuje, znany ładunek, poza HOME.
    c.connect_robot_scanner()
    for _ in range(12): skan(c, 3, 7, 20)
    skan(c, 3, 7, 22)
    v = c.main.v['station'].v
    if not v['Outp']['robot_Sts']['diagnosticValid']:
        raise RuntimeError("Brak aktualnych danych robota w próbie Reset.")
    przyjeto = v['xResetAll']
    postoj = v['Outp']['robot_Sts']['manualStandstill']
    skan(c, 3, 7, 20)
    impuls = c.g['GVL_IO_RAW']['dout']['ctrl_reset_robot_cell_doors']
    return raport("3 / Reset przy zgłaszanym ruchu FANUC", not przyjeto and not impuls,
                  f"Postój robota={int(postoj)}, Reset PLC={int(przyjeto)}, "
                  f"impuls resetu klamki w kolejnym skanie={int(impuls)}.",
                  "odmowy globalnego resetu przy braku postoju robota (kryterium przeglądu).")


def serwis(ol):
    c = stanowisko(ol)
    # Manual wybrano przed utratą łączności z FANUC i Festo.
    c.main.v['station'].v['robot'].v['Order'].v['manualMode'] = True
    hmi = c.g['GVL_HMI']
    link = hmi['hmiV2']['link']
    for _ in range(4): skan(c, 112, 2)
    link['xArmReq'] = True
    skan(c, 112, 2)
    link['xArmReq'] = False
    cmd = hmi['hmiV2']['cmd']['elevatorMaintenanceToggle']
    cmd.update(xReq=True, udiSessionId=link['udiSessionId'], udiRequestId=1)
    skan(c, 112, 2)
    skan(c, 112, 2)
    cmd['xReq'] = False
    skan(c, 112, 2)
    skan(c, 112, 2, 4)
    kf601 = c.g['GVL_IO_RAW']['dout']['ctrl_set_elevator_maintenance_mode']
    zgoda = hmi['hmiStatus']['xElevatorServiceUpAllowed']
    jazda = c.main.v['driveAdapter'].v['fbAtv'].v['i_xFwd']
    return raport(f"112 / serwis, ważność OL={int(ol)}",
                  zgoda == jazda and (not ol or (kf601 and jazda)),
                  f"KF601={int(kf601)}, zgoda na jazdę w górę={int(zgoda)}, "
                  f"GIATV.i_xFwd={int(jazda)}, sManualReason={hmi['sManualReason']!r}.",
                  "zgodności zgody HMI z komendą napędu przy trzymanym kierunku. Tekst podano pomocniczo.")


def euromap():
    # Żądania po dekodowaniu. Każdy gest ustawia tylko jeden kanał.
    c = StationCell(2)
    c.command('robotDisable')
    c.command('modeManual')
    c.start()
    c.hmi['link']['uiActivePanel'] = 201
    c.scan()
    wyniki, odmowy = [], []
    for i, sygnal in enumerate(('mouldClose', 'mouldFullOpen', 'ejectorBack', 'ejectorForward'), 1):
        c.hmi['immManual']['positive'][i] = True
        c.scan()
        imm = c.controller.v['Outp']['robot_Sts']['imm']
        wyniki.append(int(imm[sygnal]))
        odmowy.append(imm['reason'])
        c.hmi['immManual']['positive'][i] = False
        c.scan()
    return raport("201 / pojedyncze gesty EUROMAP, tylko logika ST",
                  all(w or kod for w, kod in zip(wyniki, odmowy)),
                  f"KF202/203/205/206, komendy logiczne {wyniki}, kody odmowy {odmowy}.",
                  "jednoznacznej odmowy, gdy blokada uniemożliwia wykonanie żądania.")


if __name__ == '__main__':
    print("Próby ST offline. Sygnały i mechanika są symulowane. Brak połączenia z urządzeniami.", flush=True)
    bledy = box(False) + box(True) + atv() + reset() + serwis(True) + serwis(False) + euromap()
    print(f"Liczba rozbieżności w 7 próbach wynosi {bledy}.")
    sys.exit(int(bledy > 0))
