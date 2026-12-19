"""Behavior tests executing emitted LIVE LS with explicit PLC and motion models.

The native status inputs and PR coordinates below are synthetic test fixtures,
not facts about the physical robot. No device connection or native compilation.
"""
from __future__ import annotations
from collections import Counter
import json
from pathlib import Path
import re
import unittest
import check_fanuc_comm as core
import build_fanuc_tray
from fanuc_bg import NATIVE_SOURCES, STARTUP, SYSTEM_FLAGS

ROOT=Path(__file__).resolve().parents[1]
RES=json.loads((ROOT/'fanuc-robot/TRAY/resources.json').read_text(encoding='utf-8'))
COM=json.loads((ROOT/'fanuc-robot/COMM/resources.json').read_text(encoding='utf-8'))
MAP=json.loads((ROOT/'fanuc-robot/COMM/mapping.json').read_text(encoding='utf-8'))
PROGRAMS=core.load_programs([ROOT/'fanuc-robot/COMM',ROOT/'fanuc-robot/TRAY',ROOT/'fanuc-robot/BG',ROOT/'fanuc-robot/COMMON',ROOT/'fanuc-robot/BOX'])
BOX=json.loads((ROOT/'fanuc-robot/BOX/resources.json').read_text(encoding='utf-8'))
COMMON=json.loads((ROOT/'fanuc-robot/COMMON/resources.json').read_text(encoding='utf-8'))
WIRE={s['id']:f"{s['io']}[{s['number']}]" for s in MAP['signals']}
bindings=NATIVE_SOURCES
TEST_ENTRY_DI=bindings['space_entry_di']
unbound_artifacts=build_fanuc_tray.build({**bindings, 'space_entry_di':None})
UNBOUND_PROGRAMS={**PROGRAMS, **core.load_programs([ROOT/'fanuc-robot/BG'], source_overrides=unbound_artifacts)}
NATIVE_INPUTS={**SYSTEM_FLAGS,'systemReady':'DO[102]','tpEnabled':'DO[108]','fault':'DO[106]',
               'estopActive':'$MOR.$SAFETY_STAT','immEntryPermit':f'DI[{TEST_ENTRY_DI}]'}


