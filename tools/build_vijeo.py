"""Budowa akcji i mapy przycisków Vijeo. Wyłącznie generowanie plików offline."""
from pathlib import Path
import argparse
import csv
import json
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/vijeo-fix"
BASE = "_SoM.KEB1.Application."
HMI = BASE + "GVL_HMI."
V2 = HMI + "hmiV2."
LINK = V2 + "link."
READY = BASE + "GVL_Station.ManualFrameReady"
FRAME = HMI + "diManualFrame"
FRAME_ACK = HMI + "diManualFrameAck"
REPLY = HMI + "diManualReply"
TX = [(1, "Commutateur03", "robotDisable"),
      (112, "Commutateur13", "elevatorMaintenanceToggle"),
      (1, "Commutateur09", "modeAuto"),
      (125, "Commutateur09", "station5ParamReload"),
      (125, "Commutateur02", "station5ParamApply"),
      (1, "ResetStanu", "station1ResetState"),
      (2, "Commutateur05", "pause"),
      (2, "Commutateur06", "resume")]
# Starsze kanały resetu zachowujemy w sprzątaniu sesji na czas migracji.
RETIRED_RESETS = [f"station{n}ResetState" for n in range(2, 6)]


def script(code):
    return (code.strip().replace("@panel", "_CurPanelID").replace("@ready", READY)
            .replace("@frameAck", FRAME_ACK).replace("@frame", FRAME).replace("@reply", REPLY)
            .replace("@link.", LINK).replace("@v.", V2))


def gesture(panel, owner):
    # Tylko akcja okresowa publikuje ramkę. Krótkiego kliknięcia nie kolejkujemy.
    press = script(f"""
int n = ManualDown.getIntValue();
ManualDown.write(n + 1);
if (n == 0 && @panel.getIntValue() == {panel} && ManualPanel.getIntValue() == {panel} &&
    ManualOwner.getIntValue() == 0 && ManualBarrier.getIntValue() == 0 &&
    ManualWait.getIntValue() == 0 && ComTx.getIntValue() == 0 && ComArmWait.getIntValue() == 0 &&
    @ready.isDataQualityGood() && @ready.getIntValue() == 1) {{
    ManualOwner.write({owner});
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
    ManualSent.write(0);
    ManualResult.write(0);
}} else if (ManualWait.getIntValue() == 0 || ManualOwner.getIntValue() != 0) {{
    ManualOwner.write(-1);
    ManualResult.write(-1);
}}""")
    hold = script(f"""
if (@panel.getIntValue() == {panel} && ManualOwner.getIntValue() == {owner}) {{
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}}""")
    release = script(f"""
int n = ManualDown.getIntValue();
if (n > 0) ManualDown.write(n - 1);
if (n == 1 && @panel.getIntValue() == {panel} && ManualPanel.getIntValue() == {panel} &&
    ManualOwner.getIntValue() == {owner}) {{
    ManualOwner.write(0);
    ManualBarrier.write(1);
    if (ManualSent.getIntValue() == 0) ManualResult.write(-1);
}} else if (ManualWait.getIntValue() == 0 || ManualOwner.getIntValue() != 0) {{
    ManualOwner.write(-1);
}}""")
    return [press, hold, release]


