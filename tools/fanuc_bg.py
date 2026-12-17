"""Generate the cyclic TP programs for the installed v2 rack profile."""
import re


SYSTEM_FLAGS = {
    'autoMode': 'F[432]', 't1Mode': 'F[433]', 't2Mode': 'F[434]',
    'inputSimulated': 'F[435]', 'outputSimulated': 'F[436]', 'estopActive': 'F[437]',
}
REGISTERS = {'safetyStatus': 'R[367]'}
NATIVE_SOURCES = {
    'space_entry_di': 249,
    'sources': {
        'autoMode': 'F[432] AND !F[433] AND !F[434]',
        't1Mode': 'F[433] AND !F[432] AND !F[434]',
        't2Mode': 'F[434] AND !F[432] AND !F[433]',
        'tpEnabled': 'DO[108]',
        'systemReady': 'DO[102]',
        'estopActive': '$MOR.$SAFETY_STAT',
        'fault': 'DO[106]',
        'inputSimulated': 'F[435]',
        'outputSimulated': 'F[436]',
        'home': '($REFPOS1[1].$ENABLED=1) AND ($REFPOS1[1].$ATPERCH=1)',
    },
}
STARTUP = {
    'state': 'R[368]', 'token': 'R[369]', 'startedAt': 'R[370]', 'software': 'R[371]', 'error': 'R[372]',
    'eligible': 'F[446]', 'vacuumClear': 'F[447]', 'terminal': 'F[448]',
    'ready': 'F[449]', 'active': 'F[450]', 'operatorChecked': 'F[451]',
}
PURGE_TIMEOUT_TICKS = 65536


def native_status(profile, raw, tasks, gb):
    from fanuc_common import iff, no, put

    sources = profile['sources']
    lines = []
    fields = [name for name in raw if name not in ('taskRunning', 'taskPaused', 'immEntryPermit')]
    operand = r'(?:\$[A-Za-z_][A-Za-z0-9_.$\[\]]*|(?:UO|SI|SO|F|DI|DO)\[\d+\])'
    operators = r'[\s0-9().!<>=+*/-]*(?:(?:AND|OR|MOD|DIV)[\s0-9().!<>=+*/-]*)*'
    for name in fields:
        source = sources.get(name)
        if not source:
            lines.append(no(raw[name]))
            continue
        if name == 'estopActive' and source == '$MOR.$SAFETY_STAT':
            safety = REGISTERS['safetyStatus']
            lines.append(put(safety, source))
            source = f'(({safety} MOD 4)>0) OR ((({safety} DIV 64) MOD 2)=1)'
        elif not re.search(operand, source) or not re.fullmatch(operators, re.sub(operand, ' ', source)):
            raise ValueError(f'Niepoprawne zrodlo {name}: {source}')
        lines.append(put(raw[name], source))

    entry_di = profile['space_entry_di']
    if entry_di is not None and (type(entry_di) is not int or not 1 <= entry_di <= 4096 or 121 <= entry_di <= 248):
        raise ValueError(f'SPACE_ENTRY wymaga DI spoza ramki v2: {entry_di}')
    lines.append(put(raw['immEntryPermit'], f'DI[{entry_di}]') if entry_di else no(raw['immEntryPermit']))
    for name, states in tasks.items():
        request = gb[name + 'Request']
        other = gb[('tray' if name == 'box' else 'box') + 'Request']
        lines.extend([put(states['running'], f'{request} AND !{other} AND DO[103] AND !DO[104]'),
                      put(states['paused'], f'{request} AND !{other} AND DO[104]')])
    return lines, entry_di is not None and all(sources.get(name) for name in fields)


def flatten(programs, entry):
    """Expand private fragments to instructions supported by Normal BG Logic."""
    next_label = 0

    def label():
        nonlocal next_label
        next_label += 1
        return f'LBL[{next_label}]'

    def expand(lines):
        labels = {line: label() for line in lines if re.fullmatch(r'LBL\[\d+\]', line)}
        for line in lines:
            line = re.sub(r'LBL\[\d+\]', lambda match: labels[match[0]], line)
            call = re.fullmatch(r'(?:(IF \((.*)\)),)?CALL (\w+)', line)
            if not call:
                yield line
                continue
            skip = label() if call[1] else None
            if skip:
                yield f'IF (!({call[2]})),JMP {skip}'
            yield from expand(programs[call[3]])
            if skip:
                yield skip

    lines = list(expand(entry))
    labels = {line: i for i, line in enumerate(lines) if line.startswith('LBL[')}
    for i, line in enumerate(lines):
        if jump := re.search(r'JMP (LBL\[\d+\])', line):
            assert labels[jump[1]] > i, line
    return lines