class Cell:
    def __init__(self,mode=2,settings=None):
        self.mode=mode;self.main='MAIN_TRAY' if mode==2 else 'MAIN_BOX'
        self.res=RES if mode==2 else json.loads((ROOT/"fanuc-robot/BOX/resources.json").read_text(encoding="utf-8"))
        self.v=core.VM(PROGRAMS);self.t=0;self.inputs={};self.events=[];self.blow_counts=Counter()
        self.task_status={name:{'running':False,'paused':False} for name in COMMON['tasks']}
        self.jobs=[];self.acked=set();self.active_events={};self.blow_active=set()
        self.area_block=set();self.vac_fail=set();self.suppress_events=set();self.pause_heartbeat=False
        self.fail_blow={};self.pending_blows=set();self.stack=10
        self.space_clear=True
        self.entry_enabled=True
        self.block_cylinder=set()
        self.motion_cylinders=[]
        self.p=self.res['runtime'];self.b=self.res['flags'];self.a=self.res['active'];self.s=self.res['staging']
        self.c=COM['controls'];self.app=COM['application'];self.native=self.res['native'];self.global_flags=COMMON['flags'];self.task=COMMON['tasks']['tray' if mode==2 else 'box']
        for name in ['profileApproved','motionApproved','alarmApproved']:
            self.set(self.b,name,True)
        for name in ['autoMode','systemReady','home']:self.set(self.native,name,True)
        for n in map(int,self.res['taught']):
            self.v.memory[f'PR[{n}]']=core.Pose([100+n,200+n,1000,0,0,0])
            self.set(self.res['taught'],str(n),True)
        self.v.local_points[(self.main,'P[1]')]=core.Pose([101,201,1000,0,0,0])
        self.v.memory[self.res['local_points']['1']['approval']]=True
        self.v.memory['PR[5]' if mode==2 else 'PR[44]']=core.Pose([104,204,500,0,0,0])
        def motion(ref,pose):
            self.set(self.native,'home',ref in ('PR[1]','P[1]'))
            if ref == ('PR[14]' if mode==2 else 'PR[53]'):
                self.space_clear=False
            if ref == ('PR[17]' if mode==2 else 'PR[56]'):
                self.space_clear=True
            positions=tuple(n for n in range(502,506) if self.inputs.get(f'p2r.cyl.V{n}.atWork'))
            self.motion_cylinders.append((ref,positions))
        self.v.motion_hook=motion
        defaults={f'mask{i}':0 for i in range(1,6)}
        defaults.update({f'qty{i}':0 for i in range(1,6)})
        defaults.update(trayHeight=40,traysPerStack=2,searchStep=1,searchLimit=20,maxAttempts=3,
                        speed=10,timeout=50,tool=1,frame=1,trayMask=16)
        if mode==1:
            defaults.update(mask1=1,mask2=2,qty1=5,qty2=2,gridX=2,gridY=1,
                            pitchX=100,pitchY=80,cylFold=96,cylStraight=3)
            defaults.update({f'p{j}{key}':value for j in (2,3) for key,value in [('X',2),('Y',1),('pitchX',100),('pitchY',80)]})
            defaults.update({f'cylGroup{i}':96 for i in range(1,6)})
            defaults.update(productClearance=50,spacerClearance=50)
        else:
            for i in range(1,5):
                defaults.update({f'mask{i}':1<<(i-1),f'qty{i}':2})
            defaults.update(pairCylinderMap=2345,productClearance=50,cylFold=62,cylStraight=31)
        self.quantity=8 if mode==2 else 7
        defaults.update(settings or {})
        for name,value in defaults.items():self.set(self.s,name,value)
        self.inputs.update({'p2r.link.version':2,'p2r.link.ready':True,'p2r.link.heartbeat':0,
             'p2r.production.expectedProgram':mode,'p2r.production.withRobot':True,
             'p2r.production.newOperationPermit':True,'p2r.production.finishPermit':True,
             'p2r.production.stackId':self.stack,'p2r.production.startToken':0,
             'p2r.imm.valid':True,'p2r.imm.withRobot':True,'p2r.imm.cycleKnown':True,'p2r.imm.newCyclePermit':True,
             'p2r.imm.settled':True,'p2r.imm.mouldClosed':True,'p2r.imm.mouldOpen':False,
             'p2r.imm.ejectorBack':True,'p2r.imm.ejectorForward':False})
        self.devices()
        self.inputs['p2r.link.syncRequest']=True
        self.scan(False);self.scan(False)
        self.inputs['p2r.link.syncAck']=True;self.scan(False)
        self.inputs['p2r.link.syncRequest']=False;self.inputs['p2r.link.syncAck']=False;self.scan(False)
        assert self.get(self.c,'session')
        # Start the actual annotated MAIN. Only native status is a synthetic fixture.
        self.set(self.task,'running',True)
        self.v.start_task(self.main);self.v.resume_task(self.main)
        self.scan(False)
        assert self.v.read(COMMON['owner'])==mode
        self.scan()
        self.set(self.b,'stationIdleConfirmed',True);self.control('APPLY')
        assert self.get(self.b,'cfgApplied')
        self.set(self.b,'selected',True);self.set(self.c,'productionRequired',True)
        self.inputs['p2r.production.orderActive']=True
        self.scan(False)

    def set(self,group,key,value):
        if group is self.native:
            if key=='home':
                self.v.memory['$REFPOS1[1].$ENABLED']=True
                self.v.memory['$REFPOS1[1].$ATPERCH']=value
            elif key in ('taskRunning','taskPaused'):
                self.set(self.task,'running' if key=='taskRunning' else 'paused',value)
            else:
                self.v.memory[NATIVE_INPUTS[key]]=value
        elif group in COMMON['tasks'].values():
            mode='box' if group == COMMON['tasks']['box'] else 'tray'
            self.task_status[mode][key]=bool(value)
            self.v.memory['DO[103]']=any(status['running'] for status in self.task_status.values())
            self.v.memory['DO[104]']=any(status['paused'] for status in self.task_status.values())
        else:
            self.v.memory[group[key]]=value
    def get(self,group,key):return self.v.read(group[key])
    def output(self,key):return self.v.read(WIRE[key])
    def snapshot(self):
        for key,ref in WIRE.items():
            if key.startswith('p2r.'):self.v.memory[ref]=self.inputs.get(key,0)
    def begin(self,id,count=None,reject=False):
        if count is None:count=self.quantity
        self.jobs.append(dict(id=id,count=count,reject=reject,picked=False,placed=0))
        self.update_jobs()
    def update_jobs(self):
        pending=next((j for j in self.jobs if not j['picked']),None)
        if pending:
            self.inputs.update({'p2r.imm.pickupPending':True,'p2r.imm.cycleId':pending['id'],
                                'p2r.imm.batchCount':pending['count'],'p2r.imm.reject':pending['reject']})
        else:self.inputs['p2r.imm.pickupPending']=False
        n=sum(j['placed']<j['count'] for j in self.jobs)
        self.inputs['p2r.imm.unsettledCount']=n;self.inputs['p2r.imm.settled']=n==0
    def devices(self):
        for area in ['source','elevator','storage']:
            self.inputs[f'p2r.area.{area}.valid']=True
            self.inputs[f'p2r.area.{area}.ready']=True
            self.inputs[f'p2r.area.{area}.granted']=area not in self.area_block
        for n in range(501,506):
            h=self.output(f'r2p.cyl.V{n}.home');w=self.output(f'r2p.cyl.V{n}.work')
            self.inputs[f'p2r.cyl.V{n}.valid']=True
            self.inputs[f'p2r.cyl.V{n}.acceptedHome']=h
            self.inputs[f'p2r.cyl.V{n}.acceptedWork']=w
            if (h or w) and n not in self.block_cylinder:
                self.inputs[f'p2r.cyl.V{n}.atHome']=h;self.inputs[f'p2r.cyl.V{n}.atWork']=w
        for n in range(1,6):
            valid=self.output(f'r2p.vac.{n}.cmdValid');hold=self.output(f'r2p.vac.{n}.hold')
            self.inputs[f'p2r.vac.{n}.valid']=True
            self.inputs[f'p2r.vac.{n}.accepted']=valid
            self.inputs[f'p2r.vac.{n}.holdApplied']=valid and hold
            if valid:self.inputs[f'p2r.vac.{n}.ok']=hold and n not in self.vac_fail
            req=self.output(f'r2p.vac.{n}.blowReq')
            if req and n not in self.blow_active:
                self.blow_active.add(n)
                if self.v.read(STARTUP['state'])!=10:self.blow_counts[n]+=1
            if not req:self.blow_active.discard(n)
            self.inputs[f'p2r.vac.{n}.blowAck']=req and n not in self.pending_blows
            self.inputs[f'p2r.vac.{n}.blowResult']=self.fail_blow.get(n,1) if req else 0
        if self.output('r2p.imm.req.mouldFullOpen'):
            self.inputs['p2r.imm.mouldOpen']=True;self.inputs['p2r.imm.mouldClosed']=False
        self.set(self.native,'immEntryPermit',self.entry_enabled and
                 self.output('r2p.imm.req.mouldFullOpen') and self.inputs['p2r.imm.mouldOpen'])
        if self.output('r2p.imm.req.ejectorForward'):
            self.inputs['p2r.imm.ejectorForward']=True;self.inputs['p2r.imm.ejectorBack']=False
        if self.output('r2p.imm.req.ejectorBack'):
            self.inputs['p2r.imm.ejectorBack']=True;self.inputs['p2r.imm.ejectorForward']=False
    def plc_events(self):
        for ch in COM['channels']:
            if ch['kind']!='event':continue
            name=ch['name'];req=self.output(ch['output'])
            ackkey=f'p2r.event.{name}.ack'
            if name in self.suppress_events:
                self.inputs[ackkey]=False;continue
            if req and name not in self.active_events:
                payload={key.rsplit('.',1)[1]:self.output(key) for key in ch['payload']}
                self.active_events[name]=payload;self.events.append((name,payload.copy()))
                if name=='immPickupCompleted':
                    job=next(j for j in self.jobs if j['id']==payload['cycleId'] and not j['picked'])
                    job['picked']=True
                if name in ['productsPlaced','samplesPlaced','rejectsPlaced']:
                    job=next(j for j in self.jobs if j['id']==payload['cycleId'])
                    job['placed']+=payload['count']
                    assert job['placed']<=job['count'],'PLC model rejects over-accounting'
                self.update_jobs()
            if not req and name in self.active_events:
                self.active_events.pop(name)
                if name=='stackFinished':
                    self.stack+=1;self.inputs['p2r.production.stackId']=self.stack
            self.inputs[ackkey]=req
        if self.output('r2p.samples.ack'):self.inputs['p2r.samples.req']=False
    def scan(self,production=True,advance=1,monitors=True,service=True):
        self.t+=advance;self.v.memory['$FAST_CLOCK']=self.t
        self.v.steps=0
        if not self.pause_heartbeat:self.inputs['p2r.link.heartbeat']=(self.inputs['p2r.link.heartbeat']+1)%65536
        self.snapshot()
        if service:self.v.run('BG_PLC')
        if monitors:self.v.run('BG_GUARD')
        if production:self.v.resume_task(self.main)
        self.devices();self.plc_events()
    def control(self,action):
        key={'APPLY':'applyRequest','NEW':'newApproved',
             'RECOV':'recoveryApproved','EXIT':'exitRequest'}[action]
        self.set(self.b,key,True);self.scan()
    def start_other(self,mode):
        name='MAIN_TRAY' if mode==2 else 'MAIN_BOX'
        self.set(COMMON['tasks']['tray' if mode==2 else 'box'],'running',True)
        self.v.start_task(name);self.v.resume_task(name)
    def start(self,*,wait_for_purge=True):
        self.inputs['p2r.production.startToken']=(self.inputs['p2r.production.startToken']+1)%65536
        self.scan()
        if wait_for_purge:
            for _ in range(5):
                if self.v.read(STARTUP['state'])!=10:break
                self.scan()
            if self.v.read(STARTUP['state'])==20:self.scan()
    def stop(self):
        self.inputs['p2r.production.stopRequest']=True;self.inputs['p2r.production.newOperationPermit']=False
    def until(self,predicate,limit=600):
        for _ in range(limit):
            if predicate():return
            self.scan()
            assert self.get(self.p,'state')!=900,('unexpected recovery',self.get(self.app,'r2p.production.faultCode'),self.get(self.p,'resumeState'))
        raise AssertionError(('did not reach condition',self.get(self.p,'state'),self.events[-4:]))
    def event_count(self,name):return sum(1 for n,_ in self.events if n==name)
    def total(self,name):return sum(v.get('count',0) for n,v in self.events if n==name)


