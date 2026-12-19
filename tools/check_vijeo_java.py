"""Kontrola składni po rozwinięciu makr, na bibliotekach Vijeo 6.3 i klasach _sim z 17.12.2026.

Test opcjonalny dla lokalnej instalacji. Nie zmienia katalogu _sim i nie wykonuje Build Target.
Numery klas odpowiadają tej konkretnej kopii wygenerowanego projektu.
"""
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
vd = Path(r'C:/Program Files (x86)/Schneider Electric/Vijeo-Designer 6.3')
rt = vd / 'Vijeo-Runtime/Public'
sim = Path(r'C:/Users/Public/Documents/Vijeo-Designer 6.3/_sim/HMIG2U_HMIDT351')


def verify(work):
    a = json.loads((ROOT / 'outputs/vijeo-fix/actions.json').read_text(encoding='utf-8'))
    scripts = {}
    for panel, buttons in a['buttons'].items():
        for key, slots in buttons.items():
            for event, src in zip(('press','hold','release'),slots):
                if src:
                    scripts[f'{panel} {key} {event}'] = src
    scripts.update(a['periodic'])
    scripts.update({'open_'+k:v for k,v in a['open'].items()})
    scripts['arm'] = a['arm']
    dest = work / 'Projects/HMIG2U_HMIDT351'
    dest.mkdir(exist_ok=True, parents=True)
    for file in [*sim.glob('_DDT*.class'), *sim.glob('_Folder*.class')]:
        if file.name not in ('_Folder1_34.class', '_Folder1_36.class'):
            shutil.copyfile(file, dest/file.name)
    def source(name, text):
        (work / (name+'.java')).write_text(text, encoding='ascii')
        return name+'.java'
    src = []
    for name, fields in [
        ('_Folder1_34', 'public CgpIntTag diManualFrame, diManualReply;'),
        ('_Folder1_36', 'public CgpDiscreteTag ManualFrameReady;')]:
        src.append(source(name, (sim/(name+'.java')).read_text(encoding='utf-16').rsplit('}',1)[0]+fields+'\n}\n'))
    tag = (sim/'TagDB.java').read_text(encoding='utf-16').split('public static _Folder1_30 _SoM;', 1)[0]
    src.append(source('TagDB', tag+'public TagDB() { super(2140); }\npublic static _Folder1_30 _SoM;\npublic static CgpIntTag '+', '.join(a['locals'])+';\n}\n'))
    head = (sim/'ActionScript1.java').read_text(encoding='utf-16').split('public void run()',1)[0]
    mac = '.getTagDataQuality() == CgpTag.TAG_QUALITY_GOOD'
    dll = (vd/'Vijeo-Frame/ScriptEngine.dll').read_bytes()
    for expected in [mac, '.isDataQualityGood()']:
        if expected.encode('utf-16-le') not in dll:
            raise ValueError(f"Nieznane rozwinięcie makra w tej wersji Vijeo: {expected}")
    prefix = re.compile(r'(?<![\w.])(_SoM|_CurPanelID|'+'|'.join(a['locals'])+r')(?=\.)')
    lines = []
    for i, (name, body) in enumerate(scripts.items(),1):
        body = prefix.sub(r'TagDB.\1',body)
        body = body.replace('.isDataQualityGood()',mac)
        cls = f'ActionScript{i}'
        lines.append(f'{cls} {name}')
        src.append(source(cls,head.replace('ActionScript1',cls)+'public void run()\n{\n'+body+'\n}\n}\n'))

    cp = f'{rt}/Perc/lib/PERClib.zip;{rt};.'
    proc = subprocess.run([rt/'Bin/jikes.exe','-Xstdout','-classpath',cp,'-d','.',*src],cwd=work, capture_output=True)
    data = proc.stdout + proc.stderr

    print(f'Jikes, {len(scripts)} akcji, {len(a["locals"])} zmiennych lokalnych, wynik {proc.returncode}, klasy {len(list(dest.glob("ActionScript*.class")))}')
    if data:
        print(data.decode('latin-1')[:2200])
        print('\n'.join(lines))
    return proc.returncode or int(len(list(dest.glob('ActionScript*.class'))) != len(scripts))


if __name__ == '__main__':
    (ROOT / 'tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='vjd-', dir=ROOT / 'tmp') as tmp:
        raise SystemExit(verify(Path(tmp)))
