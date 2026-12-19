"""Sprawdza eksport Machine Expert i uprawnienia dla akcji Vijeo, bez połączenia z PLC."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / 'outputs/plc-manual-frame-ack/plc_krauss_manual_ack.KEB1.Application.xml'


def fields(xml):
    root = ET.parse(xml).getroot()
    for element in root.iter():
        element.tag = element.tag.rsplit('}', 1)[-1]
    types = {v.attrib['name']: v for v in root.find('TypeList')}
    result = {}

    def walk(key, typ, writable):
        v = types[typ]
        if v.tag == 'TypeArray':
            low, high = (int(v[0].attrib[k]) for k in ('minrange', 'maxrange'))
            for i in range(low, high + 1):
                walk(f'{key}[{i}]', v.attrib['basetype'], writable)
        elif v.tag == 'TypeUserDef' and v.get('pouclass') == 'STRUCTURE':
            for field in v:
                walk(key + '.' + field.attrib['iecname'], field.attrib['type'],
                     writable and field.get('access', 'ReadWrite') == 'ReadWrite')
        else:
            if key in result:
                raise ValueError(f'Powtórzony symbol {key}')
            result[key] = (v.attrib['iecname'], writable)

    for gvl in root.find('NodeList')[0]:
        if gvl.attrib['name'].startswith("GVL_"):
            for var in gvl:
                walk(gvl.attrib['name'] + '.' + var.attrib['name'], var.attrib['type'],
                     var.attrib['access'] == 'ReadWrite')
    return result


def check():
    symbols = fields(EXPORT)
    doc = (ROOT / 'docs/hmi-vijeo-symbols.md').read_text(encoding="utf-8")
    expected = {k: r for r, k in re.findall(r'^(RW?)\s+(GVL_\S+)', doc, re.M)}
    if symbols.keys() != expected.keys():
        raise ValueError(f'Różnice eksportu {sorted(symbols.keys() ^ expected.keys())}')
    if (symbols['GVL_HMI.diManualReply'] != ('DINT', False) or
            symbols['GVL_HMI.diManualFrame'] != ('DINT', True) or
            symbols['GVL_HMI.diManualFrameAck'] != ('DINT', False)):
        raise ValueError('Niezgodny typ lub dostęp do ramki Manual')
    roots = {'.'.join(k.split('.')[:2]) for k, (_, writable) in symbols.items() if writable}
    if roots != {'GVL_HMI.hmiV2', 'GVL_HMI.vijeo', 'GVL_HMI.diManualFrame'}:
        raise ValueError(f'Niezgodna konfiguracja zapisu {roots}')
    for name, mode in expected.items():
        if mode == 'RW' and not symbols[name][1]:
            raise ValueError(f'Brak prawa zapisu {name}')
    scripts = (ROOT / 'outputs/vijeo-fix/actions.json').read_text(encoding='utf-8')
    calls = set(re.findall(r'_SoM\.KEB1\.Application\.(GVL_\w+[.\w\[\]]*)\.(\w+)\(', scripts))
    if not calls or scripts.count('_SoM.') != len(re.findall(r'_SoM\.KEB1\.Application\.GVL_', scripts)):
        raise ValueError('Niewłaściwe źródło zmiennych w skryptach panelu')
    for key, method in calls:
        if key not in symbols or (method == 'write' and expected[key] != 'RW'):
            raise ValueError(f'Niedozwolony dostęp {key}.{method}')
    print(f'{len(symbols)} pól, {len({key for key, _ in calls})} pól skryptów, zapis tylko w {sorted(roots)}.')


if __name__ == '__main__':
    check()
