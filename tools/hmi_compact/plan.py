from pathlib import Path
from collections import defaultdict
import argparse
import csv
import json
import re
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
here = root / 'tmp/hmi-symbol-compact'
here.mkdir(parents=True, exist_ok=True)
parser = argparse.ArgumentParser(description='Plan ograniczonego eksportu symboli HMI')
parser.add_argument('--audit', type=Path, default=root / 'outputs/hmi-communication-audit/zmienne-hmi.csv')
args = parser.parse_args()
export = root / 'outputs/plc-manual-frame-ack/plc_krauss_manual_ack.KEB1.Application.xml'
xml = ET.parse(export).getroot()
for element in xml.iter():
    element.tag = element.tag.rsplit('}', 1)[-1]
types = {element.get('name'): element for element in xml.find('TypeList')}
leaf_paths = {}


def walk(path, type_name, route):
    data_type = types[type_name]
    if data_type.tag == 'TypeArray':
        dimension = data_type[0]
        for index in range(int(dimension.get('minrange')), int(dimension.get('maxrange')) + 1):
            walk(f'{path}[{index}]', data_type.get('basetype'), route)
    elif data_type.tag == 'TypeUserDef' and data_type.get('pouclass') == 'STRUCTURE':
        for field in data_type:
            name = field.get('iecname')
            walk(f'{path}.{name}', field.get('type'), route + [(data_type.get('iecname'), name, types[field.get('type')].get('iecname'), field.get('access', 'ReadWrite'))])
    else:
        leaf_paths[path] = route


for gvl in xml.find('NodeList')[0]:
    for var in gvl:
        name = f'{gvl.get("name")}.{var.get("name")}'
        walk(name, var.get('type'), [(gvl.get('name'), var.get('name'), types[var.get('type')].get('iecname'), var.get('access'))])

with args.audit.open(encoding='utf-8-sig', newline='') as source:
    used = {row['Zmienna'].split('Application.', 1)[1] for row in csv.DictReader(source, delimiter=';') if row['Odwołania w wygenerowanym projekcie']}

planned = set()
for file in ('actions.json', 'wskazania.csv'):
    source = (root / 'outputs/vijeo-fix' / file).read_text(encoding='utf-8-sig')
    for name in re.findall(r'_SoM\.KEB1\.Application\.(GVL_\w+(?:\.\w+|\[\d+\])+)', source):
        while name not in leaf_paths and '.' in name:
            name = name.rsplit('.', 1)[0]
        if name in leaf_paths:
            planned.add(name)

required = used | planned | {name for name in leaf_paths if name.startswith('Constants.')}
missing = required - leaf_paths.keys()
if missing:
    raise ValueError(f'Unresolved HMI references: {missing}')

selection = defaultdict(dict)
for path in sorted(required):
    for signature, member, var_type, access in leaf_paths[path]:
        selection[signature][member] = {'type': var_type, 'access': access}

def will_export(route):
    return all(member in selection[signature] for signature, member, _, _ in route)

expected = {path for path, route in leaf_paths.items() if will_export(route)}
print('Observed:', len(used), 'planned:', len(planned), 'required:', len(required), 'compact exported:', len(expected), 'previous:', len(leaf_paths))
for name in ['ST_StationAlarmEntry', 'ST_VijeoExchange', 'ST_RobotHmiCmd', 'ST_RobotHmiRequest']:
    print(name, sorted(selection[name]))
if not required <= expected:
    raise ValueError('Required symbol would be dropped')
(here / 'plan.json').write_text(json.dumps({'members': selection, 'required': sorted(required), 'expected': sorted(expected)}, ensure_ascii=False, indent=2), encoding='utf-8')