def startup_fragments(com, shared, modes):
    """Request all five blows together, then wait for terminal and neutral frames."""
    from fanuc_common import iff, no, put, yes

    c=com['controls'];rx=com['rx'];app=com['application'];buf=com['output_bool']
    raw=shared['native'];gb=shared['flags'];owner=shared['owner'];s=STARTUP
    blows=[ch for ch in com['channels'] if ch['kind']=='blow']
    token=rx['p2r.production.startToken']
    vacuum=[yes(s['vacuumClear'])]
    for ch in blows:
        key=f'p2r.vac.{ch["number"]}'
        vacuum.append(put(s['vacuumClear'],f'{s["vacuumClear"]} AND {rx[key+".valid"]} AND !{rx[key+".ok"]} AND !{rx[key+".holdApplied"]}'))
    before=[no(s['eligible']),no(s['active']),iff(f'{s["state"]}=40','JMP LBL[99]')]
    for n,name in [(1,'box'),(2,'tray')]:
        mode=modes[name.upper()]
        b=mode['flags'];p=mode['runtime']
        before.append(iff(f'({owner}={n}) AND {shared["tasks"][name]["running"]}',yes(s['eligible'])))
        before.append(iff(f'({owner}={n}) AND ({p["state"]}<>710) AND ({p["state"]}<>10)',no(s['eligible'])))
        home_approval=mode['local_points']['1']['approval']
        for cond in [f'({b["armed"]} AND ({s["state"]}<>20)) OR {b["batchAssigned"]} OR ({p["remaining"]}<>0)',
                     f'!{b["cfgApplied"]} OR !{b["profileApproved"]} OR !{b["motionApproved"]} OR !{b["alarmApproved"]}',
                     f'{b["needsRecovery"]} OR !{home_approval}']:
            before.append(iff(f'({owner}={n}) AND ({cond})',no(s['eligible'])))
    for cond in [c['session'],gb['statusValid'],raw['home'],raw['autoMode'],
                 '!'+raw['tpEnabled'],raw['systemReady'],'!'+raw['estopActive'],'!'+raw['fault'],
                 '!'+raw['inputSimulated'],'!'+raw['outputSimulated'],'!'+c['guardRequest'],'!'+c['protocolFault'],
                 rx['p2r.production.orderActive'],rx['p2r.production.withRobot'],rx['p2r.production.newOperationPermit'],
                 '!'+rx['p2r.production.criticalBlock'],'!'+rx['p2r.production.recoveryRequired'],
                 '!'+rx['p2r.production.stopRequest'],'!'+rx['p2r.production.endOrderRequest'],
                 app['r2p.production.loadKnown'],f'({app["r2p.production.loadMask"]}=0)',
                 f'({rx["p2r.production.expectedProgram"]}={owner})']:
        before.append(put(s['eligible'],f'{s["eligible"]} AND {cond}'))
    before += [iff(f'({s["state"]}=20) AND ({token}={s["token"]}) AND {s["eligible"]} AND {s["vacuumClear"]}','JMP LBL[99]'),
               iff(f'{s["state"]}=20','JMP LBL[91]'),
               iff(f'!{s["eligible"]} AND ({s["state"]}=10)','JMP LBL[91]'),
               iff(f'!{s["eligible"]}','JMP LBL[90]'),
               iff(f'({s["state"]}=10) AND ({token}<>{s["token"]})','JMP LBL[91]'),
               iff(f'({s["state"]}=10) AND ({c["now"]}-{s["startedAt"]}>={PURGE_TIMEOUT_TICKS})','JMP LBL[92]'),
               iff(f'{s["state"]}=10','JMP LBL[95]'),
               iff(f'{token}={s["token"]}','JMP LBL[99]'),
               put(s['token'],token)]
    for ch in blows:
        before.append(iff(f'{ch["ack"]} OR ({ch["state"]}<>0) OR {ch["submit"]}','JMP LBL[93]'))
    # Confirm valid feedback and no applied holding command before releasing air.
    for ch in blows:
        key=f'p2r.vac.{ch["number"]}'
        before.append(iff(f'!{rx[key+".valid"]} OR {rx[key+".holdApplied"]}','JMP LBL[93]'))
    before.extend([put(s['startedAt'],c['now']),put(s['state'],10)])
    for ch in blows:
        key=f'r2p.vac.{ch["number"]}'
        before.extend([put(ch['status'],0),no(app[key+'.hold']),yes(app[key+'.cmdValid']),yes(ch['submit'])])
    before += ['JMP LBL[95]', 'LBL[90]',put(s['token'],token),'JMP LBL[99]',
               'LBL[91]',put(s['error'],1811),'JMP LBL[94]',
               'LBL[92]',put(s['error'],1812),'JMP LBL[94]',
               'LBL[93]',put(s['error'],1813),'JMP LBL[94]',
               'LBL[94]','CALL PURGE_CANCEL','JMP LBL[99]',
               'LBL[95]',yes(s['active']),'LBL[99]']
    cancel=[put(s['state'],0),put(s['token'],token),no(s['active']),no(s['ready']),no(c['appArm'])]
    after=[iff(f'!{s["active"]}','JMP LBL[99]'),iff(c['protocolFault'],'JMP LBL[91]'),yes(s['terminal'])]
    for ch in blows:
        key=f'r2p.vac.{ch["number"]}'
        cancel.extend([no(app[key+'.cmdValid']),no(app[key+'.hold']),no(ch['submit']),
                       put(ch['state'],0),no(buf[ch['output']]),no(buf[key+'.cmdValid']),no(buf[key+'.hold'])])
        after.extend([iff(f'({ch["status"]}<>10) AND ({ch["status"]}<>20)','JMP LBL[91]'),
                      put(s['terminal'],f'{s["terminal"]} AND ({ch["status"]}=20) AND ({ch["state"]}=0) AND !{ch["ack"]}')])
    after += [iff(f'!{s["terminal"]}','JMP LBL[99]'),
              iff(f'!{s["vacuumClear"]}','JMP LBL[92]'),
              'CALL PURGE_CANCEL',put(s['state'],20),yes(s['ready']),put(s['error'],0),'JMP LBL[99]',
              'LBL[91]',put(s['error'],1814),'JMP LBL[93]',
              'LBL[92]',put(s['error'],1815),
              'LBL[93]','CALL PURGE_CANCEL','LBL[99]']
    return {'VACUUM_CLEAR':vacuum,'PURGE_BEGIN':before,'PURGE_END':after,'PURGE_CANCEL':cancel}