PUBLISH = script("""
int p = @panel.getIntValue();
int group = 0;
int base = 0;
if (p >= 111 && p <= 115) group = p - 110;
if (p == 201) group = 6;
if (p == 1) group = 7;
if (p == 3) { group = 7; base = 20; }
if (p >= 121 && p <= 124) { group = 7; base = (p - 120) * 4; }
int pulse = ManualTouch.getIntValue();
int owner = ManualOwner.getIntValue();
int seq = (ManualSeq.getIntValue() % 255) + 1;
int pending = ManualPendingFrame.getIntValue();
boolean acknowledged = pending == 0 || (@frameAck.isDataQualityGood() && @frameAck.getIntValue() == pending);
int age = acknowledged ? 0 : ManualPendingTicks.getIntValue() + 1;
ManualPendingTicks.write(age);
boolean quality = @link.uiContractVersion.isDataQualityGood() && @link.uiContractVersion.getIntValue() == 4 &&
    ComHbAge.getIntValue() > 0 && ComHbAge.getIntValue() < 30 && @frame.isDataQualityGood() && @link.uiActivePanel.isDataQualityGood() &&
    @ready.isDataQualityGood() && @reply.isDataQualityGood() && @frameAck.isDataQualityGood();
if (p != ManualPanel.getIntValue() || !quality || @link.uiActivePanel.getIntValue() != p || group == 0) {
    if (p != ManualPanel.getIntValue()) {
        ComConfirmPanel.write(0);
        ComConfirmTicks.write(0);
        ManualPanel.write(p);
        ManualDown.write(0);
        ManualOwner.write(0);
    } else if (owner > 0) ManualOwner.write(-1);
    ManualBarrier.write(1);
    ManualSeen.write(pulse);
    ManualWait.write(0);
    ManualResult.write(-1);
    ManualPendingFrame.write(0);
    ManualPendingTicks.write(0);
    if (@frame.isDataQualityGood() && @frame.getIntValue() != 0) @frame.write(0);
    if (quality && @link.uiActivePanel.getIntValue() != p) @link.uiActivePanel.write(p);
} else if (owner < 0 || (owner > 0 && (owner / 1048576 != group || ManualDown.getIntValue() != 1 ||
    @ready.getIntValue() != 1 || p == 114 || age >= 5))) {
    if (@frame.getIntValue() != 0) @frame.write(0);
    ManualPendingFrame.write(0);
    ManualPendingTicks.write(0);
    ManualOwner.write(-1);
    ManualSeen.write(pulse);
    ManualBarrier.write(1);
    ManualResult.write(-1);
    ManualWait.write(0);
    if (ManualDown.getIntValue() == 0) ManualOwner.write(0);
} else if (owner == 0) {
    boolean releasing = pending != 0 && pending % 1048576 != base;
    if (acknowledged && pending != 0 && !releasing) ManualBarrier.write(0);
    if (acknowledged || releasing) {
        if (releasing) ManualBarrier.write(1);
        int next = seq * 8388608 + group * 1048576 + base;
        ManualSeq.write(seq);
        ManualPendingFrame.write(next);
        ManualPendingTicks.write(0);
        @frame.write(next);
        ManualSeen.write(pulse);
    } else if (age >= 5) {
        ManualBarrier.write(1);
        ManualPendingTicks.write(0);
        @frame.write(pending);
    }
} else if (acknowledged && pulse != ManualSeen.getIntValue()) {
    if (ManualSent.getIntValue() == 0 && group == 7) {
        ManualReplyOld.write(@reply.getIntValue());
        ManualWait.write(seq);
        ManualAge.write(0);
    }
    ManualSeq.write(seq);
    int next = seq * 8388608 + owner;
    ManualPendingFrame.write(next);
    ManualPendingTicks.write(0);
    @frame.write(next);
    ManualSent.write(1);
    ManualSeen.write(pulse);
}
if (ManualWait.getIntValue() > 0 && quality) {
    int reply = @reply.getIntValue();
    if (reply != ManualReplyOld.getIntValue() && (reply / 256) % 256 == ManualWait.getIntValue()) {
        ManualResult.write(reply % 256);
        ManualWait.write(0);
    } else if (ManualAge.getIntValue() >= 30) {
        ManualResult.write(-1);
        ManualWait.write(0);
    } else ManualAge.write(ManualAge.getIntValue() + 1);
}
""")

ARM = script("""
if (@panel.getIntValue() == 1 && ManualOwner.getIntValue() == 0 && ManualDown.getIntValue() == 0 &&
    ManualWait.getIntValue() == 0 && ComReady.getIntValue() == 1 && ComTx.getIntValue() == 0 && ComArmWait.getIntValue() == 0 &&
    @ready.isDataQualityGood() && @ready.getIntValue() == 1 &&
    @link.udiSessionId.isDataQualityGood() && @link.xArmReq.isDataQualityGood() &&
    @link.xArmReq.getIntValue() == 0) {
    ComSession.write(0);
    ComArmOld.write(@link.udiSessionId.getIntValue());
    ComArmWait.write(1);
    @link.xArmReq.write(1);
}
""")


