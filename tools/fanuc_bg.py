"""Compile the controller sources and the KRSTAT snapshot reader for BG_STATUS."""
import re


SYSTEM_FLAGS = {
    'autoMode': 'F[432]', 't1Mode': 'F[433]', 't2Mode': 'F[434]',
    'inputSimulated': 'F[435]', 'outputSimulated': 'F[436]', 'estopActive': 'F[437]',
}
REGISTERS = {
    'publication': 'R[361]', 'sample': 'R[362]', 'sequence': 'R[363]',
    'previousSequence': 'R[364]', 'changedAt': 'R[365]', 'clock': 'R[366]',
    'safetyStatus': 'R[367]',
}
FRESH = 'F[445]'
SAMPLE_RADIX = 64
MAX_SEQUENCE = 65535
TASK_BITS = {'box': {'running': 1, 'paused': 2}, 'tray': {'running': 4, 'paused': 8}}
UOP_BITS = {'systemReady': 16, 'fault': 32}


def native_status(binding, raw, tasks, status_at, timeout):
    from fanuc_common import iff, no, put

    registers = REGISTERS
    sample = registers['sample']
    seq = registers['sequence']
    prev = registers['previousSequence']
    changed = registers['changedAt']
    now = registers['clock']
    if binding['task_monitor'] != 'KRSTAT':
        raise ValueError('Wymagany monitor MAIN_BOX i MAIN_TRAY: KRSTAT')

    def bit(ref, weight):
        return f'(({ref} DIV {weight}) MOD 2)=1'

    lines = [no(FRESH), put(now, '$FAST_CLOCK'), put(sample, registers['publication']),
             put(seq, f'{sample} DIV {SAMPLE_RADIX}'),
             iff(f'({now}<=0) OR ({timeout}<=0)', 'JMP LBL[892]'),
             iff(f'({seq}<1) OR ({seq}>{MAX_SEQUENCE})', 'JMP LBL[892]'),
             iff(f'({sample} MOD 1)<>0', 'JMP LBL[892]'),
             iff(f'({sample} MOD 4)=3', 'JMP LBL[892]'),
             iff(f'(({sample} DIV 4) MOD 4)=3', 'JMP LBL[892]'),
             iff(f'({status_at}<=0) OR ({now}<{status_at})', put(prev, 0)),
             iff(f'({now}-{status_at}>={timeout}) OR ({now}<{changed})', put(prev, 0)),
             iff(f'{prev}=0', 'JMP LBL[891]'),
             iff(f'{seq}<>{prev}', put(changed, now)), put(prev, seq),
             put(FRESH, f'({changed}>0) AND ({now}-{changed}<{timeout})'),
             'JMP LBL[893]', 'LBL[891]', put(prev, seq), put(changed, 0),
             'JMP LBL[893]', 'LBL[892]', put(prev, 0), put(changed, 0), 'LBL[893]']
    for mode, fields in tasks.items():
        for state, ref in fields.items():
            lines.append(put(ref, f'{FRESH} AND ({bit(sample, TASK_BITS[mode][state])})'))

    sources = binding['sources']
    fields = [name for name in raw if name not in ('taskRunning', 'taskPaused', 'immEntryPermit')]
    operand = r'(?:\$[A-Za-z_][A-Za-z0-9_.$\[\]]*|(?:UO|SI|SO|F|DI|DO)\[\d+\])'
    operators = r'[\s0-9().!<>=+*/-]*(?:(?:AND|OR|MOD|DIV)[\s0-9().!<>=+*/-]*)*'
    for name in fields:
        source = sources.get(name)
        if not source:
            lines.append(no(raw[name]))
            continue
        if name == 'estopActive' and source == '$MOR.$SAFETY_STAT':
            safety = registers['safetyStatus']
            lines.append(put(safety, source))
            source = f'(({safety} MOD 4)>0) OR ({bit(safety, 64)})'
        elif name in UOP_BITS and source == f'KRSTAT.{name}':
            source = f'{FRESH} AND ({bit(sample, UOP_BITS[name])})'
        elif not re.search(operand, source) or not re.fullmatch(operators, re.sub(operand, ' ', source)):
            raise ValueError(f'Niepoprawne zrodlo {name}: {source}')
        lines.append(put(raw[name], source))
    lines.append(iff(f'{raw["t1Mode"]} OR {raw["t2Mode"]}', no(raw['autoMode'])))

    entry_di = binding['space_entry_di']
    if entry_di is not None and (type(entry_di) is not int or not 1 <= entry_di <= 4096 or 121 <= entry_di <= 248):
        raise ValueError(f'SPACE_ENTRY wymaga DI spoza ramki v2: {entry_di}')
    lines.append(put(raw['immEntryPermit'], f'DI[{entry_di}]') if entry_di else no(raw['immEntryPermit']))
    return lines, entry_di is not None and all(sources.get(name) for name in fields)
