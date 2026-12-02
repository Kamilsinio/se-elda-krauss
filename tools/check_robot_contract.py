"""Read-only audit of the symbolic FANUC/PLC contract; never configures devices."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVENTS = ('blisterPicked', 'blisterPlaced', 'blisterFinished', 'spacerPlaced',
          'productsPlaced', 'samplesPlaced', 'layerFinished', 'stackFinished',
          'immPickupCompleted', 'rejectsPlaced')

def validate(contract: dict) -> list[str]:
    errors = []
    def check(condition, message):
        if not condition:
            errors.append(message)
    check(contract.get('contract_version') == 2, 'Unsupported contract version')
    check(contract.get('status') == 'SPECIFIED_NOT_DEPLOYED', 'Unexpected deployment status')
    signals = contract.get('signals', [])
    ids = [s.get('id', '') for s in signals]
    check(len(ids) == len(set(ids)), 'Duplicate signal ID')
    by_id = {s.get('id'): s for s in signals}
    check('imm.mouldAreaFree' in contract.get('extensions', {})
          and not any(name.startswith(('p2r.imm.', 'r2p.imm.')) and name.endswith('.mouldAreaFree') for name in ids),
          'Mould-area-free belongs outside the cyclic v2 contract')
    required = {'id', 'direction', 'type', 'kind', 'meaning', 'owner', 'validity', 'on_invalid', 'hardware_address'}
    for s in signals:
        name = s.get('id', '<missing>')
        check(required <= s.keys(), f'Missing metadata: {name}')
        check(bool(re.fullmatch(r'(p2r|r2p)\.[A-Za-z0-9_.]+', name)), f'Invalid ID: {name}')
        expected = 'PLC_TO_ROBOT' if name.startswith('p2r.') else 'ROBOT_TO_PLC'
        check(s.get('direction') == expected, f'Wrong direction: {name}')
        check(s.get('type') in {'BOOL', 'UINT'}, f'Unsupported type: {name}')
        check(s.get('kind') in {'level', 'value', 'request', 'ack', 'result'}, f'Unsupported kind: {name}')
        check(s.get('validity') in {'BOOT', 'SESSION'}, f'Missing validity: {name}')
        check(s.get('hardware_address') is None, f'Unverified hardware address: {name}')
        for field in ('meaning', 'owner', 'on_invalid'):
            check(bool(str(s.get(field, '')).strip()), f'Empty {field}: {name}')
    for d in ('p2r', 'r2p'):
        for field in ('version', 'ready', 'heartbeat', 'syncRequest', 'syncAck'):
            check(d + '.link.' + field in by_id, f'Missing link field: {d}.{field}')
    for event in EVENTS:
        for d, suffix, kind in [('r2p', 'req', 'request'), ('p2r', 'ack', 'ack')]:
            key = f'{d}.event.{event}.{suffix}'
            check(key in by_id and by_id[key].get('kind') == kind, f'Missing event channel: {key}')
    for event in ('productsPlaced', 'samplesPlaced', 'rejectsPlaced'):
        for field in ('count', 'cycleId', 'stackId'):
            check(f'r2p.event.{event}.{field}' in by_id, f'Missing independent event payload: {event}.{field}')
    for name in ('p2r.imm.batchCount', 'p2r.production.startToken'):
        check(name in by_id and by_id[name].get('type') == 'UINT' and by_id[name].get('validity') == 'SESSION', 'Missing v2 cycle/start field: ' + name)
    for number in range(1, 6):
        for d, fields in [('r2p', ('cmdValid', 'hold', 'blowReq')), ('p2r', ('valid', 'ok', 'holdApplied', 'accepted', 'busy', 'blowAck', 'blowResult', 'reason'))]:
            for field in fields:
                check(f'{d}.vac.{number}.{field}' in by_id, f'Missing vacuum channel: {number}.{field}')
    for number in range(501, 506):
        for d, fields in [('r2p', ('home', 'work')), ('p2r', ('valid', 'atHome', 'atWork', 'acceptedHome', 'acceptedWork', 'busy', 'reason'))]:
            for field in fields:
                check(f'{d}.cyl.V{number}.{field}' in by_id, f'Missing cylinder channel: V{number}.{field}')
    return errors

def main() -> int:
    contract = json.loads((ROOT / 'docs/robot-plc-signals.json').read_text(encoding='utf-8'))
    errors = validate(contract)
    for error in errors:
        print('ERROR:', error)
    if errors:
        return 1
    print(f"PASS static: {len(contract['signals'])} signal definitions")
    print('NOT RUN by this audit: PLC compile, FANUC import, protocol simulation, FAT/SAT')
    return 0

if __name__ == '__main__':
    sys.exit(main())
