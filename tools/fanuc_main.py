"""Compile two operator mains and guarded process stages from the TP templates."""
from __future__ import annotations
import json
import csv
import io
import re
from decimal import Decimal
from pathlib import Path
from fanuc_common import body, emit, put, yes, no, iff

STAGES = {
    'APPLY': ('Walidacja i zastosowanie nastaw', 'Zastosuj nastawy'),
    'EXIT': ('Zwolnienie wyboru programu', 'Zwolnij wybor'),
    'CHECK': ('Pozwolenia i przygotowanie nastepnego kroku', 'Sprawdz warunki'),
    'READY': ('Gotowosc i przypisanie partii', 'Gotowosc'),
    'PACK': ('Przygotowanie pustego nosnika', 'Pusty nosnik'),
    'IMM': ('Pobranie partii z formy', 'Pobranie z formy'),
    'DROP': ('Odkladanie detali, probek i odrzutow', 'Odkladanie'),
    'FULL': ('Rozliczenie nosnika i stosu', 'Pelny nosnik'),
    'STOP': ('Postoj i uzgadnianie stanu', 'Postoj i powrot'),
    'REPORT': ('Diagnostyka aktualnego kroku i timeout', 'Stan i timeout'),
    'BADSTATE': ('Nieznany krok technologii', 'Blad kroku'),
    'GUARD': ('Sprawdzenie pozwolen przed ruchem HOME', 'Blokady HOME'),
}
PHASE_STAGE = {'IDLE':'READY','TACK':'PACK','PICK':'IMM','PLACE':'DROP','FULL':'FULL','STOP':'STOP'}
STAGE_PREFIX = {'TRAY':'TR', 'BOX':'BX'}
STAGE_REMARKS = {
    'APPLY': '! Walidacja i zapis nastaw',
    'CHECK': '! Czekaj na nowy Start PLC',
    'GUARD': '! Blokady przed ruchem HOME',
}

NAMES={
    **{n:'PLC_'+n[3:] for n in ['RC_AREA','RC_CMD','RC_CYL','RC_IMM','RC_INIT','RC_LINK','RC_LIVE','RC_RX','RC_SMPL','RC_SVC','RC_TX','RC_VAC','RC_TEST']},
    'RC_MON':'BG_PLC','RC_TICK':'PLC_SCAN','RC_EVENTS':'PLC_EVT','RC_RECOV':'PLC_REC','RC_DROP':'PLC_LOST',
    'RB_GUARD':'BG_GUARD',
}
def names(text):
    return re.sub(r'\b(?:RC|RB)_[A-Z]+\b',lambda m:NAMES.get(m[0],m[0]),text)

