"""Mapa wskazań dla edytora Vijeo. Panel*.java i wykaz symboli są tylko odczytywane."""
import argparse
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PANELS = Path('C:/Users/Public/Documents/Vijeo-Designer 6.3/_sim/HMIG2U_HMIDT351')
SYMBOLS = ROOT / 'docs/hmi-vijeo-symbols.md'
TARGET = ROOT / 'outputs/vijeo-fix/wskazania.csv'
PREFIX = '_SoM.KEB1.Application.'
HMI = 'GVL_HMI.'
V = HMI + 'vijeo.'
IO = V + 'value.'
ROBOT_VALID = HMI + 'hmiV2.state.xRobotDataValid'
STATION_VALID = HMI + 'hmiV2.station.dataValid'
POLICY = V + 'alarms.policyReady'
SOURCE_COUNTS = {101: 20, 102: 14, 103: 12, 104: 15, 111: 20, 112: 14, 113: 12, 114: 15}
BINDING = re.compile(
    r'^\s*((?:Voyant|NumericDisplay)\d+)\.(?:controlTag01|variable)\s*=\s*TagDB\.'
    + re.escape(PREFIX) + r'(GVL_[\w.\[\]]+);'
)


def valid_for(tag):
    return tag.replace(IO, V + 'valid.', 1) if tag.startswith(IO) else ''


def read_panel(folder, number):
    lines = (folder / f'Panel{number}.java').read_text(encoding='utf-16').splitlines()
    java = '\n'.join(lines)
    name = re.search(r'return "([^"]+)";', java)[1]
    strings = {int(i): json.loads(f'"{text}"') for i, text in
               re.findall(r'textStrings\[(\d+)\]\s*=\s*"(.+)";', java)}
    # Identyfikatory tekstów nie są numerami obiektów Text ani numerami lamp.
    labels = {}
    for match in re.finditer(r'CgpMLText Text(\d+) = new CgpMLText\s*\((.*?)\);', java, re.S):
        index = int(re.search(r'(\d+),\s*// stringID', match[2])[1])
        labels[int(match[1])] = ' '.join(strings.get(index, '').split())
    bindings = {}
    for i, line in enumerate(lines, 1):
        m = BINDING.match(line)
        if not m:
            continue
        obj, tag = m.groups()
        if obj in bindings:
            raise ValueError(f'Powtórzone wiązanie {number} / {obj}')
        bindings[obj] = i, tag
    return name, java, labels, bindings