def command(index, panel, key):
    req = "@v.cmd." + key + "."
    ack = "@v.rsp." + key + "."
    permit = "@v.permit." + key + ".xAllowed"
    auth = ("@link.xElevatorServiceArmed.isDataQualityGood() && @link.xElevatorServiceArmed.getIntValue() == 1"
            if index == 2 else "@link.xArmed.isDataQualityGood() && @link.xArmed.getIntValue() == 1 && @link.xDataValid.isDataQualityGood() && @link.xDataValid.getIntValue() == 1")
    gate = f"""@panel.getIntValue() == {panel} && @link.uiActivePanel.isDataQualityGood() &&
    @link.uiActivePanel.getIntValue() == {panel} && ManualOwner.getIntValue() == 0 &&
    ManualDown.getIntValue() == 0 && ManualWait.getIntValue() == 0 && {permit}.isDataQualityGood() && {permit}.getIntValue() == 1"""
    session = f"""ComSession.getIntValue() > 0 && @link.udiSessionId.isDataQualityGood() &&
    @link.udiSessionId.getIntValue() == ComSession.getIntValue() && {auth}"""
    press = script(f"""
if ({gate} && ComReady.getIntValue() == 1 && ComTx.getIntValue() == 0 &&
    ComArmWait.getIntValue() == 0 && {session} &&
    {req}xReq.isDataQualityGood() && {ack}xAck.isDataQualityGood() &&
    {req}xReq.getIntValue() == 0 && {ack}xAck.getIntValue() == 0 && ComSeq.getIntValue() < 2147483647) {{
    int id = ComSeq.getIntValue() + 1;
    ComSeq.write(id);
    {req}udiSessionId.write(ComSession.getIntValue());
    {req}udiRequestId.write(id);
    ComResult.write(0);
    ComReason.write(0);
    ComAge.write(0);
    ComStage.write(1);
    ComTx.write({index});
}}""")
    run = script(f"""
if (ComTx.getIntValue() == {index}) {{
    int stage = ComStage.getIntValue();
    boolean valid = ComReady.getIntValue() == 1 && {session} &&
        {req}xReq.isDataQualityGood() && {ack}xAck.isDataQualityGood();
    if (!valid || ComAge.getIntValue() >= 100) {{
        ComResult.write(-1);
        ComReady.write(0);
        ComSession.write(0);
        ComTx.write(0);
    }} else if (stage == 1) {{
        if (!({gate})) {{
            ComResult.write(-1);
            ComStage.write(3);
        }} else if ({req}udiSessionId.isDataQualityGood() && {req}udiRequestId.isDataQualityGood() &&
            {req}udiSessionId.getIntValue() == ComSession.getIntValue() &&
            {req}udiRequestId.getIntValue() == ComSeq.getIntValue() &&
            {req}xReq.getIntValue() == 0 && {ack}xAck.getIntValue() == 0) {{
            {req}xReq.write(1);
            ComStage.write(2);
        }}
    }} else if (stage == 2 && {ack}xAck.getIntValue() == 1) {{
        if ({ack}udiSessionId.isDataQualityGood() && {ack}udiRequestId.isDataQualityGood() &&
            {ack}uiResult.isDataQualityGood() && {ack}uiReason.isDataQualityGood() &&
            {ack}udiSessionId.getIntValue() == ComSession.getIntValue() &&
            {ack}udiRequestId.getIntValue() == ComSeq.getIntValue()) {{
            ComResult.write({ack}uiResult.getIntValue());
            ComReason.write({ack}uiReason.getIntValue());
        }} else {{
            ComResult.write(-1);
            ComSession.write(0);
            ComReady.write(0);
        }}
        {req}xReq.write(0);
        ComStage.write(3);
    }} else if (stage == 3) {{
        if ({req}xReq.getIntValue() != 0) {req}xReq.write(0);
        else if ({ack}xAck.getIntValue() == 0) {{
            ComStage.write(0);
            ComTx.write(0);
        }}
    }}
    ComAge.write(ComAge.getIntValue() + 1);
}}""")
    if key.endswith("ResetState"):
        # Oddzielne potwierdzenie na tym samym panelu bazowym.
        open_confirmation = script(f"""
if ({gate} && ComReady.getIntValue() == 1 && ComTx.getIntValue() == 0 &&
    ComArmWait.getIntValue() == 0 && {session}) {{
    ComConfirmTicks.write(100);
    ComConfirmPanel.write({panel});
}}""")
        confirm = f"""if (ComConfirmPanel.getIntValue() == {panel} && ComConfirmTicks.getIntValue() > 0) {{
    ComConfirmPanel.write(0);
    ComConfirmTicks.write(0);
""" + "\n".join("    " + line for line in press.splitlines()) + "\n}"
        cancel = "ComConfirmPanel.write(0);\nComConfirmTicks.write(0);"
        return open_confirmation, run, confirm, cancel
    return press, run