class TrayChecks(unittest.TestCase):
    def test_cold_local_start_can_report_empty_for_plc_recovery_before_session(self):
        for mask in (0,3):
            with self.subTest(retained_mask=mask):
                cell=Cell()
                cell.v=core.VM(PROGRAMS)
                cell.t=0
                cell.inputs['p2r.production.orderActive']=False
                cell.inputs['p2r.link.ready']=False
                cell.inputs['p2r.production.recoveryRequired']=True
                cell.set(cell.native,'autoMode',False)
                cell.set(cell.native,'t1Mode',True)
                cell.set(cell.native,'home',True)
                cell.set(cell.app,'r2p.production.loadMask',mask)
                cell.scan(False)
                cell.scan(False)
                self.assertFalse(cell.output('r2p.production.loadKnown'))
                cell.set(cell.task,'running',True)
                cell.v.start_task(cell.main);cell.v.resume_task(cell.main)
                cell.scan()
                self.assertFalse(cell.get(cell.c,'session'))
                self.assertEqual(bool(cell.output('r2p.production.loadKnown')),mask==0)
                self.assertEqual(cell.output('r2p.production.loadMask'),mask)
                self.assertEqual(cell.v.read(COMMON['owner']),0)
                self.assertFalse(cell.v.motions)

    def test_startup_blow_requires_fresh_s5_and_five_neutral_successes(self):
        for mode in (1,2):
            with self.subTest(mode=mode):
                cell=Cell(mode)
                requests=[f'r2p.vac.{i}.blowReq' for i in range(1,6)]
                cell.scan()
                self.assertFalse(any(map(cell.output,requests)))
                cell.pending_blows.add(5)
                cell.start(wait_for_purge=False)
                self.assertTrue(all(map(cell.output,requests)))
                for _ in range(4):cell.scan()
                self.assertTrue(cell.output(requests[4]))
                self.assertFalse(cell.v.motions)
                self.assertFalse(cell.get(cell.c,'appArm'))
                self.assertFalse(any(cell.output(f'r2p.cyl.V{n}.{end}') for n in range(501,506) for end in ('home','work')))
                cell.pending_blows.clear()
                cell.scan()
                cell.scan()
                cell.scan()
                self.assertFalse(cell.v.motions)
                self.assertFalse(any(map(cell.output,requests)))
                self.assertTrue(cell.v.read(STARTUP['ready']))
                cell.scan()
                self.assertEqual(cell.v.motions[0][2],'P[1]')

    def test_startup_failures_clear_requests_without_retrying_old_s5(self):
        for failure,code in [('preexisting_ack',1813),('refused',1814),('vacuum',1815),('permit',1811)]:
            with self.subTest(failure=failure):
                cell=Cell()
                if failure=='preexisting_ack':cell.inputs['p2r.vac.5.blowAck']=True
                if failure=='refused':cell.fail_blow[5]=2
                if failure=='permit':cell.pending_blows.add(5)
                cell.start(wait_for_purge=False)
                if failure=='permit':cell.stop()
                cell.scan()
                if failure=='vacuum':cell.inputs['p2r.vac.5.ok']=True
                cell.scan()
                self.assertEqual(cell.v.read(STARTUP['error']),code)
                cell.inputs['p2r.production.stopRequest']=False
                cell.inputs['p2r.production.newOperationPermit']=True
                for _ in range(4):cell.scan()
                self.assertFalse(cell.v.motions)
                self.assertFalse(cell.v.read(STARTUP['ready']))
                self.assertFalse(any(cell.output(f'r2p.vac.{n}.blowReq') for n in range(1,6)))

    def test_stop_after_purge_acceptance_blocks_the_first_move_with_finish_permit(self):
        cell=Cell()
        cell.start(wait_for_purge=False)
        cell.scan()
        cell.scan()
        self.assertTrue(cell.v.read(STARTUP['ready']))
        self.assertFalse(cell.v.motions)
        cell.stop()
        self.assertTrue(cell.inputs['p2r.production.finishPermit'])
        for _ in range(3):cell.scan()
        self.assertFalse(cell.v.motions)
        self.assertFalse(cell.get(cell.c,'appArm'))
        self.assertFalse(cell.v.read(STARTUP['ready']))
        self.assertEqual(cell.v.read(STARTUP['error']),1811)

    def test_bg_guard_alarms_for_either_expired_plc_stamp(self):
        controls = COM['controls']
        for mode, recipe in ((1, BOX), (2, RES)):
            flags = recipe['flags']
            stamps = (recipe['bg']['statusAt'], controls['now'])
            for expired in stamps:
                with self.subTest(mode=mode, expired=expired):
                    vm = core.VM(PROGRAMS)
                    vm.memory.update({
                        COMMON['owner']: mode,
                        flags['armed']: True,
                        flags['alarmApproved']: True,
                        '$FAST_CLOCK': 100,
                        controls['serviceTimeout']: 10,
                        controls['session']: True,
                        COMMON['native']['autoMode']: True,
                        COMMON['flags']['statusValid']: True,
                        COM['rx']['p2r.production.withRobot']: True,
                        COM['rx']['p2r.production.orderActive']: True,
                        COM['rx']['p2r.production.expectedProgram']: mode,
                        **dict.fromkeys(stamps, 90),
                    })
                    vm.run('BG_GUARD')
                    self.assertEqual(vm.alarms, [])
                    vm.memory[expired] = 89
                    vm.run('BG_GUARD')
                    self.assertEqual(vm.alarms, [1])
                    vm.alarms.clear()
                    vm.memory[flags['recoveryApproved']] = True
                    vm.run('BG_GUARD')
                    self.assertEqual(vm.alarms, [])

    def test_bg_guard_retains_inhibit_when_user_alarm_is_suppressed(self):
        controls = COM['controls']
        for mode, recipe in ((1, BOX), (2, RES)):
            flags = recipe['flags']
            for alarm_already_active, recovery_approved in ((False, False), (True, False), (False, True)):
                with self.subTest(mode=mode, fault=alarm_already_active, recovery=recovery_approved):
                    vm = core.VM(PROGRAMS)
                    vm.memory.update({
                        COMMON['owner']: mode,
                        flags['armed']: True,
                        flags['alarmApproved']: True,
                        flags['recoveryApproved']: recovery_approved,
                        COMMON['native']['fault']: alarm_already_active,
                        controls['session']: False,
                        controls['appArm']: True,
                    })
                    vm.run('BG_GUARD')
                    self.assertTrue(vm.read(flags['needsRecovery']))
                    self.assertTrue(vm.read(controls['guardRequest']))
                    self.assertFalse(vm.read(controls['appArm']))
                    expected = [] if alarm_already_active or recovery_approved else [1]
                    self.assertEqual(vm.alarms, expected)

    def test_full_stack_twenty_pairs_per_tray(self):
        cell=Cell();cell.start()
        for i in range(10):
            cell.begin(100+i);cell.until(lambda:cell.jobs[-1]['placed']==8)
            cell.until(lambda:not cell.get(cell.b,'batchAssigned'))
        cell.until(lambda:cell.event_count('stackFinished')==1)
        cell.until(lambda:not cell.get(cell.b,'fullStackWait') and cell.get(cell.p,'stackId')==11)
        self.assertEqual(cell.total('productsPlaced'),80)
        self.assertEqual(cell.event_count('productsPlaced'),40)
        self.assertEqual(cell.event_count('blisterFinished'),2)
        self.assertEqual(cell.event_count('immPickupCompleted'),10)
        for i in range(1,5):self.assertEqual(cell.blow_counts[i],10)
        self.assertTrue(cell.v.motions)

    def test_samples_entire_next_batch_and_rejects_separate(self):
        cell=Cell();cell.inputs['p2r.samples.req']=True;cell.start();cell.begin(1)
        cell.until(lambda:cell.total('samplesPlaced')==8)
        cell.until(lambda:not cell.get(cell.b,'batchAssigned'))
        self.assertEqual(cell.get(cell.p,'slot'),0)
        cell.inputs['p2r.samples.req']=True;cell.begin(2,reject=True)
        cell.until(lambda:cell.total('rejectsPlaced')==8)
        cell.until(lambda:not cell.get(cell.b,'batchAssigned'))
        self.assertEqual(cell.get(cell.p,'slot'),0)
        self.assertEqual(cell.total('productsPlaced'),0)
        self.assertEqual(cell.event_count('samplesPlaced'),4)
        self.assertEqual(cell.event_count('rejectsPlaced'),4)

    def test_rejected_batch_completes_with_missing_suction(self):
        for mode,quantity in ((1,7),(2,8)):
            with self.subTest(mode=mode):
                c=Cell(mode=mode)
                c.start()
                c.vac_fail.add(1)
                c.begin(1,count=quantity,reject=True)
                c.until(lambda:c.get(c.p,'state')==350)
                self.assertEqual(c.output('r2p.production.loadMask') % 2,0)
                c.until(lambda:c.total('rejectsPlaced')==quantity)
                self.assertEqual(c.total('productsPlaced'),0)
                self.assertFalse(c.get(c.b,'needsRecovery'))

    def test_stop_or_order_end_while_waiting_outside_empty_source(self):
        for request in ('stopRequest', 'endOrderRequest'):
            with self.subTest(request=request):
                cell = Cell()
                cell.update_jobs()
                cell.area_block.add('source')
                cell.start()
                cell.until(lambda: cell.get(cell.p, 'state') == 205 and cell.output('r2p.area.source.accessReq'))
                motions = len(cell.v.motions)
                cell.inputs['p2r.production.' + request] = True
                cell.inputs['p2r.production.newOperationPermit'] = False
                cell.until(lambda: cell.output('r2p.production.operationsSettled') and cell.get(cell.p, 'state') == 710)
                self.assertFalse(cell.output('r2p.area.source.accessReq'))
                self.assertTrue(cell.output('r2p.area.source.clear'))
                self.assertEqual(len(cell.v.motions), motions)

    def test_pending_injection_needs_tray_after_stop_at_source(self):
        cell = Cell()
        cell.update_jobs()
        cell.area_block.add('source')
        cell.start()
        cell.until(lambda: cell.get(cell.p, 'state') == 205)
        cell.begin(17)
        cell.stop()
        for _ in range(8):
            cell.scan()
            self.assertEqual(cell.get(cell.p, 'state'), 205)
            self.assertTrue(cell.output('r2p.area.source.accessReq'))
        cell.area_block.remove('source')
        cell.until(lambda: cell.get(cell.p, 'state') == 710 and cell.output('r2p.production.operationsSettled'))
        self.assertEqual(cell.total('productsPlaced'), 8)
        self.assertEqual(cell.event_count('immPickupCompleted'), 1)

    def test_stop_finishes_n_and_already_begun_n_plus_one(self):
        cell=Cell();cell.start();cell.begin(1)
        cell.until(lambda:cell.event_count('immPickupCompleted')==1)
        cell.begin(2);cell.stop()
        cell.until(lambda:cell.get(cell.p,'state')==710 and cell.get(cell.app,'r2p.production.operationsSettled'))
        self.assertEqual(cell.total('productsPlaced'),16)
        self.assertEqual(cell.event_count('immPickupCompleted'),2)
        self.assertEqual(cell.event_count('blisterFinished'),0)
        self.assertFalse(cell.get(cell.b,'armed'))

    def test_stop_without_n_plus_one_keeps_partial_tray(self):
        cell=Cell();cell.start();cell.begin(1)
        cell.until(lambda:cell.event_count('immPickupCompleted')==1);cell.stop()
        cell.until(lambda:cell.get(cell.p,'state')==710)
        self.assertEqual(cell.total('productsPlaced'),8)
        self.assertEqual(cell.event_count('blisterFinished'),0)
        self.assertEqual(cell.get(cell.p,'slot'),4)
        cell.set(cell.b,'newApproved',True);cell.control('NEW')
        self.assertEqual(cell.get(cell.p,'slot'),4)
        cell.set(cell.b,'newApproved',False)
        before=len(cell.v.motions)
        cell.inputs['p2r.production.stopRequest']=False
        cell.inputs['p2r.production.newOperationPermit']=True
        for _ in range(5):cell.scan()
        self.assertEqual(len(cell.v.motions),before)
        cell.start();self.assertTrue(cell.get(cell.b,'armed'))

    def test_config_apply_and_active_snapshot(self):
        cell=Cell();cell.start();cell.begin(1)
        cell.until(lambda:cell.get(cell.b,'pickupConfirmed'))
        cell.set(cell.s,'qty1',99);cell.set(cell.b,'stationIdleConfirmed',True);cell.control('APPLY')
        self.assertTrue(cell.get(cell.b,'applyDenied'))
        self.assertEqual(cell.get(cell.a,'qty1'),2)
        cell.until(lambda:cell.jobs[0]['placed']==8)
        self.assertEqual(cell.total('productsPlaced'),8)

    def test_bad_masks_quantities_capacity_and_cycle_quantity(self):
        for changes in [dict(mask2=1),dict(qty1=0),dict(qty5=1),dict(pairCylinderMap=2245),
                        dict(productClearance=0),dict(trayMask=2),dict(cylFold=33)]:
            cell=Cell();cell.inputs['p2r.production.orderActive']=False
            cell.set(cell.b,'stationIdleConfirmed',True)
            for k,v in changes.items():cell.set(cell.s,k,v)
            cell.scan(False);cell.control('APPLY')
            self.assertFalse(cell.get(cell.b,'cfgApplied'),changes)
        cell=Cell();cell.start();cell.begin(8,count=7)
        for _ in range(100):
            cell.scan()
            if cell.get(cell.p,'state')==900:break
        self.assertEqual(cell.get(cell.p,'state'),900)
        self.assertEqual(cell.get(cell.app,'r2p.production.faultCode'),1302)

    def test_ack_loss_no_replay_or_early_counter(self):
        cell=Cell();cell.suppress_events.add('productsPlaced');cell.start();cell.begin(1)
        cell.until(lambda:cell.get(cell.p,'state')==460)
        self.assertEqual(cell.get(cell.p,'slot'),0)
        self.assertEqual(cell.get(cell.p,'remaining'),8)
        cell.pause_heartbeat=True
        # Tylko PLC przestaje odpowiadac. Robot i monitor nadal skanuja.
        cell.set(cell.c,'heartbeatPeriod',4)
        cell.set(cell.c,'peerTimeout',12)
        for _ in range(cell.get(cell.c,'peerTimeout')+1):
            cell.scan()
        self.assertEqual(cell.get(cell.p,'state'),900)
        self.assertEqual(cell.get(cell.p,'remaining'),8)
        self.assertTrue(cell.get(cell.b,'needsRecovery'))
        before=len(cell.v.motions)
        for _ in range(3):cell.scan()
        self.assertEqual(len(cell.v.motions),before)

    def test_bound_search_attempts_and_release_failure(self):
        cell=Cell();cell.vac_fail.add(5);cell.start()
        for _ in range(400):
            cell.scan()
            if cell.get(cell.p,'state')==900:break
        self.assertEqual(cell.get(cell.p,'state'),900)
        self.assertLessEqual(cell.get(cell.p,'searchDepth'),4)
        cell=Cell();cell.start();cell.fail_blow[5]=2
        for _ in range(100):
            cell.scan()
            if cell.get(cell.p,'state')==900:break
        self.assertEqual(cell.get(cell.p,'state'),900)
        self.assertEqual(cell.event_count('blisterPlaced'),0)

    def test_waiting_area_warning_does_not_become_global_fault(self):
        cell=Cell();cell.area_block.add('source');cell.start()
        for _ in range(100):cell.scan()
        self.assertEqual(cell.get(cell.p,'state'),205)
        self.assertFalse(cell.get(cell.b,'needsRecovery'))
        self.assertEqual([ref for _,_,ref,_ in cell.v.motions],['P[1]'])
        cell.area_block.clear();cell.until(lambda:cell.get(cell.b,'trayReady'))

    def test_home_tracks_enabled_reference_position_with_unbound_status(self):
        vm=core.VM(UNBOUND_PROGRAMS)
        for enabled,at_perch,expected in [(True,False,False),(True,True,True),
                                           (False,True,False),(True,False,False)]:
            with self.subTest(enabled=enabled,at_perch=at_perch):
                vm.memory['$REFPOS1[1].$ENABLED']=enabled
                vm.memory['$REFPOS1[1].$ATPERCH']=at_perch
                vm.run('BG_PLC')
                self.assertEqual(vm.read(RES['native']['home']),expected)
                self.assertFalse(vm.read(COM['application']['r2p.production.home']))
        self.assertFalse(vm.read(COMMON['flags']['statusValid']))

    def test_unbound_untaught_and_native_abort_block_motion(self):
        cell=Cell();cell.v.programs=UNBOUND_PROGRAMS;cell.scan()
        cell.start();self.assertFalse(cell.v.motions)
        self.assertFalse(cell.get(cell.b,'statusValid'))
        cell=Cell();cell.set(RES['taught'],'2',False);cell.start()
        for _ in range(10):cell.scan()
        self.assertEqual(cell.get(cell.p,'state'),900)
        self.assertEqual([ref for _,_,ref,_ in cell.v.motions],['P[1]'])
        cell=Cell();cell.start();cell.set(cell.native,'taskRunning',False);cell.scan()
        self.assertTrue(cell.get(cell.b,'needsRecovery'))
        self.assertFalse(cell.get(cell.c,'appArm'))
        self.assertEqual(cell.get(cell.app,'r2p.production.program'),0)
        cell.set(cell.native,'taskRunning',True)
        cell.v.start_task(cell.main);cell.v.resume_task(cell.main);cell.scan()
        self.assertEqual(cell.get(cell.p,'state'),900)

    def test_status_not_service_running_and_monitor_failure(self):
        cell=Cell();cell.set(cell.native,'taskPaused',True);cell.scan(False)
        self.assertFalse(cell.get(cell.app,'r2p.production.running'))
        cell.set(cell.native,'taskPaused',False);cell.scan(False)
        self.assertTrue(cell.get(cell.app,'r2p.production.running'))
        cell.start();cell.scan(advance=cell.get(cell.c,'serviceTimeout')+1,monitors=False)
        self.assertFalse(cell.get(cell.c,'session'))
        self.assertEqual(cell.get(cell.p,'state'),900)

    def test_native_uop_status_reads_digital_outputs(self):
        vm = core.VM(PROGRAMS)
        mirrors = {'systemReady': (102, 2), 'fault': (106, 6), 'tpEnabled': (108, 8)}
        for state in (True, False):
            for output, uop in mirrors.values():
                vm.memory[f'DO[{output}]'] = state
                vm.memory[f'UO[{uop}]'] = not state
            vm.run('BG_PLC')
            for name in mirrors:
                self.assertEqual(vm.read(COMMON['native'][name]), state, name)

    def test_native_abort_cannot_be_replaced_by_an_unrelated_uop_running_task(self):
        cell=Cell()
        cell.start()
        cell.set(cell.native,'taskRunning',False)
        cell.scan(False)
        self.assertFalse(cell.get(cell.c,'appArm'))
        self.assertTrue(cell.get(cell.b,'needsRecovery'))
        self.assertEqual(cell.output('r2p.production.program'),0)
        retained_state=cell.get(cell.p,'state')
        cell.v.memory['DO[103]']=True
        cell.scan()
        self.assertFalse(cell.get(cell.task,'running'))
        self.assertEqual(cell.output('r2p.production.program'),0)
        self.assertFalse(cell.get(cell.c,'appArm'))
        self.assertEqual(cell.get(cell.p,'state'),retained_state)

    def test_bg_reads_selector_and_diagnostic_mask(self):
        cell=Cell()
        cell.v.memory[SYSTEM_FLAGS['t1Mode']]=True  # AUTO i T1 jednoczesnie
        cell.scan(False)
        self.assertFalse(cell.get(cell.native,'autoMode'))
        self.assertFalse(cell.get(cell.native,'t1Mode'))
        cell.v.memory[SYSTEM_FLAGS['autoMode']]=False
        cell.scan(False)
        self.assertTrue(cell.get(cell.native,'t1Mode'))
        for mask, expected in [(0,False),(1,True),(2,True),(4,False),(8,False),(64,True),(72,True)]:
            with self.subTest(mask=mask):
                cell.v.memory['$MOR.$SAFETY_STAT']=mask
                cell.scan(False)
                self.assertEqual(cell.get(cell.native,'estopActive'),expected)

    def test_area_clear_survives_normal_stop_without_execution_permit(self):
        cell=Cell();cell.inputs['p2r.production.newOperationPermit']=False
        cell.inputs['p2r.production.finishPermit']=False
        cell.set(cell.b,'elevatorExited',True);cell.scan(False)
        self.assertTrue(cell.output('r2p.area.elevator.clear'))
        self.assertFalse(cell.get(cell.c,'allowCommands'))

    def test_recovery_needs_home_consistent_load_and_new_start(self):
        cell=Cell();cell.start();cell.begin(1)
        cell.until(lambda:cell.get(cell.b,'pickupConfirmed') and cell.get(cell.p,'state')==400)
        cell.set(cell.b,'needsRecovery',True);cell.scan()
        self.assertEqual(cell.get(cell.p,'state'),900)
        cell.set(cell.b,'recoveryApproved',True);cell.set(cell.b,'contextChecked',True)
        cell.control('RECOV');self.assertEqual(cell.get(cell.p,'state'),900)
        cell.set(cell.native,'home',True)
        cell.inputs['p2r.link.syncRequest']=True;cell.scan()
        cell.inputs['p2r.link.syncAck']=True;cell.scan()
        cell.inputs['p2r.link.syncRequest']=False;cell.inputs['p2r.link.syncAck']=False;cell.scan()
        cell.set(cell.app,'r2p.production.loadKnown',True)
        cell.control('RECOV')
        self.assertFalse(cell.get(cell.b,'armed'))
        self.assertNotEqual(cell.get(cell.p,'state'),900)
        self.assertEqual(cell.get(cell.p,'remaining'),8)
        before=len(cell.v.motions)
        for _ in range(3):cell.scan()
        self.assertEqual(len(cell.v.motions),before)
        self.assertFalse(cell.get(cell.b,'needsRecovery'))
        cell.start();cell.until(lambda:cell.jobs[0]['placed']==8)

    def test_closed_order_requires_new_context_and_fresh_start(self):
        cell=Cell();cell.start();cell.begin(1)
        cell.until(lambda:cell.event_count('immPickupCompleted')==1);cell.stop()
        cell.until(lambda:cell.get(cell.p,'state')==710)
        cell.inputs['p2r.production.orderActive']=False;cell.scan()
        self.assertEqual(cell.get(cell.p,'state'),900)
        self.assertTrue(cell.get(cell.b,'needsRecovery'))
        before=len(cell.v.motions)
        cell.inputs['p2r.production.orderActive']=True
        cell.inputs['p2r.production.stopRequest']=False
        cell.inputs['p2r.production.newOperationPermit']=True
        cell.start()
        self.assertEqual(len(cell.v.motions),before)

    def test_closed_settled_order_requires_new_and_allows_exit(self):
        for mode in (1, 2):
            with self.subTest(mode=mode):
                cell = Cell(mode=mode)
                cell.update_jobs()
                cell.start()
                cell.stop()
                cell.until(lambda: cell.get(cell.p, 'state') == 710 and cell.output('r2p.production.operationsSettled'))
                cell.inputs['p2r.production.orderActive'] = False
                cell.until(lambda: cell.get(cell.p, 'state') == 720)
                self.assertTrue(cell.get(cell.c, 'session'))
                self.assertFalse(cell.get(cell.b, 'armed'))
                cell.set(cell.b, 'stationIdleConfirmed', True)
                cell.control('EXIT')
                cell.until(lambda: cell.v.read(COMMON['owner']) == 0)

    def test_manual_jog_invalidates_area_release_after_stopping(self):
        cell=Cell();cell.set(cell.b,'sourceExited',True)
        cell.set(cell.native,'home',False);cell.set(cell.native,'autoMode',False)
        cell.set(cell.native,'tpEnabled',True);cell.scan(False)
        self.assertFalse(cell.output('r2p.area.source.clear'))
        self.assertTrue(cell.get(cell.b,'needsRecovery'))
        cell.set(cell.native,'autoMode',True);cell.set(cell.native,'tpEnabled',False)
        cell.scan(False)
        self.assertFalse(cell.output('r2p.area.source.clear'))

    def test_load_loss_preserves_mask_but_invalidates_knowledge(self):
        cell=Cell();cell.start();cell.begin(1)
        cell.until(lambda:cell.get(cell.b,'pickupConfirmed'))
        before=cell.get(cell.app,'r2p.production.loadMask')
        cell.vac_fail.add(1)
        cell.scan();cell.scan()
        self.assertEqual(cell.get(cell.p,'state'),900)
        self.assertEqual(cell.get(cell.app,'r2p.production.loadMask'),before)
        self.assertFalse(cell.get(cell.app,'r2p.production.loadKnown'))

    def test_sample_request_after_stop_is_rejected_without_new_cycle(self):
        cell=Cell();cell.start();cell.stop()
        cell.until(lambda:cell.get(cell.p,'state')==710)
        cell.inputs['p2r.samples.req']=True
        for _ in range(5):cell.scan()
        self.assertEqual(cell.get(cell.c,'sampleResult'),2)
        self.assertEqual(cell.event_count('immPickupCompleted'),0)

    def test_unknown_sequence_state_fails_closed(self):
        cell=Cell();cell.start();cell.set(cell.p,'state',444)
        before=len(cell.v.motions);cell.scan()
        self.assertEqual(cell.get(cell.p,'state'),900)
        self.assertEqual(len(cell.v.motions),before)
        self.assertEqual(cell.get(cell.app,'r2p.production.faultCode'),1102)

    def test_recovery_after_last_group_does_not_pick_same_batch_again(self):
        cell=Cell();cell.start();cell.begin(1)
        cell.until(lambda:cell.get(cell.p,'remaining')==0 and cell.get(cell.b,'pickupConfirmed'))
        cell.set(cell.b,'needsRecovery',True);cell.scan()
        cell.inputs['p2r.link.syncRequest']=True;cell.scan()
        cell.inputs['p2r.link.syncAck']=True;cell.scan()
        cell.inputs['p2r.link.syncRequest']=False;cell.inputs['p2r.link.syncAck']=False;cell.scan()
        cell.set(cell.native,'home',True);cell.set(cell.app,'r2p.production.loadKnown',True)
        cell.set(cell.b,'recoveryApproved',True);cell.set(cell.b,'contextChecked',True)
        cell.control('RECOV')
        self.assertEqual(cell.get(cell.p,'state'),10)
        self.assertFalse(cell.get(cell.b,'batchAssigned'))
        self.assertFalse(cell.get(cell.b,'pickupConfirmed'))
        cell.scan();cell.begin(2);cell.start()
        cell.until(lambda:cell.jobs[-1]['placed']==8)
        self.assertEqual(cell.total('productsPlaced'),16)
        self.assertEqual(cell.event_count('immPickupCompleted'),2)

    def test_full_tray_recovery_requires_terminal_reconciliation(self):
        cell=Cell();cell.start()
        for i in range(4):
            cell.begin(i+1)
            cell.until(lambda:not cell.get(cell.b,'batchAssigned') and cell.jobs[-1]['placed']==8)
        cell.begin(5)
        cell.until(lambda:cell.get(cell.p,'remaining')==0 and cell.get(cell.b,'pickupConfirmed'))
        cell.set(cell.b,'needsRecovery',True);cell.scan()
        cell.inputs['p2r.link.syncRequest']=True;cell.scan()
        cell.inputs['p2r.link.syncAck']=True;cell.scan()
        cell.inputs['p2r.link.syncRequest']=False;cell.inputs['p2r.link.syncAck']=False;cell.scan()
        cell.set(cell.native,'home',True);cell.set(cell.app,'r2p.production.loadKnown',True)
        cell.set(cell.b,'recoveryApproved',True);cell.set(cell.b,'contextChecked',True)
        cell.control('RECOV')
        self.assertEqual(cell.get(cell.p,'state'),900)
        self.assertEqual(cell.get(cell.app,'r2p.production.faultCode'),1408)
        self.assertEqual(cell.event_count('blisterFinished'),0)

    def test_static_resources_calls_and_real_motion_guard(self):
        declarations={(a['bank'],a['number']) for a in COM['allocations']+RES['allocations']+BOX['allocations']+COMMON['allocations']}
        self.assertEqual(len(declarations),len(COM['allocations'])+len(RES['allocations'])+len(BOX['allocations'])+len(COMMON['allocations']))
        self.assertLessEqual(max(n for b,n in declarations if b=='R'),400)
        self.assertLessEqual(max(n for b,n in declarations if b=='F'),1024)
        for path in [p for d in ['COMM','TRAY','BOX','BG','COMMON'] for p in (ROOT/'fanuc-robot'/d).glob('*.LS')]:
            text=path.read_text(encoding='ascii')
            text=re.sub(r'((?:PR|R|F|DI|DO|GI|GO|UO|SI|SO)\[\d+(?:,\d+)?):[^\]]+\]',r'\1]',text)
            item_pattern=r'(?:PR\[\d+(?:,\d+)?\]|(?:R|F|DI|DO|GI|GO)\[\d+\]|\$[A-Z0-9_.$\[\]]+)|\d+(?:\.\d+)?|AND|OR|MOD|DIV|<>|>=|<=|[=+*/!<>-]'
            for line in text.splitlines():
                m=re.match(r'\s*\d+:\s*(.*?)\s*;',line)
                if not m or m[1].startswith('!'):continue
                expression=m[1][4:].split('),',1)[0] if m[1].startswith('IF ') else m[1]
                if any(x in expression for x in ['=(','IF ',' AND ',' OR ']):
                    self.assertLessEqual(len(re.findall(item_pattern,expression)),20,(path.name,line))
            for bank,num in re.findall(r'\b(R|F)\[(\d+)\]',text):self.assertIn((bank,int(num)),declarations)
            code='\n'.join(m[1] for row in text.splitlines() if (m:=re.match(r'\s*\d+:\s*(.*?)\s*;',row)) and not m[1].startswith('!'))
            for callee in re.findall(r'\b(?:CALL|RUN) (\w+)',code):
                self.assertTrue(callee in PROGRAMS or (ROOT/'fanuc-robot/BG'/f'{callee}.KL').is_file(),callee)
            if path.stem!='BG_PLC':
                self.assertNotRegex(text,r'(?:DO|GO)\[\d+\]=')
            if path.stem.startswith('MAIN_'):
                self.assertIn('DEFAULT_GROUP = 1,*,*,*,*;',text)
            if path.stem in ['BG_GUARD','BG_PLC']:
                self.assertNotRegex(code,r'\b(CALL|RUN|WAIT)\b')
                self.assertNotRegex(code,r'\b[JL] PR\[')
                self.assertIn('DEFAULT_GROUP = *,*,*,*,*;',text)

    def test_taught_targets_follow_photo_and_only_selected_cylinder_extends(self):
        cell=Cell(settings={'pairCylinderMap':4523});cell.start()
        expected=[]
        for column in range(1,5):
            expected.extend((column,row) for row in range(5,1,-1))
        expected.extend((column,1) for column in range(4,0,-1))
        targets=RES['tray_pair_targets']
        self.assertEqual([(p['column'],p['row']) for p in targets],expected)
        for target in targets:
            x,y=target['column'],target['row']
            cell.v.memory[f"PR[{target['pr']}]"]=core.Pose([100*x,100*y,1000,0,0,90 if y==1 else 0])
        for n in range(5):
            cell.begin(n+1)
            cell.until(lambda:cell.jobs[-1]['placed']==8 and not cell.get(cell.b,'batchAssigned'))
        cell.until(lambda:cell.event_count('blisterFinished')==1)
        moves=[(ref,tuple(pose),cylinders) for (_,_,ref,pose),(_,cylinders) in
               zip(cell.v.motions,cell.motion_cylinders) if ref in ('PR[29]','PR[31]')]
        self.assertEqual(len(moves),60)
        for i,(x,y) in enumerate(expected):
            approach,drop,lift=moves[3*i:3*i+3]
            self.assertEqual(approach,('PR[29]',(100*x,100*y,1050,0,0,90 if y==1 else 0),()))
            cylinder=(504,505,502,503)[i%4]
            self.assertEqual(drop,('PR[31]',(100*x,100*y,1000,0,0,90 if y==1 else 0),(cylinder,)))
            self.assertEqual(lift,('PR[29]',approach[1],(cylinder,)))
        self.assertTrue(all(not cylinders for ref,cylinders in cell.motion_cylinders if ref in ('PR[8]','PR[11]','PR[23]')))
        payloads=[e for name,e in cell.events if name=='productsPlaced']
        self.assertEqual([(p['cycleId'],p['stackId'],p['count']) for p in payloads],
                         [(n,10,2) for n in range(1,6) for _ in range(4)])

    def test_entry_requires_permit_and_released_close_in_both_modes(self):
        for mode in (1,2):
            cell=Cell(mode=mode);cell.entry_enabled=False;cell.start();cell.begin(1)
            cell.until(lambda:cell.get(cell.p,'state')==310 and cell.inputs['p2r.imm.mouldOpen'])
            for _ in range(4):cell.scan()
            self.assertTrue(cell.space_clear)
            cell.entry_enabled=True
            cell.inputs['p2r.imm.applied.mouldClose']=True
            for _ in range(4):cell.scan()
            self.assertTrue(cell.space_clear)
            self.assertEqual(cell.get(cell.p,'state'),310)
            cell.inputs['p2r.imm.applied.mouldClose']=False
            cell.until(lambda:not cell.space_clear)
            cell.entry_enabled=False
            cell.scan();cell.scan()
            self.assertEqual(cell.get(cell.p,'state'),900)

    def test_cylinder_confirmation_precedes_release(self):
        cell=Cell();cell.start();cell.begin(1)
        cell.until(lambda:cell.get(cell.p,'state')==428)
        cell.block_cylinder.add(502)
        for _ in range(10):cell.scan()
        self.assertEqual(cell.get(cell.p,'state'),428)
        self.assertEqual(cell.event_count('productsPlaced'),0)
        self.assertFalse(any(ref=='PR[31]' for _,_,ref,_ in cell.v.motions))
        self.assertEqual(cell.blow_counts[1],0)
        cell.block_cylinder.clear()
        cell.until(lambda:cell.event_count('productsPlaced')==1)


if __name__=='__main__':unittest.main(verbosity=2)