def build(folder, symbols):
    roles = dict((tag, mode) for mode, tag in re.findall(
        r'^(RW?)\s+(GVL_\S+)', symbols.read_text(encoding='utf-8-sig'), re.M))
    rows = []
    for panel in [*SOURCE_COUNTS, 115, 121, 122, 123, 124, 125, 201]:
        name, java, labels, bindings = read_panel(folder, panel)
        direct = {obj for obj, (_, tag) in bindings.items() if tag.startswith(IO)}
        if panel in SOURCE_COUNTS and len(direct) != SOURCE_COUNTS[panel]:
            raise ValueError(f'Panel {panel} ma {len(direct)} lampek value. Sprawdź wersję grafiki.')
        covered = set()

        def add(obj, label, tag=None, checks=(), note='', *, extra=False, kind='BOOL', unit='', places=''):
            line, old = bindings[obj]
            current = '' if extra else old
            if not extra:
                if obj in covered:
                    raise ValueError(f'Powtórzony obiekt {panel} / {obj}')
                covered.add(obj)
            if tag is None:
                tag = old
            if valid_for(tag):
                checks = (valid_for(tag),)
            for path in (tag, valid_for(current), *checks):
                if path and path not in roles:
                    raise ValueError(f'Poza wykazem symboli, panel {panel} / {obj}, {path}')
            mode = roles.get(tag, '')
            if mode == 'RW' and not tag.startswith(V + 'elevatorSpeedEdit.'):
                raise ValueError(f'Nieoczekiwany zapis {tag}')
            original = ''
            if obj.startswith('NumericDisplay') and not extra:
                props = dict(re.findall(rf'\b{obj}\.(enableInput|decimalPlaces|dataType) = ([\w.]+);', java))
                original = ' / '.join((props['dataType'].split('_')[-1],
                                       'edycja' if props.get('enableInput') == 'true' else 'odczyt',
                                       f"miejsca po przecinku {props['decimalPlaces']}"))
            action = ('Dodaj' if extra else 'Wyłącz' if not tag else 'Przepnij' if tag != old
                      else 'Sprawdź format i tryb' if original else 'Zachowaj źródło i sprawdź jakość')
            rows.append({
                'Panel': panel, 'Ekran': name, 'Obiekt': 'Nowy' if extra else obj,
                'Obok obiektu': obj if extra else '', 'Plik': f'Panel{panel}.java', 'Wiersz odniesienia': line,
                'Opis wskazania': label, 'Tag w wygenerowanej grafice': PREFIX + current if current else '',
                'Para valid dla starego value (brak w grafice)': PREFIX + valid_for(current) if valid_for(current) else '',
                'Obecny format': original, 'Działanie w edytorze': action,
                'Tag docelowy': PREFIX + tag if tag else 'Brak danych',
                'Warunki PLC wymagane równocześnie': ' AND '.join(PREFIX + v for v in checks),
                'Jakość w Vijeo': ('Aktualny heartbeat PLC i isDataQualityGood() dla wartości oraz wszystkich warunków'
                                   if tag else 'Brak potwierdzonego przypisania'),
                'Gdy brak jakości lub warunku': 'Brak danych, ukryj wartość i zablokuj zapis',
                'Tryb docelowy': {'R': 'Tylko odczyt', 'RW': 'Edycja bufora'}[mode] if tag else 'Wyłączony',
                'Typ PLC': kind if tag else '', 'Jednostka': unit, 'Miejsca po przecinku': places,
                'Uwagi do odbioru': note,
            })

        def lamp(no, *args, **kwargs):
            add(f'Voyant{no:02}', *args, **kwargs)

        def number(no, *args, **kwargs):
            add(f'NumericDisplay{no:02}', *args, **kwargs)

        if panel == 101:
            for index, (obj, text) in enumerate(((8, 16), (1, 2), (2, 3))):
                if labels[text] != f'P{index + 1}':
                    raise ValueError(f'Zmieniona etykieta pozycji {panel} / {obj}')
                lamp(obj, labels[text] + ' zajęta', V + f'occupied[{index}]', (V + f'positionsValid[{index}]',))
            lamp(34, labels[31], '', note='Usunąć lampkę i etykietę: osobna bariera ST.1 nie występuje.')
            lamp(35, 'Komenda taśmy załadunku', HMI + 'hmiStatus.xConvTopRunning', (V + 'valid.ctrl_KF30',),
                 'Lampka wskazuje komendę PLC. Postój wymaga osobnego potwierdzenia.')
        if panel == 111:
            for obj, idx, text in [(1, 1, 4), (2, 2, 9), (8, 3, 14), (34, 0, 21), (35, 4, 26)]:
                lamp(obj, labels[text] + ' · wymagane wznowienie', V + f'localRestartRequired[{idx}]',
                     (STATION_VALID,), 'Po usunięciu przyczyny wymagane nowe naciśnięcie.')
        if panel in (103, 113):
            lamp(3, 'V301 HOME', IO + 'ind_V301_HP', note='B304 dotyczy P7. Zachowaj go przy Voyant08.')
            for obj, index, pair in [(7, 0, 'V301_V302'), (14, 1, 'V303_V304')]:
                title = pair.replace('_', '/')
                lamp(obj, title + ' · ostrzeżenie', V + f'alarms.entries[{index + 8}].active',
                     (POLICY,), 'Zmień napis Praca na Ostrzeżenie i oddziel obie komendy.')
                for side in ('home', 'work'):
                    lamp(obj, f'{title} · komenda {side.upper()}', V + f'unloadCoils[{index}].{side}',
                         (V + 'valid.ctrl_' + pair,), 'Wyjście końcowe pary, osobno od krańcówek.', extra=True)
        if panel in (104, 114):
            for obj, alarm, valve in [(39, 40, 'V401'), (48, 49, 'V402')]:
                lamp(obj, valve + ' · komenda WORK', IO + 'ctrl_' + valve,
                     note='Komenda dla osłony magazynu. Zachowaj osobne HOME i WORK krańcówek.')
                lamp(alarm, 'Ostrzeżenie osłon magazynu', V + 'alarms.entries[10].active', (POLICY,),
                     'Wspólny alarm obu osłon. Oznacz wspólny zakres albo połącz z Voyant14.')
                if panel == 114:
                    lamp(obj, valve + ' · komenda HOME', 'GVL_Robot.storageOut.Q_' + valve + 'Home',
                         (V + 'valid.ctrl_' + valve,), 'Tylko podgląd wyjścia, bez sterowania.', extra=True)
            for obj, text, suffix, required, note in [
                (43, 7, 'RobotPermission', 'ind_KF9_KF10', 'Sygnał pozwolenia KF9/KF10.'),
                (6, 8, 'RobotAccessActive', 'ind_KF9_KF10', 'Rezerwacja robota. Nie potwierdza odryglowania.'),
                (7, 9, 'OperatorPermission', 'ind_KF11_KF12', 'Sygnał pozwolenia KF11/KF12.'),
                (9, 10, 'OperatorAccessActive', 'ind_KF11_KF12', 'Logiczny stan dostępu operatora.'),
                (10, 11, 'OperatorRequest', 'ind_S1', 'Żądanie operatora zapamiętane w PLC.'),
            ]:
                lamp(obj, labels[text], HMI + 'hmiStatus.xStorage' + suffix,
                     (STATION_VALID, V + 'valid.' + required), note)
            for obj, text in [(11, 12), (12, 13)]:
                lamp(obj, labels[text] + ' · powtórzona etykieta', '',
                     note='Odłącz B204. Potwierdź przeznaczenie przed powiązaniem. W wykazie brak potwierdzeń rygli magazynu.')
            for obj, side, i, channel in [(43, 'robota', 0, 'ind_KF9_KF10'), (7, 'operatora', 1, 'ind_KF11_KF12')]:
                lamp(obj, 'Wejście pozwolenia od strony ' + side, IO + channel, extra=True)
                lamp(obj, 'Komenda odryglowania od strony ' + side, IO + 'ctrl_KEC12_Q' + str(i),
                     note='Tylko diagnostyka komendy. Fizyczne położenie rygla pozostaje nieznane.', extra=True)
        for obj in sorted(direct - covered):
            old = bindings[obj][1]
            channel = old[len(IO):]
            desc = (channel.removeprefix('ind_').replace('_HP', ' HOME').replace('_WP', ' WORK')
                    .replace('ctrl_', 'Komenda WORK '))
            note = {
                'ind_B301': 'Potwierdź polaryzację przed opisaniem strefy jako wolnej.',
                'ind_B205': 'Czujnik krawędzi. Jego zgaśnięcie nie usuwa zapamiętanego ładunku.',
                'ctrl_V203': 'Komenda PLC. Pokaż krańcówki WORK i HOME oddzielnie.',
            }.get(channel, '')
            add(obj, desc, note=note)
        if panel == 115:
            lamp(48, labels[35], 'GVL_Robot.Plant.manualGripperHandover', (ROBOT_VALID,),
                 'Sprawdź obecność symbolu po imporcie XML. Brak danych wyklucza sterowanie.')
            for i, obj in enumerate((18, 27, 32, 37, 42)):
                key = V + f'vacuum[{i}].'
                label = f'V{509 + i} · '
                checks = (ROBOT_VALID, key + 'valid')
                lamp(obj, label + 'przedmuch', key + 'blow', checks,
                     'Pozostaw sterowanie wyłączone do odbioru. Sprawdź zwolnienie, utratę danych i utratę zgody.')
                lamp(obj, label + 'potwierdzenie przedmuchu', key + 'blowAck', checks,
                     'Potwierdzenie jest odrębne od stanu wyjścia. Sprawdź też wynik.', extra=True)
                lamp(obj, label + 'wynik przedmuchu', key + 'blowResult', checks, extra=True, kind='UINT', places=0)
        if panel in (121, 122, 123, 124):
            idx = panel - 121
            for obj, label, field in [(9, 'Rewizja edycji', 'stationEditRevision'), (10, 'Rewizja aktywna', 'stationRevision')]:
                number(obj, label, V + f'{field}[{idx}]', kind='UINT', places=0,
                       note='Wyłącz Input Mode i klawiaturę. Po Apply porównaj rewizję i nastawy aktywne.')
            if panel == 122:
                for obj, field, speed in [(11, 'Edit', 'slow'), (12, 'Actual', 'slow'), (13, 'Edit', 'fast'), (14, 'Actual', 'fast')]:
                    label = ('Wolna' if speed == 'slow' else 'Szybka') + ' prędkość windy'
                    number(obj, label, V + f'elevatorSpeed{field}.{speed}Hz', kind='REAL', unit='Hz', places=1,
                           note='Ustaw typ zmiennoprzecinkowy z jedną cyfrą po przecinku. Bez mnożnika 10.')
        if panel == 125:
            for obj, text, field in [(3, 2, 'MotionTimeout'), (4, 3, 'VacuumTimeout'), (5, 9, 'Stable'),
                                     (6, 6, 'Blow'), (7, 7, 'ReleaseTimeout')]:
                number(obj, labels[text].replace('Stabilizajca', 'Stabilizacja').replace(' [ms]', ''),
                       V + f'gripper{field}Ms', kind='UDINT', unit='ms', places=0,
                       note='Wartość publikuje PLC. Wyłącz Input Mode, klawiaturę i zapis.')
        if panel == 201:
            lamp(23, labels[22], HMI + 'hmiV2.state.xRobotHomeValid', (ROBOT_VALID,),
                 'Stan HOME wymaga aktualnych danych robota. Odłącz żądanie Reset.')
            for i, (obj, text) in enumerate(zip((2, 1, 3, 4, 7, 8, 9, 10, 11, 12, 13), (3, 1, 2, 4, 5, 6, 7, 8, 9, 10, 11)), 101):
                lamp(obj, f'KF{i} · {labels[text]}', IO + f'ind_KF{i}', note='Wejście Krauss. Oddziel żądania FANUC i decyzje PLC.')
            for obj, text, relay in [(14, 13, 202), (16, 16, 203), (18, 17, 205), (20, 18, 206)]:
                lamp(obj, 'FANUC · ' + labels[text], checks=(ROBOT_VALID,), note='Żądanie FANUC.')
                lamp(obj + 1, 'PLC · ' + labels[text], V + f'value.ctrl_KF{relay}', (V + f'valid.ctrl_KF{relay}',),
                     'Komenda wyjścia PLC po arbitrażu; bez fizycznego sprzężenia zwrotnego.')
    if sum(bool(r['Para valid dla starego value (brak w grafice)']) for r in rows) != 122:
        raise ValueError('Nie rozliczono dokładnie 122 istniejących wskazań value.')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panels', type=Path, default=PANELS)
    parser.add_argument('--output', type=Path, default=TARGET)
    parser.add_argument('--check', action='store_true', help='Porównaj zapisany CSV bez zapisu.')
    args = parser.parse_args()
    rows = build(args.panels, SYMBOLS)
    if args.check:
        with args.output.open(encoding='utf-8-sig', newline='') as stream:
            actual = list(csv.DictReader(stream, delimiter=';'))
        if actual != [{k: str(v) for k, v in row.items()} for row in rows]:
            raise SystemExit('CSV nie odpowiada odczytanym panelom i wykazowi symboli.')
    else:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        with args.output.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], delimiter=';')
            writer.writeheader()
            writer.writerows(rows)
    print(f'{len(rows)} pozycji, w tym 122 istniejące lampki value. '
          f'Brak danych dla {sum(row["Tag docelowy"] == "Brak danych" for row in rows)}.')


if __name__ == '__main__':
    main()