TITLES={
 'BOOT':'Przyjecie lokalnego wyboru main i bazowego tokenu Start',
 'SAFE':'Sprawdzenie aktualnych pozwolen przed ruchem',
 'GROUP':'Wybor maski i ilosci kolejnej grupy detali',
 'OFFSET':'Obliczenie przesuniecia odkladania X Y Z',
 'SECT':'Obliczenie pojemnosci aktywnej sekcji pojemnika',
 'ASSIGN':'Przypisanie cyklu IMM i ilosci detali',
 'NEW':'Jawne przygotowanie nowego pustego kontekstu',
 'RECOV':'Uzgodnienie zachowanej partii po przerwaniu',
 'APPLY':'Sprawdzenie i zastosowanie nastaw operatora',
 'EXIT':'Zgloszenie zakonczenia wyboru programu',
 'IMMREQ':'Zadania do wtryskarki przez PLC',
 'FOLD':'Cele silownikow dla bezpiecznego przejazdu',
 'STRAIGHT':'Cele silownikow do pobrania z formy',
 'TARGET':'Cele silownikow dla wybranej grupy',
 'VACON':'Wlaczenie i potwierdzenie podcisnienia',
 'RELEASE':'Jednorazowe zlecenie zwolnienia ladunku',
 'RELEASED':'Potwierdzenie przedmuchu i zwolnienia ladunku',
 'DONE':'Sprawdzenie pelnego zakonczenia REQ ACK',
 'BLPICK':'Zgloszenie pobrania pustej tacki',
 'BLPLACE':'Zgloszenie odlozenia pustej tacki',
 'BLFULL':'Zgloszenie napelnienia pojedynczej tacki',
 'STACK':'Zgloszenie ukonczenia stosu lub pojemnika',
 'IMMPICK':'Zgloszenie wyjazdu z pobrana partia IMM',
 'PROD':'Rozliczenie odlozonych dobrych detali',
 'SAMPLE':'Rozliczenie odlozonych probek',
 'REJECT':'Rozliczenie odlozonych odrzutow',
 'LAYER':'Zgloszenie ukonczenia warstwy pojemnika',
 'SPACER':'Zgloszenie odlozenia przekladki',
 'BADSTATE':'Blad nieznanego kroku technologii',
 'HOME':'Dojazd do potwierdzonego HOME',
 'SRCIN':'Wejscie do zrodla pustej tacki lub przekladki',
 'SRCOUT':'Podniesienie i wyjazd ze zrodla',
 'SEARCH':'Ograniczony krok szukania po Z',
 'TRAYIN':'Odlozenie pustej tacki lub przekladki',
 'TRAYOUT':'Podniesienie i wyjazd po odlozeniu',
 'IMMIN':'Dojazd do wtryskarki',
 'PICK':'Wejscie i pobranie z formy',
 'RETRACT':'Wycofanie z detalami',
 'IMMOUT':'Wyjazd z formy',
 'PLACEIN':'Dojazd nad obszar odkladania produktow',
 'PLACEOUT':'Wyjazd znad produktow',
 'SAMPLEIN':'Wjazd do miejsca probek i odrzutow',
 'SAMPLEOUT':'Wyjazd z miejsca probek i odrzutow',
}
def title(name):
    token=name.split('_',1)[-1]
    if re.fullmatch(r'PROD\d+UP',token):return 'Podniesienie po zwolnieniu grupy '+re.search(r'\d+',token)[0]
    if re.fullmatch(r'PROD\d+',token):return 'Podejscie i odlozenie grupy '+re.search(r'\d+',token)[0]
    if re.fullmatch(r'SAMP\d+',token):return 'Odlozenie do probek lub odrzutow - grupa '+re.search(r'\d+',token)[0]
    return TITLES.get(token,'Obsluga procesu '+token)

def simplify_jumps(seq):
    """Remove only empty fall-through jumps, unreachable jumps and unused labels."""
    while True:
        targets=set(re.findall(r'JMP LBL\[(\d+)\]', '\\n'.join(seq)))
        active=[s for s in seq if not ((m:=re.fullmatch(r'LBL\[(\d+)\]',s)) and m[1] not in targets)]
        out=[]
        for i,s in enumerate(active):
            jump=re.search(r'JMP LBL\[(\d+)\]$',s)
            if jump:
                following=next((v for v in active[i+1:] if not v.startswith('!')),None)
                if following=='LBL['+jump[1]+']':continue
            previous=next((v for v in reversed(out) if not v.startswith('!')),None)
            if s.startswith('JMP ') and previous and previous.startswith('JMP '):continue
            out.append(s)
        if out==seq:return out
        seq=out

