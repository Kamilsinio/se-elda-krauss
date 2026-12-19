from pathlib import Path
from collections import Counter, defaultdict
import argparse
import csv
import re
import xml.etree.ElementTree as ET

repo = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description='Wykaz odwołań do symboli PLC w wygenerowanym projekcie Vijeo')
parser.add_argument('--sim', type=Path, default=Path('C:/Users/Public/Documents/Vijeo-Designer 6.3/_sim/HMIG2U_HMIDT351'))
parser.add_argument('--output', type=Path, default=repo / 'tmp/hmi-symbol-compact/zmienne-hmi.csv')
args = parser.parse_args()
sim = args.sim
root = ET.parse(sim / 'comx.xml').getroot()
tags = {e.findtext('VariableName'): e for e in root.findall('VariableInfo') if e.findtext('InternalVariable') == '0'}
print('DisableFilter:', Counter(row.findtext('DisableFilter') for row in tags.values()))
print('IndirectVariable:', Counter(row.findtext('IndirectVariable') for row in tags.values()))
refs = defaultdict(set)
pattern = re.compile(r'TagDB\.(_SoM(?:\.[A-Za-z_]\w*|\[\d+\])+)')
misses = set()
for path in sim.rglob('*.java'):
    if path.name.startswith(('_DDT', '_Folder', 'TagDB')):
        continue
    source = path.read_text(encoding='utf-16')
    for match in pattern.finditer(source):
        name = match.group(1)
        while name not in tags and '.' in name:
            name = name.rsplit('.', 1)[0]
        if name in tags:
            refs[name].add(path.name)
        else:
            misses.add(match.group(1))

print('Directly referenced', len(refs), 'without direct reference:', len(tags.keys() - refs.keys()), 'unmatched expressions:', len(misses))
print('Unmatched samples:', sorted(misses)[:20])
print('Referenced by source:', Counter(x for files in refs.values() for x in files).most_common(10))
print('Referenced tree:', Counter('.'.join(n.split('.')[3:5]) for n in refs).most_common(15))
print('Unreferenced tree:', Counter('.'.join(n.split('.')[3:5]) for n in tags.keys() - refs.keys()).most_common(15))
if misses:
    raise SystemExit('Wykryto nierozpoznane odwołania. Sprawdź je przed ograniczeniem eksportu.')
fast = {'GVL_HMI.diManualFrame', 'GVL_HMI.diManualFrameAck', 'GVL_HMI.diManualReply', 'GVL_Station.ManualFrameReady'}
fast.update('GVL_HMI.hmiV2.link.' + field for field in ('uiActivePanel', 'uiContractVersion', 'uiPlcHeartbeat', 'uiHmiHeartbeat', 'xArmed', 'xDataValid', 'udiSessionId', 'xArmReq', 'xElevatorServiceArmed'))
args.output.parent.mkdir(exist_ok=True, parents=True)
with args.output.open('w', encoding='utf-8-sig', newline='') as stream:
    writer = csv.writer(stream, delimiter=';')
    writer.writerow(['Zmienna', 'Grupa aktualna', 'Zastosowanie', 'Odwołania w wygenerowanym projekcie'])
    for name in sorted(tags):
        row = tags[name]
        path = name.split('Application.', 1)[-1]
        use = 'SZYBKA (Fast)' if path in fast else ('UŻYWANA' if refs[name] else 'SPRAWDŹ Unreferenced Variables')
        writer.writerow([name, row.findtext('AGIndex'), use, ', '.join(sorted(refs[name]))])
