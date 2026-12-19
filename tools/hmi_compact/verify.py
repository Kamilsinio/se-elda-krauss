from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parents[2]
here = root / 'tmp/hmi-symbol-compact'
sys.path.insert(0, str(root / 'tools'))
from check_vijeo_symbols import fields

baseline = fields(root / 'outputs/plc-manual-frame-ack/plc_krauss_manual_ack.KEB1.Application.xml')
compact_path = here / 'plc_krauss_compact_hmi.KEB1.Application.xml'
if not compact_path.exists():
    compact_path = root / 'outputs/plc-hmi-compact/plc_krauss_compact_hmi.KEB1.Application.xml'
compact = fields(compact_path)
plan = json.loads((here / 'plan.json').read_text(encoding='utf-8'))
needed = {name for name in plan['required'] if name.startswith('GVL_')}
expected = {name for name in plan['expected'] if name.startswith('GVL_')}
missing = needed - compact.keys()
changed = {name: (baseline.get(name), value) for name, value in compact.items() if baseline.get(name) != value}
print('Previous exported GVL fields:', len(baseline))
print('Compact exported GVL fields:', len(compact))
print('Required GVL fields:', len(needed))
print('Missing:', sorted(missing))
print('Changed or added types/access:', changed)
print('Expected difference:', sorted(expected ^ compact.keys())[:30], 'count=', len(expected ^ compact.keys()))
if missing or changed or compact.keys() != expected:
    raise SystemExit('Compact symbol verification failed')
print('PASS: all required fields present and symbol rights and types preserved')