def session():
    # Wycofujemy własne żądania. Pozostałe kanały muszą mieć własnego właściciela.
    cleanup = []
    for key in [key for _, _, key in TX] + RETIRED_RESETS:
        req, ack = "@v.cmd." + key + ".xReq", "@v.rsp." + key + ".xAck"
        cleanup.append(f"""
    if (!({req}.isDataQualityGood()) || !({ack}.isDataQualityGood())) idle = false;
    else if ({req}.getIntValue() != 0) {{
        {req}.write(0);
        idle = false;
    }} else if ({ack}.getIntValue() != 0) idle = false;""")
    return script("""
boolean quality = @link.uiPlcHeartbeat.isDataQualityGood() &&
    @link.udiSessionId.isDataQualityGood() && @link.xArmReq.isDataQualityGood() &&
    @link.xArmed.isDataQualityGood() && @link.xElevatorServiceArmed.isDataQualityGood();
int hb = @link.uiPlcHeartbeat.getIntValue();
if (!quality) ComHbAge.write(0);
else if (ComHbAge.getIntValue() == 0) {
    ComHb.write(hb);
    ComHbAge.write(30);
} else if (hb != ComHb.getIntValue()) {
    ComHb.write(hb);
    ComHbAge.write(1);
} else if (ComHbAge.getIntValue() > 0 && ComHbAge.getIntValue() < 30) {
    ComHbAge.write(ComHbAge.getIntValue() + 1);
}
quality = quality && ComHbAge.getIntValue() > 0 && ComHbAge.getIntValue() < 30 &&
    @link.uiContractVersion.isDataQualityGood() && @link.uiContractVersion.getIntValue() == 4;
int sid = @link.udiSessionId.getIntValue();
boolean armed = @link.xArmed.getIntValue() == 1 || @link.xElevatorServiceArmed.getIntValue() == 1;
if (!quality || (ComSession.getIntValue() > 0 && (sid != ComSession.getIntValue() || !armed))) {
    ComReady.write(0);
    ComSession.write(0);
    ComArmWait.write(0);
    ComResult.write(-1);
    ComTx.write(0);
} else if (ComReady.getIntValue() == 0) {
    ComSession.write(0);
    ComArmWait.write(0);
    ComTx.write(0);
    ComStage.write(0);
    boolean idle = true;
    if (@link.xArmReq.getIntValue() != 0) {
        @link.xArmReq.write(0);
        idle = false;
    }""" + "".join(cleanup) + """
    if (idle) ComReady.write(1);
} else if (ComArmWait.getIntValue() > 0) {
    if (sid > 0 && sid != ComArmOld.getIntValue() && armed) {
        ComSession.write(sid);
        ComSeq.write(0);
        ComArmWait.write(0);
        @link.xArmReq.write(0);
    } else if (ComArmWait.getIntValue() >= 50) {
        ComSession.write(0);
        ComArmWait.write(0);
        ComReady.write(0);
        ComResult.write(-1);
        @link.xArmReq.write(0);
    } else ComArmWait.write(ComArmWait.getIntValue() + 1);
} else if (@link.xArmReq.getIntValue() != 0) @link.xArmReq.write(0);
if (ComConfirmPanel.getIntValue() != 0) {
    if (!quality || ComReady.getIntValue() == 0 || ComSession.getIntValue() == 0 ||
        @link.xArmed.getIntValue() != 1 || ComTx.getIntValue() != 0 ||
        ManualDown.getIntValue() != 0 || ManualWait.getIntValue() != 0 ||
        @panel.getIntValue() != ComConfirmPanel.getIntValue() || ComConfirmTicks.getIntValue() <= 1) {
        ComConfirmPanel.write(0);
        ComConfirmTicks.write(0);
    } else ComConfirmTicks.write(ComConfirmTicks.getIntValue() - 1);
}
""")