def plc_scan(template, status, comm, shared, modes):
    from fanuc_common import iff, no, put, yes

    c=comm['controls'];rx=comm['rx'];app=comm['application'];buf=comm['output_bool'];s=STARTUP
    status_at=c['mockClock'];guard_at=c['testResult'];now=c['now']
    peer=rx['p2r.link.heartbeat']
    plc_ready=rx['p2r.link.ready'];peer_req=rx['p2r.link.syncRequest'];peer_ack=rx['p2r.link.syncAck']
    seq={**template,**startup_fragments(comm,shared,modes)}
    heartbeat=next(v for v in template['RC_MON'] if v.startswith('GO['))
    clock=f'({now}>0) AND ({now}>={status_at}) AND ({now}-{status_at}<{c["serviceTimeout"]})'
    version=2612172
    boot=[put(now,'$FAST_CLOCK'), iff(f'({s["software"]}={version}) AND ({clock})','JMP LBL[1]'),
          put(s['software'],version),put(c['lastPeerHeartbeat'],peer),
          no(c['peerSeen']),put(c['heartbeatAt'],now),put(c['lastNow'],now),
          put(c['heartbeatPeriod'],64),put(c['peerTimeout'],512),put(c['serviceTimeout'],256),put(c['syncTimeout'],2048),
          'CALL RC_DROP','CALL PURGE_CANCEL','LBL[1]',no(c['test']),yes(c['run']),yes(c['configured'])]
    monitor=[iff(f'{peer}<>{c["lastPeerHeartbeat"]}',put(c['peerChangedAt'],now)),
             iff(f'{peer}<>{c["lastPeerHeartbeat"]}',yes(c['peerSeen'])),put(c['lastPeerHeartbeat'],peer),
             put(c['bgHealthy'],f'({guard_at}>0) AND ({now}>={guard_at}) AND ({now}-{guard_at}<{c["serviceTimeout"]})'),
             put(c['monitorOk'],f'{c["bgHealthy"]} AND {c["peerSeen"]} AND ({rx["p2r.link.version"]}=2)'),
             put(c['monitorOk'],f'{c["monitorOk"]} AND ({now}-{c["peerChangedAt"]}<{c["peerTimeout"]})')]
    seq['STATUS']=[v for v in status if not v.startswith(status_at+'=')]
    # One invalidation path. A fresh bilateral sync and PLC recovery approval
    # are required before the link moves from 30 to 40 after any drop.
    state=c['state']
    link=[iff(f'!{c["monitorOk"]}','JMP LBL[10]'),
          iff(f'({state}=40) AND ({c["protocolFault"]} OR {c["guardRequest"]} OR {peer_req})','JMP LBL[10]'),
          iff(f'({state}=40) AND {c["wasSession"]} AND !{plc_ready}','JMP LBL[10]'),
          'JMP LBL[11]','LBL[10]','CALL RC_DROP','LBL[11]',iff(f'!{c["monitorOk"]}','JMP LBL[90]')]
    link += template['RC_LINK'][3:template['RC_LINK'].index(yes(c['allAckLow']))+1]
    link += [put(c['allAckLow'],f'{c["allAckLow"]} AND !{ch["ack"]}') for ch in comm['channels']]
    link += [put(c['recover'],f'({state}=30) AND {c["allAckLow"]} AND {plc_ready} AND !{rx["p2r.samples.req"]}'),
             put(c['recover'],f'{c["recover"]} AND !{rx["p2r.production.recoveryRequired"]} AND !{rx["p2r.production.criticalBlock"]} AND !{c["guardRequest"]}'),
             iff(c['recover'],no(c['protocolFault'])),iff(c['recover'],put(state,40)),
             iff(f'(({state}=10) OR ({state}=20)) AND ({now}-{c["stateSince"]}>{c["syncTimeout"]})','JMP LBL[79]'),
             put(c['localReady'],f'({state}=40) AND {c["monitorOk"]}'),
             put(c['session'],f'{c["localReady"]} AND {plc_ready} AND !{peer_req} AND !{peer_ack}'),
             iff(c['session'],yes(c['wasSession'])),'JMP LBL[90]',
             'LBL[79]',put(c['fault'],902),'LBL[80]','CALL RC_DROP','LBL[90]',
             iff(f'!{c["session"]} OR {rx["p2r.production.criticalBlock"]} OR {rx["p2r.production.recoveryRequired"]} OR {c["guardRequest"]}',no(c['appArm']))]
    seq['RC_LINK']=link
    raw=shared['native'];valid=shared['flags']['statusValid']
    allow=c['allowCommands']
    command_gates=[valid,raw['taskRunning'],'!'+raw['taskPaused'],raw['autoMode'],'!'+raw['tpEnabled'],
                   raw['systemReady'],'!'+raw['estopActive'],'!'+raw['fault'],
                   '!'+raw['inputSimulated'],'!'+raw['outputSimulated']]
    command_pos=seq['RC_CMD'].index('CALL RC_CYL')
    seq['RC_CMD'][command_pos:command_pos]=[put(allow,f'{allow} AND {cond}') for cond in command_gates]
    for ch in comm['channels']:
        if ch['kind']!='blow':
            continue
        submit=seq['RC_EVENTS'].index(no(ch['submit']))
        line=seq['RC_EVENTS'][submit+4]
        assert line.startswith(f'IF (!{c["allowCommands"]}),'),line
        seq['RC_EVENTS'][submit+4]=line.replace(f'!{c["allowCommands"]}',f'!{c["allowCommands"]} AND !{s["active"]}')
        k=f'r2p.vac.{ch["number"]}.cmdValid'
        original=put(buf[k],f'{app[k]} AND {c["allowCommands"]}')
        seq['RC_VAC'][seq['RC_VAC'].index(original)]=put(buf[k],f'{app[k]} AND ({c["allowCommands"]} OR {s["active"]})')
    # A protocol fault detected while constructing a frame cancels commands
    # and ready in that same frame, including commands already in flight.
    invalid=[iff(f'!{c["protocolFault"]} OR !{c["localReady"]}','JMP LBL[99]'),'CALL RC_DROP']
    invalid.extend(no(ref) for key,ref in buf.items() if not key.startswith('r2p.production.'))
    invalid += ['LBL[99]']
    seq['BOOT']=boot;seq['MONITOR']=monitor;seq['INVALID']=invalid
    seq['PURGE_DIAG']=[iff(f'({s["error"]}<>0) AND !{c["appArm"]}',put(app['r2p.production.waitCode'],s['error']))]
    tail=[iff(f'!{c["bgHealthy"]}','JMP LBL[99]'),
          iff(f'{now}-{c["heartbeatAt"]}<{c["heartbeatPeriod"]}','JMP LBL[99]'),
          put(c['heartbeat'],f'({c["heartbeat"]}+1) MOD 65536'),put(c['heartbeatAt'],now),'LBL[99]',
          put(status_at,now),heartbeat]
    return flatten(seq, ['! Ramka v2 i przedmuch startowy','CALL RC_RX','CALL BOOT','CALL MONITOR','CALL VACUUM_CLEAR','CALL STATUS','CALL RC_LINK',
                    'CALL PURGE_BEGIN','CALL RC_CMD','CALL PURGE_END','CALL INVALID','CALL PURGE_DIAG','CALL RC_TX']+tail)