def consolidate(art,root):
    from fanuc_bg import REGISTERS, STARTUP, SYSTEM_FLAGS, plc_scan

    manifest={d:json.loads(art[root/f'fanuc-robot/{d}/resources.json']) for d in ('TRAY','BOX','COMMON')}
    shared=manifest['COMMON'];gb=shared['flags'];owner=shared['owner']
    comm=__import__('build_fanuc_comm').build(templates=True)
    com=json.loads(comm[root/'fanuc-robot/COMM/resources.json']);c=com['controls'];app=com['application'];rx=com['rx']
    programs={p.stem:body(text) for p,text in art.items() if p.suffix=='.LS'}
    output={p:text for p,text in art.items() if p.suffix!='.LS'}
    migration_targets={}
    for mode,folder,prefix in [(2,'TRAY','RT'),(1,'BOX','RX')]:
        m=manifest[folder];p=m['runtime'];b=m['flags']
        protocol_numbers=(47,48,481,482,485) if mode==2 else (151,152,483,484,486)
        fields=('applyRequest','exitRequest','dispatchReady','startHomeMove','loadRecipeRequest')
        for key,number in zip(fields,protocol_numbers):
            assert not any(a['bank']=='F' and a['number']==number for a in m['allocations']), (folder,key,number)
            b[key]=f'F[{number}]';m['allocations'].append(dict(name='control.'+key,bank='F',number=number))
        task=shared['tasks'][folder.lower()]
        child_names={stage:STAGE_PREFIX[folder]+'_'+stage for stage in STAGES}
        def call_stage(stage):
            return f'CALL {child_names[stage]}({mode})'
        def save_stage(stage,seq):
            name=child_names[stage]
            guard=[iff(f'AR[1]<>{mode}','JMP LBL[990]'),
                   iff(f'{owner}<>{mode} OR !{task["running"]} OR {task["paused"]}','JMP LBL[990]')]
            heading=[STAGE_REMARKS[stage]] if stage in STAGE_REMARKS else []
            code=simplify_jumps(heading+guard+seq+['LBL[990]'])
            has_motion=any(re.match(r'[JL] ',stmt) for stmt in code)
            output[root/f'fanuc-robot/{folder}/{name}.LS']=emit(name,names('\n'.join(code)).splitlines(),motion=has_motion)
        local_refs={shared['api_registers'][key]:m[group][field] for key in shared['api_registers'] for group,field in [key.split('.')]}
        local_refs.update({ref:b[key] for key,ref in shared['api_flags'].items()})
        serial=1000
        def label():
            nonlocal serial
            serial+=1
            assert serial<=32767,'Too many labels'
            return serial
        def fix(line):
            return re.sub(r'\b(?:R|F)\[\d+\]',lambda z:local_refs.get(z[0],z[0]),line)
        def expand(name,exit_to=None,overrides=None):
            if name in ('RF_READ','RF_WRITE'):
                if name=='RF_READ':return []
                return [iff(b['needsRecovery'],yes(c['guardRequest'])),iff(b['needsRecovery'],put(p['state'],900))]
            lines=[fix(v) for v in (overrides[name] if overrides and name in overrides else programs[name])]
            # No runtime mailbox; arguments and results are private R/F of this main.
            lines=[v for v in lines if shared['flags']['apiValid'] not in v]
            if any('JMP LBL[999]' in v for v in lines) and 'LBL[999]' not in lines:lines.append('LBL[999]')
            labels={int(z[1]):label() for v in lines if (z:=re.fullmatch(r'LBL\[(\d+)\]',v))}
            if exit_to is not None and 999 in labels:labels[999]=exit_to
            result=[]
            for line in lines:
                if exit_to is not None and line=='LBL[999]':continue
                line=re.sub(r'LBL\[(\d+)\]',lambda z:'LBL['+str(labels[int(z[1])])+']',line)
                call=re.fullmatch(r'(?:(IF \((.*)\)),)?CALL (\w+)',line)
                if call:
                    cond=call[2];callee=call[3]
                    if callee.startswith(('RC_','RB_','PLC_','BG_')):
                        result.append(names(line));continue
                    if callee==prefix+'_SAFE':
                        if cond:
                            skip=label()
                            result.append(iff('!('+cond+')',f'JMP LBL[{skip}]'))
                        result.extend([no(b['safe']),call_stage('GUARD')])
                        if cond:result.append(f'LBL[{skip}]')
                        continue
                    skip=label() if cond else None
                    if cond:result.append(iff('!('+cond+')',f'JMP LBL[{skip}]'))
                    result += expand(callee,overrides=overrides)
                    if skip:result.append(f'LBL[{skip}]')
                else:result.append(line)
            return result
        main_name='MAIN_'+folder
        other_request=gb['trayRequest' if mode==1 else 'boxRequest']
        lines=['! Operator sprawdzil chwytak',iff(other_request,yes(gb['conflict'])),iff(other_request,'JMP LBL[999]'),
               iff(f'({owner}<>0) AND ({owner}<>{mode})','JMP LBL[999]'),no(c['appArm']),
               no(STARTUP['ready']),put(STARTUP['state'],0),put(STARTUP['token'],rx['p2r.production.startToken'])]
        lines += expand(prefix+'_BOOT')
        lines += [no(b['startHomeMove']),no(b['loadRecipeRequest']),'LBL[1]',
                  iff(f'{m["native"]["t1Mode"]} AND {gb["initialized"]} AND !{STARTUP["operatorChecked"]}','JMP LBL[999]'),
                  iff(f'({owner}<>{mode}) AND !{gb["boxRequest" if mode==1 else "trayRequest"]}',no(b['selected'])),
                  iff(f'{owner}<>{mode}','JMP LBL[2]')]
        recipe_file=root/f'fanuc-robot/{folder}/recipe.json'
        recipe={name:0 for name in m['staging']}
        if recipe_file.is_file():
            recipe=json.loads(recipe_file.read_text(encoding='utf-8'),parse_float=Decimal)
            if not isinstance(recipe,dict) or recipe.keys()!=m['staging'].keys():
                raise ValueError(f'{recipe_file}: expected all staging fields from resources.json')
            if any(type(value) not in (int,Decimal) or not Decimal(value).is_finite() for value in recipe.values()):
                raise ValueError(f'{recipe_file}: expected finite numeric settings')
        recipe_skip=label()
        lines += ['! Receptura do staging',iff('!'+b['loadRecipeRequest'],f'JMP LBL[{recipe_skip}]'),
                  no(b['loadRecipeRequest']),no(b['applyRequest']),
                  iff(f'!{gb["ownershipSafe"]} OR {gb["conflict"]} OR !{c["session"]}',f'JMP LBL[{recipe_skip}]'),
                  iff(f'{b["armed"]} OR !{b["stationIdleConfirmed"]} OR {b["trayReady"]}',f'JMP LBL[{recipe_skip}]'),
                  iff(f'{b["batchAssigned"]} OR ({p["remaining"]}<>0)',f'JMP LBL[{recipe_skip}]')]
        for setting,ref in m['staging'].items():
            lines.append(put(ref,format(Decimal(recipe[setting]),'f')))
        lines.append(f'LBL[{recipe_skip}]')
        for action,key,remark in [('APPLY','applyRequest','! Zastosuj nastawy'),
                                  ('EXIT','exitRequest','! Zwolnij wybor programu')]:
            save_stage(action,expand(prefix+'_'+action))
            skip=label()
            lines += [remark,iff('!'+b[key],f'JMP LBL[{skip}]'),call_stage(action),no(b[key]),f'LBL[{skip}]']
        save_stage('GUARD',expand(prefix+'_SAFE'))
        save_stage('BADSTATE',expand(prefix+'_BADSTATE'))
        tick=programs[prefix+'_TICK'];begin=next(i for i,v in enumerate(tick) if v.startswith('SELECT '))
        end=next(i for i,v in enumerate(tick) if v.startswith('ELSE,CALL '))
        pre=tick[:begin]
        start_inhibited=f'!{STARTUP["ready"]} OR !{rx["p2r.production.newOperationPermit"]} OR {rx["p2r.production.stopRequest"]} OR {rx["p2r.production.endOrderRequest"]}'
        pre[0:0]=[iff(f'!{c["session"]} AND ({p["state"]}=710) AND !{b["armed"]}','JMP LBL[999]'),
                  iff(f'!{b["startHomeMove"]} OR !({start_inhibited})','JMP LBL[988]'),
                  no(b['startHomeMove']),no(b['armed']),no(c['appArm']),
                  no(STARTUP['ready']),put(STARTUP['state'],0),put(STARTUP['token'],rx['p2r.production.startToken']),
                  put(p['state'],710),'JMP LBL[999]','LBL[988]']
        start_check=next(i for i,v in enumerate(pre) if v.startswith(b['safe']+'=(') and rx['p2r.production.startToken'] in v)
        pre.insert(start_check+1,put(b['safe'],f'{b["safe"]} AND {STARTUP["ready"]}'))
        start_update=put(p['lastStart'],rx['p2r.production.startToken'])
        occurrences=[i for i,v in enumerate(pre) if v==start_update]
        pre[occurrences[-1]]=iff(STARTUP['ready'],start_update)
        arm=pre.index(iff(b['safe'],yes(b['armed'])))
        pre.insert(arm,iff(f'{b["safe"]} AND {m["native"]["home"]} AND (({p["state"]}=710) OR ({p["state"]}=10))',yes(b['startHomeMove'])))
        save_stage('CHECK',expand(prefix+'_CHECK',overrides={prefix+'_CHECK':pre+[yes(b['dispatchReady']),'LBL[999]']}))
        post=tick[end+1:-1]+[iff(b['needsRecovery'],yes(c['guardRequest'])),iff(b['needsRecovery'],put(p['state'],900))]
        save_stage('REPORT',expand(prefix+'_REPORT',overrides={prefix+'_REPORT':post}))

        home_template=prefix+'_STOP'
        stop=programs[home_template]
        first=stop.index('LBL[700]');last=stop.index('LBL[710]')
        home_state=stop[first+1:last]+['LBL[999]']
        stop=stop[:first]+stop[last:]
        stop=[stmt for stmt in stop if 'JMP LBL[700]' not in stmt]
        home_move='RM_HOME' if mode==2 else 'XM_HOME'
        path=[stmt.replace('PR[1]','P[1]') for stmt in programs[home_move]]

        lines += [no(b['dispatchReady']),call_stage('CHECK'),iff('!'+b['dispatchReady'],'JMP LBL[2]')]
        # P[1] is local to the main. The first Start at confirmed HOME explicitly
        # runs it; the end of the validated return path uses the same point.
        start_done=label();home_label=label();report_label=label();bad_home=label()
        lines += ['! Pierwszy ruch do HOME',iff(f'{p["dispatch"]}<>10',no(b['startHomeMove'])),
                  iff('!'+b['startHomeMove'],f'JMP LBL[{start_done}]'),
                  iff(f'{start_inhibited} OR !{c["allowCommands"]}','JMP LBL[2]'),no(b['startHomeMove']),
                  no(b['safe']),call_stage('GUARD'),iff('!'+b['safe'],f'JMP LBL[{report_label}]'),
                  iff('!'+m['taught']['1'],f'JMP LBL[{bad_home}]'),
                  f'UTOOL_NUM={m["active"]["tool"]}',f'UFRAME_NUM={m["active"]["frame"]}',
                  put(STARTUP['state'],40),f'J P[1] {m["active"]["speed"]}% FINE',f'LBL[{start_done}]',
                  iff(f'{p["dispatch"]}=700',f'JMP LBL[{home_label}]')]
        families={};selectors=[]
        for stmt in tick[begin:end]:
            match=re.fullmatch(r'(?:SELECT R\[\d+\])?=(\d+),CALL (\w+)',stmt);assert match,stmt
            family,group=match.groups()
            stage=PHASE_STAGE[group.split('_',1)[1]]
            families.setdefault(group,stage)
            selectors.append((family,stage))
        # Stage code may repurpose R[work]. Branch out before executing it.
        jump_labels={stage:label() for stage in families.values()}
        for family,stage in selectors:
            lines.append(iff(f'{p["work"]}={family}',f'JMP LBL[{jump_labels[stage]}]'))
        lines += [call_stage('BADSTATE'),f'JMP LBL[{report_label}]']
        for group,stage in families.items():
            save_stage(stage,expand(group,overrides={home_template:stop}))
            lines += [f'LBL[{jump_labels[stage]}]','! '+STAGES[stage][1],call_stage(stage),f'JMP LBL[{report_label}]']
            migration_targets[(folder,group)]=child_names[stage]
        lines += [f'LBL[{home_label}]','! Powrot do HOME po cyklu']
        lines += expand(prefix+'_HOME',exit_to=report_label,overrides={prefix+'_HOME':home_state,home_move:path})
        lines += [f'JMP LBL[{report_label}]',f'LBL[{bad_home}]',put(app['r2p.production.faultCode'],1101),
                  yes(b['needsRecovery']),f'LBL[{report_label}]',call_stage('REPORT')]
        lines += ['LBL[2]','WAIT   .02(sec)',iff(b['selected'],'JMP LBL[1]'),'LBL[999]']
        teaching_file=root/f'fanuc-robot/{folder}/home.pos'
        teaching=None
        if teaching_file.is_file():
            teaching=teaching_file.read_text(encoding='ascii').strip()
            if not re.fullmatch(r'P\[1\]\s*\{[^{}]+\};',teaching) or not all(re.search(rf'\bJ{n}\s*=',teaching) for n in range(1,7)):
                raise ValueError(f'{teaching_file}: expected the native joint P[1] record with J1–J6')
        output[root/f'fanuc-robot/{folder}/{main_name}.LS']=emit(main_name,names('\n'.join(simplify_jumps(lines))).splitlines(),motion=True,positions=teaching)
        m['entry_program']=main_name;m['operator_commands']={key:b[key] for key in ['loadRecipeRequest','applyRequest','newApproved','recoveryApproved','contextChecked','exitRequest']}
        m['subprograms']=list(child_names.values())
        point_status='TAUGHT_REQUIRES_APPROVAL' if teaching else 'UNTAUGHT'
        m['local_points']={'1':{'name':'HOME','approval':m['taught'].pop('1'),'status':point_status}}
        m['points'].pop('1')
        for allocation in m['allocations']:
            if allocation['name']=='taught.PR1':allocation['name']='taught.HOME'
        points_file=root/f'fanuc-robot/{folder}/points.csv'
        rows=list(csv.reader(io.StringIO(output[points_file])))
        if rows[0]==['PR','name','status']:
            output[points_file]=f'point,name,status\nP[1],HOME,{point_status}\n'+''.join(f'PR[{n}],{name},{status}\n' for n,name,status in rows[1:] if n!='1')
        output[root/f'fanuc-robot/{folder}/resources.json']=json.dumps(m,ensure_ascii=False,indent=2)+'\n'
    # BG keeps its single owner. Runtime mailbox references and allocations disappear.
    unused={shared['flags'][n] for n in ('apiBusy','apiValid')}
    unused.update(shared['api_flags'].values());unused.update(shared['api_registers'].values());unused.add('R[332]')
    for old,new in [('RB_STATUS','BG_PLC'),('RB_GUARD','BG_GUARD')]:
        seq=programs[old]
        seq=[v for v in seq if not any(v.startswith(ref+'=') for ref in unused)]
        seq=[v.replace(' AND !'+shared['flags']['apiBusy'],'') for v in seq]
        if new=='BG_PLC':
            templates={path.stem:body(code) for path,code in comm.items() if path.stem.startswith('RC_') and path.suffix=='.LS'}
            seq=plc_scan(templates,seq,com,shared,manifest)
        output[root/f'fanuc-robot/BG/{new}.LS']=emit(new,names('\n'.join(seq)).splitlines())
    shared['flags']={k:v for k,v in shared['flags'].items() if v not in unused}
    shared.pop('api_flags');shared.pop('api_registers')
    shared['allocations']=[v for v in shared['allocations'] if f'{v["bank"]}[{v["number"]}]' not in unused]
    for group, refs in [('monitorRegister',REGISTERS),('monitorFlag',SYSTEM_FLAGS),('startup',STARTUP)]:
        for key,ref in refs.items():
            shared['allocations'].append(dict(name=f'{group}.{key}',bank=ref[0],number=int(ref[2:-1])))
    shared['startup']=STARTUP
    shared['system_flags']=SYSTEM_FLAGS
    shared['program_names']={'tray':'MAIN_TRAY','box':'MAIN_BOX'}
    shared['required_flag_capacity']=max(a['number'] for m in (*manifest.values(),com) for a in m['allocations'] if a['bank']=='F')
    shared['required_position_capacity']=max(int(point) for m in manifest.values() for point in m.get('points',{}))
    output[root/'fanuc-robot/COMMON/resources.json']=json.dumps(shared,ensure_ascii=False,indent=2)+'\n'
    production=['MAIN_TRAY','MAIN_BOX']
    collections={
        'PRODUKCJA': production,
        'TACKI': ['MAIN_TRAY']+manifest['TRAY']['subprograms'],
        'POJEMNIKI': ['MAIN_BOX']+manifest['BOX']['subprograms'],
        'MAKRA': ['MC_HOME','MC_AXIS7','MC_VAC4'],
        'DIAGNOSTYKA': ['BG_PLC','BG_GUARD'],
    }
    output[root/'fanuc-robot/COMMON/collections.json']=json.dumps(dict(
        select='SELECT > TYPE > Collections', subtype='CO', collections=collections,
        operator_programs=production),ensure_ascii=False,indent=2)+'\n'
    migration=[]
    for old_path in art:
        if old_path.suffix!='.LS':continue
        old=old_path.stem
        if old in NAMES:
            target=NAMES[old];kind='RENAME';note='Ta sama rola techniczna, nowa czytelna nazwa'
        elif old in ('RF_READ','RF_WRITE'):
            target='';kind='REMOVE_MAILBOX';note='Brak runtime kopiowania miedzy bankami'
        else:
            folder=old_path.parent.name
            stage={f'{prefix}_{key}':key for prefix in ('RT','RX') for key in ('APPLY','EXIT','BADSTATE')}.get(old)
            target=migration_targets.get((folder,old))
            if not target and stage:target=STAGE_PREFIX[folder]+'_'+stage
            if old=='RB_STATUS':
                target='BG_PLC';kind='INLINE';note='Natywne statusy UOP'
            elif target:
                kind='STAGE';note=title(old)
            else:
                target='MAIN_'+folder if old.endswith(('_BOOT','_HOME','_MAIN')) or old.startswith(('RM_HOME','XM_HOME')) else 'Program etapu TRAY/BOX'
                if folder not in ('TRAY','BOX'):target='Program etapu TRAY/BOX'
                kind='INLINE';note='Wbudowana obsluga: '+title(old)
        migration.append([old_path.relative_to(root).as_posix(),target,kind,note])
    for retired in ('BG/BG_BIND','BG/KRSTAT_ON','BOX/BX_INIT','TRAY/TR_INIT','SETUP/KRIO_APL','SETUP/KRIO_CHK'):
        migration.append(['fanuc-robot/'+retired+'.LS','','REMOVE','Wycofany program uruchomieniowy'])
    for old,new in NAMES.items():
        if not old.startswith('RC_'):continue
        for folder in ['fanuc-robot/COMM','fanuc-robot/TEST/COMM']:
            if old=='RC_TEST' and folder=='fanuc-robot/COMM':continue
            if folder.endswith('TEST/COMM'):
                migration.append([folder+'/'+old+'.LS',new,'RENAME','Izolowana symulacja komunikacji'])
            else:
                migration.append([folder+'/'+old+'.LS','BG_PLC','INLINE','Komunikacja bez zmiany ramki v2'])
    stream=io.StringIO(newline='');writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['old_path','new_program','change','meaning']);writer.writerows(sorted(migration))
    output[root/'fanuc-robot/program-migration.csv']=stream.getvalue()
    return output