def build():
    with (ROOT / 'tools/vijeo_controls.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f, delimiter=';'))
    buttons = {}
    actions = {"Manual_100ms": PUBLISH, "Manual_Session": session()}
    for row in rows:
        p, name = row["panel"], row["obiekt"]
        code = (int(row["grupa"]) << 20) + int(row["kod"])
        if name in buttons.setdefault(p, {}):
            raise ValueError(row)
        buttons[p][name] = gesture(int(p), code)
    if len(rows) != 66:
        raise ValueError("Oczekiwano 66 istniejących przycisków")
    for p, objects in {"113": ["11"]}.items():
        for number in objects:
            buttons.setdefault(p, {})["Commutateur" + number] = ["", "", ""]
    for panel in range(121, 126):
        buttons.setdefault(str(panel), {})["Commutateur03"] = ["", "", ""]
    for i, (p, name, key) in enumerate(TX, 1):
        press, run, *confirmation = command(i, p, key)
        buttons.setdefault(str(p), {})[name] = [press, "", ""]
        actions["Manual_" + key] = run
        if confirmation:
            confirm, cancel = confirmation
            buttons[str(p)]["PotwierdzReset"] = [confirm, "", ""]
            buttons[str(p)]["AnulujReset"] = [cancel, "", ""]
    data = {"buttons": buttons, "periodic": actions,
            "open": {"1": "ManualPanel.write(0);\nManualOwner.write(0);\nManualBarrier.write(1);"}, "arm": ARM}
    data["locals"] = sorted(set(re.findall(r'(?<![.A-Za-z0-9])((?:Manual|Com)[A-Za-z0-9]+)\.(?:write|getIntValue)\(', json.dumps(data).replace(chr(92)+'n', ' '))))
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def artifacts():
    content = build()
    with (ROOT / 'tools/vijeo_controls.csv').open(encoding='utf-8', newline='') as f:
        labels = {row['panel'] + '.' + row['obiekt']: row['opis']
                  for row in csv.DictReader(f, delimiter=';')}
    for panel, name, key in TX:
        labels[f'{panel}.{name}'] = key
        if key == 'pause':
            labels[f'{panel}.{name}'] = 'Pauza'
        if key == 'resume':
            labels[f'{panel}.{name}'] = 'Wznów'
        if key.endswith('ResetState'):
            labels[f'{panel}.{name}'] = 'Wymuś uzgodnienie stanu (nowy przycisk pod Resetem alarmów)'
            labels[f'{panel}.PotwierdzReset'] = 'Potwierdź uzgodnienie (nowy przycisk)'
            labels[f'{panel}.AnulujReset'] = 'Anuluj (nowy przycisk)'
    for panel in range(121, 126):
        labels[f'{panel}.Commutateur03'] = f'Dawny Reset stanu ST.{panel - 120}'
    template = (ROOT / 'tools/vijeo_actions.html').read_text(encoding="utf-8")
    page = template.replace('__JSON__', content.strip()).replace(
        '__LABELS__', json.dumps(labels, ensure_ascii=False))
    with (OUT / 'wskazania.csv').open(encoding='utf-8-sig', newline='') as f:
        fields = list(csv.DictReader(f, delimiter=';'))
    if len(fields) != 211:
        raise ValueError('Niezgodna mapa wskazań dla 20 ekranów')
    page = page.replace('__FIELDS__', json.dumps(fields, ensure_ascii=False).replace('<', r'\u003c'))
    return {'actions.json': content, 'akcje.html': page}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, content in artifacts().items():
        file = OUT / name
        if args.check:
            if not file.exists() or file.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Niezgodny plik {name}. Uruchom tools/build_vijeo.py.")
        else:
            OUT.mkdir(exist_ok=True, parents=True)
            file.write_text(content, encoding="utf-8")
    print("Zgodne akcje Vijeo, import i odbiór wymagają edytora.")
