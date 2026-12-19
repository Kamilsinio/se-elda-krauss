"""Integration regressions for audited failures. Runs real ST, hardware is synthetic."""
import copy
import unittest
import check_station
from check_station import station_runtime
from check_plc_robot import coil_reactions, context,plant

class AuditedFailures(unittest.TestCase):
    def setUp(self):self.r=station_runtime()
    def test_transport_reconcile_requires_request_validity_and_standstill(self):
        blocks = [
            ('FB_TopFlowManager', 'ST_TopFlowCfg', 'ST_TopFlowCmd', 'ST_TopFlowIn', ('OccP1','OccP2','OccP3'), ('TopConveyor_Run','ElevConv_RunFwd')),
            ('FB_BottomAccumulator_567', 'ST_Bottom567Cfg', 'ST_Bottom567Cmd', 'ST_Bottom567In', ('Occ5','Occ6','Occ7'), ('ConvRun','ElevConv_RunBwd')),
        ]
        for block,cfg_type,cmd_type,input_type,occupied,motion in blocks:
            for mask in range(8):
                for request,valid,stopped in [(False,True,True),(True,False,True),(True,True,False),(True,True,True)]:
                    with self.subTest(block=block,mask=mask,request=request,valid=valid,stopped=stopped):
                        f=self.r.instance(block)
                        initial=[True,False,True]
                        for key,value in zip(occupied,initial):f.v['Sts'][key]=value
                        f.v['Sts']['State']=40
                        inp=self.r.value(input_type)
                        inp.update(Reconcile=request,Valid=valid,BeltsStopped=stopped)
                        restored=[bool(mask & (1 << bit)) for bit in range(3)]
                        inp['Restored'].update({index+1:value for index,value in enumerate(restored)})
                        f.run(Cfg=self.r.value(cfg_type),Cmd=self.r.value(cmd_type),Inp=inp)
                        accepted=request and valid and stopped
                        self.assertEqual([f.v['Sts'][key] for key in occupied],restored if accepted else initial)
                        self.assertEqual(f.v['Sts']['State'],10 if accepted else 40)
                        self.assertFalse(any(f.v['Outp'][key] for key in motion))

    def test_stopper_timeout_does_not_publish_new_movement(self):
        f=self.r.instance('FB_StopperPair');cfg=self.r.value('ST_StopperPairCfg')
        cfg.update(tStable=10,tTimeout=20,HoldCoilInEndPos=True)
        for _ in range(2):f.run(Cfg=cfg,Enable=True,HoldUp=True,Inp=self.r.value('ST_StopperPairIn'))
        self.assertTrue(f.v['Diag']['Fault']);self.assertFalse(f.v['Outp']['Q_Fwd'])
    def test_disabled_cylinder_still_reports_observed_home(self):
        f=self.r.instance('FB_Cyl2Pos');cfg=self.r.value('ST_Cyl2PosCfg');cfg.update(tStable=10,tTimeout=100)
        a=self.r.value('ST_Cyl2PosIn');a['IsRet']=True;f.run(Cfg=cfg,Enable=False,Inp=a)
        self.assertTrue(f.v['Sts']['AtRet'])
    def test_release_does_not_resume_a_coil_after_losing_local_gate(self):
        f=self.r.instance('FB_StationCoils');cmd={i:self.r.value('ST_StationCoil') for i in range(1,11)}
        loss=copy.deepcopy(cmd);release=copy.deepcopy(cmd);cmd[1]['work']=True;release[1]['home']=True
        allow={i:True for i in range(1,11)};active={i:False for i in range(1,11)};active[1]=True
        a=coil_reactions(self.r, Cmd=cmd, loss=loss, release=release, NewPermit=True,
                         Manual=True, ChangeAllowed=allow, ManualActive=active)
        f.run(**a);active[1]=False;allow[1]=False;f.run(**a);allow[1]=True;f.run(**a)
        self.assertFalse(f.v['Applied'][1]['work']);self.assertFalse(f.v['Applied'][1]['home'])
    def test_device_request_is_held_until_accepted(self):
        t=check_station.StationTests();t.r=self.r;f,cfg,c,a=t.bottom_fixture({6})
        a['BeltsStopped']=False;c['SingleUnloadReq']=True;f.run(Cfg=cfg,Cmd=c,Inp=a)
        self.assertFalse(f.v['Outp']['AcceptedPulse'])
        a['BeltsStopped']=True;f.run(Cfg=cfg,Cmd=c,Inp=a)
        self.assertTrue(f.v['Outp']['AcceptedPulse'])
    def test_loaded_elevator_cannot_return_top_when_lower_is_blocked(self):
        f=self.r.instance('FB_StationDrain');a=self.r.value('ST_StationDrainIn')
        a.update(enable=True,known=True,atBottom=True,lowerCanAccept=False);a['occupied'][4]=True;a['occupied'][3]=True
        d=self.r.value('ST_RobotDrain');d.update(request=True,runPermit=True)
        f.run(Inp=a,Drain=d);f.run(Inp=a,Drain=d);self.assertEqual(f.v['Sts']['action_'],0)
    def test_stopping_timeout_never_certifies_standstill(self):
        from plc_station_main import MainCell
        cell=MainCell();r=cell.r;f=r.instance('FB_Elevator');a=r.value('ST_ElevatorIn')
        a.update(xSafetyOk=True,xDoorClosed=True,xCommOk=True,xInPos1=True)
        a['stVfdRx']['uiOutFreq_0p1Hz_3202']=200
        cfg=r.value('ST_ElevatorPar');cfg.update(tStopTimeout=20,rStopSpeedThreshold_Hz=1.0,rMaxSpeed_Hz=50,tMoveTimeout=1000)
        f.v['stStat']['eState']=40;f.v['Altivar_320']=False
        for _ in range(3):f.run(xEnable=True,stIn=a,stPar=cfg,stCmd=r.value('ST_ElevatorCmd'))
        self.assertNotEqual(f.v['stStat']['eState'],10);self.assertTrue(f.v['stStat']['xFault'])
    def test_recovery_can_resolve_idle_mechanics_with_retained_owner(self):
        r=self.r;f=r.instance('FB_RobotRecovery');p=plant(r);p.update(transferBusy=True,physicalIdle=True)
        c=context(r);c['station']['nextOperationId']=400;c['station']['nextMaterialEventId']=90
        proposal=copy.deepcopy(c);proposal['station']['nextOperationId']=1;proposal['station']['nextMaterialEventId']=2
        cmd=r.value('ST_RobotCommands');cmd['recover']=True
        rx=r.value('ST_RobotRxV2');rx.update(production_home=True,production_loadKnown=True)
        f.run(AtRecovery=True,Neutral=True,Cmd=cmd,Plant=p,Rx=rx,Proposal=proposal,Context=c)
        self.assertTrue(f.v['Approved']);self.assertEqual(c['station']['nextOperationId'],400)
        self.assertEqual(c['station']['nextMaterialEventId'],90)

class ResourceAndLedgerTests(unittest.TestCase):
    def setUp(self):self.r=station_runtime()
    def test_receipt_releases_belt_but_keeps_output_reserved(self):
        r=self.r;f=r.instance('FB_StationTransport');a=r.value('ST_StationTransportIn')
        a.update(permit=True,resourcesUsed=True,localRequest=True,localReady=True,localAllowed=True)
        f.run(Inp=a);localId=f.v['Sts']['operationId']
        a.update(localRequest=False,unloadIssued=True,outputPending=True,productionPermit=True)
        f.run(Inp=a)
        self.assertTrue(f.v['Sts']['productionTopAllowed']);self.assertTrue(f.v['Sts']['productionBottomAllowed'])
        self.assertTrue(f.v['Sts']['resources'][5]['accepted'])
        a['productionBottomBusy']=True;f.run(Inp=a);beltId=f.v['Sts']['resources'][4]['id']
        self.assertNotEqual(beltId,localId)
        a.update(actionDone=True,outputPending=False);f.run(Inp=a)
        self.assertEqual(f.v['Sts']['resources'][4]['id'],beltId)
        self.assertTrue(f.v['Sts']['resources'][4]['accepted']);self.assertFalse(f.v['Sts']['resources'][5]['accepted'])
    def test_latched_reconciliation_fault_does_not_block_physical_idle_recovery(self):
        r = self.r
        station = r.instance('FB_StationRecovery')
        robot = r.instance('FB_RobotRecovery')
        c = context(r)
        proposal = copy.deepcopy(c)
        proposal['occupied'][1] = True
        rx = r.value('ST_RobotRxV2')
        rx.update(production_home=True, production_loadKnown=True)
        cmd = r.value('ST_RobotCommands')
        cmd['recover'] = True
        p = plant(r)
        p.update(stationRecoveryRequired=True, stationRecoveryBlocked=True)
        args = dict(Context=c, Proposal=proposal, Plant=p, Rx=rx, Cmd=cmd, AtRecovery=True, Neutral=True)
        robot.run(**args)
        station.run(Invalidate=True, Committed=robot.v['Approved'])
        self.assertFalse(robot.v['Approved'])
        self.assertTrue(station.v['Required'])
        self.assertFalse(c['occupied'][1])
        p['stationRecoveryBlocked'] = False
        robot.run(**args)
        station.run(Invalidate=True, Committed=robot.v['Approved'])
        self.assertTrue(robot.v['Approved'])
        self.assertFalse(station.v['Required'])
        self.assertTrue(c['occupied'][1])
    def test_old_completion_cannot_release_new_operation(self):
        r=self.r;f=r.instance('FB_StationTransport');a=r.value('ST_StationTransportIn')
        a.update(permit=True,resourcesUsed=True,localRequest=True,localReady=True,localAllowed=True,requireIds=True)
        f.run(Inp=a);ident=f.v['Sts']['operationId']
        a.update(localRequest=False,actionDone=True,doneId=ident+1);f.run(Inp=a)
        self.assertEqual(f.v['Sts']['operationId'],ident);self.assertFalse(f.v['Sts']['done'])
        self.assertTrue(f.v['Sts']['resources'][5]['accepted'])
        a['doneId']=ident;f.run(Inp=a);self.assertTrue(f.v['Sts']['done'])
    def test_material_events_are_atomic_and_duplicates_have_no_effect(self):
        r=self.r;f=r.instance('FB_StationMaterial');a=r.value('ST_StationMaterialIn')
        a.update(valid=True,reconcile=True,useEvents=True);a['restored'][4]=True;a['restored'][7]=True
        f.run(Inp=a);a['reconcile']=False
        a['events'][1].update(id=1,source=4,target=5);a['events'][2].update(id=2,source=7,target=0)
        f.run(Inp=a);self.assertTrue(f.v['Sts']['occupied'][5]);self.assertFalse(f.v['Sts']['occupied'][7])
        snapshot=copy.deepcopy(f.v['Sts']['occupied']);f.run(Inp=a);self.assertEqual(f.v['Sts']['occupied'],snapshot)
        a['events'][1].update(id=3,source=5,target=6);a['events'][2].update(id=4,source=4,target=1)
        f.run(Inp=a);self.assertTrue(f.v['Sts']['fault']);self.assertEqual(f.v['Sts']['occupied'],snapshot)
    def test_station_recovery_preserves_generations_and_operation_ids(self):
        r = self.r
        robot = r.instance('FB_RobotRecovery')
        c = context(r)
        proposal = copy.deepcopy(c)
        c['hmiGeneration'] = 42
        c['station']['nextOperationId'] = 100
        proposal['hmiGeneration'] = 1
        proposal['occupied'][4] = True
        proposal['elevatorLoadPresent'] = False
        rx = r.value('ST_RobotRxV2')
        rx.update(production_home=True, production_loadKnown=True, production_loadMask=1)
        cmd = r.value('ST_RobotCommands')
        p = plant(r)
        args = dict(Context=c, Proposal=proposal, Plant=p, Rx=rx, Cmd=cmd, AtRecovery=True, Neutral=True)
        cmd['newEmptyContext'] = True
        robot.run(**args)
        self.assertFalse(robot.v['Approved'])
        self.assertFalse(c['occupied'][4])
        cmd.update(newEmptyContext=False, recover=True)
        robot.run(**args)
        self.assertFalse(robot.v['Approved'])
        self.assertFalse(c['occupied'][4])
        proposal['elevatorLoadPresent'] = True
        robot.run(**args)
        self.assertTrue(robot.v['Approved'])
        self.assertTrue(c['occupied'][4])
        self.assertEqual(c['hmiGeneration'], 42)
        self.assertEqual(c['station']['nextOperationId'], 100)
    def test_driver_ignores_unverified_mapping(self):
        from plc_station_main import MainCell
        cell=MainCell();f=cell.r.instance('FB_ElevatorDriveAdapter');f.v['Altivar_320']=False
        cmd=cell.r.value('ST_ElevatorDriveCmd');cmd.update(enable=True,forward=True,reference_=100)
        f.run(Cmd=cmd,MappingVerified=False,CommHealthy=True,FrequencyValid=True)
        self.assertFalse(f.v['Feedback']['valid']);self.assertFalse(f.v['fbAtv'].v['i_xEn'])
        f.run(Cmd=cmd,MappingVerified=True,CommHealthy=True,FrequencyValid=False)
        self.assertFalse(f.v['fbAtv'].v['i_xFwd'])

class FullStationTests(unittest.TestCase):
    def test_two_complete_stacks_each_mode_with_real_controller_and_ls(self):
        from plc_station_cosim import StationCell
        for mode,batches in [(2,20),(1,12)]:
            with self.subTest(mode=mode):
                c=StationCell(mode);c.start()
                for n in range(batches):
                    c.begin();c.until(lambda:c.c['goodCount']==c.quantity*(n+1))
                    c.until(lambda:c.controller.v['robot'].v['Ledger'].v['Unsettled']==0)
                c.until(lambda:c.c['stackCount']==2)
                self.assertEqual(c.events.count('stackFinished'),2)
                self.assertFalse(c.controller.v['Outp']['robot_Sts']['recoveryRequired'])
    def test_manual_movement_does_not_revoke_its_own_authorization(self):
        from plc_station_cosim import StationCell
        c=StationCell(2);c.command('modeManual')
        c.inp['station_ManualInterlocks']['allowPositive'][10]=True
        c.inp['station_ManualInterlocks']['allowNegative'][10]=True
        c.hmi['link']['uiActivePanel']=112
        c.scan();c.hmi['stationManual']['positive'][10]=True
        for _ in range(5):c.scan()
        self.assertTrue(c.controller.v['Outp']['station_V201Out']['work'])
        self.assertTrue(c.controller.v['stationRecovery'].v['Required'])
        self.assertFalse(c.controller.v['transport'].v['Sts']['fault'])
        c.hmi['stationManual']['positive'][10]=False;c.scan();c.scan()
        c.command('modeAuto');self.assertFalse(c.controller.v['Outp']['robot_Sts']['order']['newPermit'])
        c.proposal.update(copy.deepcopy(c.c));c.proposal['occupancyKnown']=True
        c.proposal['occupied']={i:c.positions[i] is not None for i in range(1,8)}
        c.proposal['elevatorLoadPresent']=c.positions[4] is not None
        c.command('recoveryConfirm');c.scan()
        self.assertFalse(c.controller.v['stationRecovery'].v['Required'])
        self.assertFalse(c.controller.v['Outp']['robot_Sts']['order']['running'])
    def test_invalid_drive_measurement_revokes_permits_and_requires_reconciliation(self):
        from plc_station_cosim import StationCell
        c=StationCell(2);c.start();c.driveValid=False;c.scan()
        out=c.controller.v['Outp']
        self.assertFalse(out['robot_Tx']['production_newOperationPermit'])
        self.assertFalse(out['robot_Tx']['area_elevator_granted'])
        self.assertFalse(out['drive']['forward']);self.assertFalse(out['drive']['reverse'])
        c.driveValid=True
        for _ in range(5):c.scan()
        self.assertFalse(c.controller.v['Outp']['robot_Sts']['order']['running'])
        self.assertTrue(c.controller.v['stationRecovery'].v['Required'])
    def test_mcm_loss_blocks_v203_and_return_does_not_replay_a_held_request(self):
        from plc_station_cosim import StationCell
        cell = StationCell(2)
        cell.cfg['station_McmStatusCoversGuardLock'] = True
        cell.inp['io_di']['doorLockStatusValid'] = False
        cell.command('modeManual')
        cell.inp['station_ManualInterlocks']['allowPositive'][12] = True
        cell.hmi['link']['uiActivePanel'] = 112
        cmd = cell.hmi['stationManual']

        cell.scan()
        cmd['positive'][12] = True
        for _ in range(5):

            cell.scan()
        self.assertTrue(cell.controller.v['Outp']['station_Coils'][7]['work'])

        cell.inp['robot_Plant']['safetyOK'] = False
        cell.scan()
        out = cell.controller.v['Outp']
        self.assertFalse(out['station_Coils'][7]['work'] or out['station_Coils'][7]['home'])
        self.assertTrue(out['robot_Tx']['production_criticalBlock'])
        self.assertFalse(out['robot_Sts']['session'])

        cell.inp['robot_Plant']['safetyOK'] = True
        for _ in range(5):

            cell.scan()
            self.assertFalse(out['station_Coils'][7]['work'] or out['station_Coils'][7]['home'])
        self.assertTrue(out['robot_Sts']['recoveryRequired'])

        cell.proposal.update(copy.deepcopy(cell.c))
        cell.proposal['occupancyKnown'] = True
        cell.proposal['occupied'] = {i: load is not None for i, load in cell.positions.items()}
        cell.proposal['elevatorLoadPresent'] = cell.positions[4] is not None
        cell.command('recoveryConfirm')
        cell.native.set(cell.native.b, 'contextChecked', True)
        cell.native.set(cell.native.b, 'recoveryApproved', True)
        cell.until(lambda: out['robot_Sts']['session'])
        for _ in range(5):

            cell.scan()
            self.assertFalse(out['station_Coils'][7]['work'] or out['station_Coils'][7]['home'])
        cmd['positive'][12] = False
        cell.scan()
        cmd['positive'][12] = True
        for _ in range(5):

            cell.scan()
        self.assertTrue(out['station_Coils'][7]['work'])

    def test_io_return_does_not_resume_production(self):
        from plc_station_cosim import StationCell
        c=StationCell(2);c.start();c.inp['station_Inputs']['gatewayHealthy']=False;c.scan()
        out=c.controller.v['Outp'];self.assertFalse(out['robot_Tx']['production_newOperationPermit'])
        self.assertFalse(out['drive']['forward']);self.assertFalse(out['drive']['reverse'])
        c.inp['station_Inputs']['gatewayHealthy']=True
        for _ in range(10):c.scan()
        self.assertFalse(c.controller.v['Outp']['robot_Sts']['order']['running'])
        self.assertTrue(c.controller.v['stationRecovery'].v['Required'])
    def test_manual_imm_requires_current_panel_and_fresh_frame(self):
        from plc_station_cosim import StationCell
        c=StationCell(2);c.command('robotDisable');c.command('modeManual')
        c.start()
        c.cfg['immCloseVerified']=True
        c.cfg['robot_Cfg']['manualHoldTimeout']=30
        c.hmi['link']['uiActivePanel']=201;c.scan()
        c.hmi['immManual']['positive'][1]=True;c.scan()
        self.assertTrue(c.controller.v['Outp']['robot_Sts']['imm']['mouldClose'])
        c.hmi['manualFrameValid']=False;c.scan()
        self.assertFalse(c.controller.v['Outp']['robot_Sts']['imm']['mouldClose'])
        c.hmi['manualFrameValid']=True
        c.hmi['immManual']['positive'][1]=False;c.scan()
        c.hmi['immManual']['positive'][1]=True;c.scan()
        self.assertTrue(c.controller.v['Outp']['robot_Sts']['imm']['mouldClose'])
        c.hmi['link']['uiActivePanel']=112;c.scan()
        self.assertFalse(c.controller.v['Outp']['robot_Sts']['imm']['mouldClose'])
    def test_current_scan_critical_blocks_tx_and_drive(self):
        from plc_station_cosim import StationCell
        c=StationCell(2);c.start();c.scan()
        c.cfg['station_AlarmCfg']['critical'][53]=True;c.inp['station_AlarmInputs']['active'][53]=True
        c.scan();out=c.controller.v['Outp']
        self.assertFalse(out['robot_Tx']['production_newOperationPermit'])
        self.assertFalse(out['robot_Tx']['imm_newCyclePermit']);self.assertFalse(out['drive']['forward'])
        self.assertFalse(out['drive']['reverse'])
    def test_next_box_order_waits_for_new_container_and_measured_edge(self):
        from plc_station_cosim import StationCell
        c = StationCell(1)
        c.start()
        def wire():
            return c.controller.v['Outp']['robot_Tx']
        c.until(lambda: wire()['area_elevator_ready'])
        c.begin()
        c.until(lambda: c.c['goodCount'] == 7)
        old_stack = c.c['stackId']
        c.command('orderEnd')
        c.until(lambda: not c.c['orderActive'], limit=500)
        self.assertFalse(c.hmi['permit']['orderOpen']['xAllowed'])
        self.assertIsNone(c.positions[4])
        self.assertEqual(c.axis, 4)
        self.assertNotEqual(c.c['stackId'], old_stack)
        self.assertEqual(c.c['goodCount'], 7)
        c.until(lambda: c.native.get(c.native.p, 'state') == 720 and not c.controller.v['Outp']['robot_Sts']['order']['settled'])
        c.native.set(c.native.b, 'stationIdleConfirmed', True)
        c.native.set(c.native.b, 'newApproved', True)
        c.until(lambda: not c.native.get(c.native.b, 'needsRecovery') and not c.native.get(c.native.b, 'newApproved'))
        c.until(lambda: c.native.get(c.native.p, 'state') == 710 and c.hmi['permit']['orderOpen']['xAllowed'])
        c.command('orderOpen')
        c.start()
        self.assertTrue(c.controller.v['Outp']['robot_Sts']['order']['running'])
        for _ in range(30):
            c.scan()
            self.assertFalse(wire()['area_elevator_ready'] or wire()['area_elevator_granted'])
        c.positions[1] = {'trays': 1}
        c.until(lambda: c.controller.v['fbTopFlow'].v['Sts']['Pos1SensorStable'])
        c.inp['io_di']['ind_button_container_ready'] = True
        c.scan()
        c.inp['io_di']['ind_button_container_ready'] = False
        for _ in range(300):
            c.scan()
            if wire()['area_elevator_ready']:
                break
            self.assertFalse(wire()['area_elevator_granted'])
        self.assertTrue(wire()['area_elevator_ready'], c.debug())
        self.assertIsNotNone(c.positions[4])
        self.assertGreater(c.axis, c.p4edge)
        self.assertLess(c.axis, 4)
        self.assertTrue(c.controller.v['elevStat']['xStandstill'])
        c.begin()
        c.until(lambda: c.c['goodCount'] == 14)

    def test_box_stop_keeps_edge_and_recovery_remeasures_same_load(self):
        from plc_station_cosim import StationCell
        c = StationCell(1)
        c.start()
        def ready():
            return c.controller.v['Outp']['robot_Tx']['area_elevator_ready']
        def stop():
            c.physicalStop = True
            c.scan()
            c.physicalStop = False
            c.until(lambda: c.controller.v['Outp']['robot_Sts']['order']['stopped'])
        c.until(ready)
        position = c.axis
        stack = c.c['stackId']
        stop()
        c.start()
        c.until(ready)
        self.assertEqual(c.axis, position)
        self.assertEqual(c.c['stackId'], stack)
        stop()
        c.command('modeManual')
        c.inp['station_ManualInterlocks']['allowPositive'][4] = True
        c.hmi['link']['uiActivePanel'] = 112
        jog = c.hmi['stationManual']

        c.scan()
        jog['positive'][4] = True
        for _ in range(12):

            c.scan()
        jog['positive'][4] = False
        c.until(lambda: c.controller.v['physicalIdle'] and not c.controller.v['manual'].v['Sts']['active'])
        self.assertIsNotNone(c.positions[4])
        self.assertTrue(c.inp['station_Inputs']['occupied'][4])
        self.assertFalse(c.controller.v['elevStat']['xContainerEdgeReached'])
        c.command('modeAuto')
        c.proposal.update(copy.deepcopy(c.c))
        c.proposal['occupancyKnown'] = True
        c.proposal['occupied'] = {i: load is not None for i, load in c.positions.items()}
        c.proposal['elevatorLoadPresent'] = c.positions[4] is not None
        c.command('recoveryConfirm')
        for _ in range(4):
            c.scan()
            self.assertFalse(ready())
        c.start()
        c.until(ready)
        self.assertEqual(c.c['stackId'], stack)
        self.assertGreater(c.axis, c.p4edge)

    def test_standalone_cycles_and_high_start_across_mode_change(self):
        from plc_station_cosim import StationCell
        c = StationCell(2)
        c.command('robotDisable')
        c.start()
        imm = c.inp['robot_Plant']['imm']
        tx = lambda: c.controller.v['Outp']['robot_Tx']
        first_cycle = c.c['nextCycleId']
        for _ in range(4):
            imm['startConfirmed'] = False
            c.scan()
            imm['startConfirmed'] = True
            c.scan()
            self.assertEqual(tx()['imm_unsettledCount'], 0)
            self.assertTrue(tx()['imm_applied_mouldClose'])
        c.command('robotEnable')
        c.start()
        self.assertEqual(c.c['nextCycleId'], first_cycle)
        self.assertEqual(tx()['imm_unsettledCount'], 0)
        c.begin()
        c.until(lambda: c.c['goodCount'] == c.quantity)
        self.assertEqual(c.c['nextCycleId'], (first_cycle + 1) % 65536)

    def test_drain_takes_unaccepted_p1_and_routes_each_unload_through_p6(self):
        from plc_station_cosim import StationCell
        c = StationCell(1)
        c.positions[1] = {'trays': 1}
        c.until(lambda: c.c['occupied'][1])
        self.assertFalse(c.controller.v['fbTopFlow'].v['Sts']['Pos1Accepted'])
        c.command('orderEnd')
        c.start()
        lower_moves = []
        reached_b102 = False
        for _ in range(700):
            c.scan()
            top = c.controller.v['fbTopFlow'].v
            if top['Sts']['SrcPos'] == 1 and top['Cmd']['EmptyingMode']:
                reached_b102 |= top['Inp']['sPos2_raw']
                self.assertFalse(top['Sts']['P1ReleasedForLoad'])
            bottom = c.controller.v['fbBottom567'].v['Outp']
            if bottom['MaterialMovedPulse']:
                lower_moves.append((bottom['MaterialSource'], bottom['MaterialTarget'], bottom['AcceptedId']))
            if not c.c['orderActive']:
                break
        self.assertTrue(reached_b102)
        self.assertFalse(c.c['orderActive'], c.debug())
        self.assertFalse(any(c.positions.values()))
        to_p6 = [ident for source, target, ident in lower_moves if (source, target) == (5, 6)]
        to_p7 = [ident for source, target, ident in lower_moves if (source, target) == (6, 7)]
        self.assertEqual(len(to_p6), 3)
        self.assertEqual(to_p6, to_p7)
        self.assertEqual(len(set(to_p6)), 3)

    def test_stop_finishes_overlapping_injections_without_restart(self):
        from plc_station_cosim import StationCell
        for mode in [1,2]:
            with self.subTest(mode=mode):
                c=StationCell(mode);c.start();c.begin()
                c.until(lambda:c.c['cycles'][1]['picked'])
                c.begin();c.physicalStop=True;c.scan();c.physicalStop=False
                self.assertFalse(c.controller.v['Outp']['robot_Tx']['imm_newCyclePermit'])
                c.until(lambda:c.c['goodCount']==2*c.quantity)
                c.until(lambda:c.controller.v['Outp']['robot_Sts']['order']['settled'])
                self.assertEqual(c.events.count('immPickupCompleted'),2)
                for _ in range(10):c.scan()
                self.assertFalse(c.controller.v['Outp']['robot_Sts']['order']['running'])
    def test_hmi_pause_finishes_started_production_and_resumes_open_order(self):
        from plc_station_cosim import StationCell
        for mode in [1, 2]:
            with self.subTest(mode=mode):
                c = StationCell(mode)
                self.assertFalse(c.hmi['permit']['resume']['xAllowed'])
                c.start()
                c.begin()
                c.command('pause')
                self.assertTrue(c.hmi['state']['xHmiPausePending'])
                self.assertFalse(c.hmi['permit']['resume']['xAllowed'])
                self.assertFalse(c.controller.v['Outp']['robot_Tx']['imm_newCyclePermit'])
                c.until(lambda: c.hmi['state']['xHmiPaused'])
                self.assertTrue(c.c['orderActive'])
                self.assertEqual(c.c['goodCount'], c.quantity)
                c.until(lambda: c.hmi['permit']['resume']['xAllowed'])
                if mode == 1:
                    c.start()
                else:
                    c.command('resume')
                self.assertFalse(c.hmi['state']['xHmiPaused'])
                self.assertTrue(c.controller.v['Outp']['robot_Sts']['order']['newPermit'])
                self.assertEqual(c.c['goodCount'], c.quantity)

    def test_hmi_pause_finishes_current_drain_transfer_before_resuming(self):
        from plc_station_cosim import StationCell
        c = StationCell(2)
        c.command('orderEnd')
        c.start()
        c.until(lambda: c.controller.v['Outp']['io_dout']['ctrl_turn_on_top_conveyor'])
        operation = c.controller.v['transport'].v['Sts']['operationId']
        c.command('pause')
        c.until(lambda: c.hmi['state']['xHmiPaused'])
        self.assertEqual(c.controller.v['transport'].v['Sts']['operationId'], operation)
        self.assertFalse(c.controller.v['Outp']['drain']['runPermit'])
        self.assertTrue(c.c['orderActive'])
        c.until(lambda: c.hmi['permit']['resume']['xAllowed'])
        c.command('resume')
        c.until(lambda: not c.c['orderActive'], limit=400)
        self.assertFalse(any(c.positions.values()))

    def test_drain_stop_finishes_transfer_then_waits_for_start_and_last_pickup(self):
        from plc_station_cosim import StationCell
        c=StationCell(2);c.command('orderEnd');c.start()
        c.until(lambda:c.controller.v['Outp']['io_dout']['ctrl_turn_on_top_conveyor'])
        ident=c.controller.v['transport'].v['Sts']['operationId']
        c.physicalStop=True;c.scan();c.physicalStop=False
        c.until(lambda:c.controller.v['transport'].v['Sts']['owner']==0)
        self.assertEqual(c.controller.v['transport'].v['Sts']['operationId'],ident)
        for _ in range(8):c.scan()
        self.assertFalse(c.controller.v['Outp']['drain']['runPermit'])
        self.assertTrue(c.c['orderActive']);self.assertIsNotNone(c.positions[4])
        self.assertTrue(c.controller.v['Outp']['io_dout']['ctrl_LED_button_stop_process'])
        c.autoPickup=False;c.start()
        self.assertFalse(c.controller.v['Outp']['io_dout']['ctrl_LED_button_stop_process'])
        c.until(lambda:c.controller.v['fbBottom567'].v['Sts']['WaitingPickup'])
        for _ in range(8):c.scan()
        self.assertTrue(c.c['orderActive']);self.assertFalse(c.controller.v['Outp']['drain']['done'])
        c.autoPickup=True;c.until(lambda:not c.c['orderActive'],limit=400)
        self.assertFalse(any(c.positions.values()))
    def test_end_order_drains_actual_buffers_then_closes(self):
        from plc_station_cosim import StationCell
        c=StationCell(2);c.command('orderEnd');self.assertTrue(c.c['orderActive'])
        for _ in range(4):c.scan()
        self.assertFalse(c.controller.v['Outp']['drain']['runPermit'])
        c.start();c.until(lambda:not c.c['orderActive'],limit=400)
        self.assertFalse(any(c.positions.values()))
        self.assertTrue(c.controller.v['Outp']['station_Material']['emptyConfirmed'])

class EtherNetIpImageTests(unittest.TestCase):
    """Execute the actual I/O programs; hardware transport remains synthetic."""
    def setUp(self):
        from plc_station_main import MainCell
        self.cell = MainCell()
        self.robot = self.cell.g['GVL_Robot']

    def test_atv_communication_lamp_tracks_link_while_elevator_is_disabled(self):
        station = self.cell.g['GVL_Station']
        station['ElevatorCfgVerified'] = False
        hmi_status = self.cell.g['GVL_HMI']
        elevator = self.cell.main.v['station'].v['fbElevator']
        self.cell.g['GVL_IO_RAW']['di']['ATV320_stsWord_ETA3201'] = 0x0250
        self.cell.eip_health[260] = 1  # Festo działa niezależnie od ATV320.
        self.assertFalse(station['ElevatorCfgVerified'])
        self.assertFalse(station['DriveFrequencyValid'])

        for health, expected in ((0, False), (1, True), (0, False), (1, True)):
            with self.subTest(health=health):
                self.cell.eip_health[257] = health
                self.cell.scan()
                self.assertEqual(hmi_status['hmiStatus']['xVfdCommOk'], expected)
                self.assertEqual(elevator.v['stIn']['xCommOk'], expected)
                self.assertFalse(elevator.v['stOut']['Drive']['enable'])

    def test_conveyor_standstill_follows_final_plc_outputs(self):
        outputs = self.cell.g['GVL_IO_RAW']['dout']
        inputs = self.cell.g['GVL_Station']['Inputs']
        signals = [('ctrl_turn_on_top_conveyor', 1), ('ctrl_turn_on_elevator_conveyor_in', 2),
                   ('ctrl_turn_on_elevator_conveyor_out', 2), ('ctrl_turn_on_bottom_conveyor', 3)]
        self.cell.scan()
        self.assertTrue(all(inputs['beltsStopped'].values()))
        for signal, belt in signals:
            outputs[signal] = True
            self.cell.scan()
            self.assertEqual(inputs['beltsStopped'], {i: i != belt for i in range(1, 4)})
            outputs[signal] = False
            self.cell.scan()
            self.assertTrue(all(inputs['beltsStopped'].values()))
        self.cell.g['PLC_GVL']['PLC_R']['i_lwSystemFault_1'] = 1
        self.cell.scan()
        self.assertFalse(any(inputs['beltsStopped'].values()))

    def test_confirmed_io_configuration_is_loaded_at_startup(self):
        station = self.cell.g['GVL_Station']
        self.assertTrue(station['Inputs']['mappingVerified'])
        self.assertTrue(station['IoCfg']['configured'])
        self.assertEqual(station['IoCfg']['stable'], 50)
        self.assertTrue(self.robot['stationIoBound'])
        self.assertTrue(self.robot['Plant']['retentionVerified'])
        self.assertEqual(station['ElevatorCfg']['rMaxSpeed_Hz'], 15.0)
        self.assertEqual(station['ElevatorCfg']['rStopSpeedThreshold_Hz'], 0.1)
        self.cell.scan()
        context = self.cell.g['GVL_RobotRetain']['Context']
        self.assertTrue(all(row['verified'] for row in context['stationParameters'].values()))
        self.assertEqual(context['stationParameters'][2]['fastHz'], 15.0)
        self.assertTrue(station['AlarmCfg']['policyVerified'])
        self.assertTrue(station['AlarmCfg']['critical'][25])
        self.assertFalse(station['AlarmCfg']['critical'][49])
        self.assertFalse(station['AlarmCfg']['latched'][49])
        self.assertFalse(self.robot['Plant']['loadsConfirmed'])
        self.assertFalse(self.robot['Plant']['robotContextConfirmed'])
        self.assertFalse(self.cell.main.v['station'].v['robot'].v['Gripper'].v['Fault'])
        context['stationParameters'][2]['stopDelayMs'] = 2500
        self.assertFalse(station['Inputs']['imageFresh'])
        self.assertFalse(any(station['Inputs']['moduleHealthy'].values()))
        self.assertFalse(self.robot['Plant']['safetyOK'])
        self.cell.connect_festo_scanner()
        self.assertEqual(context['stationParameters'][2]['stopDelayMs'], 2500)
        self.assertTrue(station['Inputs']['imageFresh'])
        self.assertTrue(all(station['Inputs']['moduleHealthy'][i] for i in range(1, 12)))
        self.cell.g['GVL_IO_RAW']['di']['ind_mcm_ready'] = True
        self.cell.g['PLC_GVL']['PLC_R']['i_lwSystemFault_1'] = 1
        self.cell.scan()
        self.assertFalse(self.robot['Plant']['safetyValid'])
        self.assertFalse(self.robot['Plant']['safetyOK'])
        self.cell.eip_health[260] = 0
        self.cell.scan()
        self.assertFalse(station['Inputs']['imageFresh'])
        self.assertFalse(any(station['Inputs']['moduleHealthy'].values()))

    def test_wired_b205_supplies_p4_and_hmi_with_local_io_validity(self):
        import re

        station = self.cell.g['GVL_Station']
        raw = self.cell.g['GVL_IO_RAW']['di']
        vijeo = self.cell.g['GVL_HMI']['vijeo']
        source = self.cell.r.root / 'MachineExpert/GVLs/ST_GVL_IO_DI_RAW.st'
        addresses = re.findall(r'(\w+)\s+AT\s+(%IX\d+\.\d+)\s*:', source.read_text(encoding='utf-8'))
        self.assertEqual([name for name, addr in addresses if addr == '%IX7.4'],
                         ['ind_container_in_elevator_position'])
        self.robot['stationIoBound'] = True
        station['LocalIoHealthy'] = True

        for present in (False, True, False):
            raw['ind_container_in_elevator_position'] = present
            self.cell.scan()
            self.assertEqual(self.cell.main.v['inp']['station_Inputs']['occupied'][4], present)
            self.assertEqual(vijeo['value']['ind_B205'], present)
            self.assertTrue(vijeo['valid']['ind_B205'])

        self.cell.g['PLC_GVL']['PLC_R']['i_lwSystemFault_1'] = 1
        self.cell.scan()
        self.assertFalse(vijeo['valid']['ind_B205'])
        self.assertFalse(self.cell.main.v['inp']['station_Inputs']['positionValid'][4])

    def test_elevator_service_toggle_and_jog_with_no_fanuc_or_festo(self):
        station = self.cell.g['GVL_Station']
        shared = self.cell.g['GVL_HMI']
        raw = self.cell.g['GVL_IO_RAW']
        controller = self.cell.main.v['station']
        context = self.cell.g['GVL_RobotRetain']['Context']
        native_atv = self.cell.main.v['driveAdapter'].v['fbAtv'].v
        hmi = shared['hmiV2']
        link = hmi['link']
        command = hmi['cmd']['elevatorMaintenanceToggle']
        up = down = False
        sequence = 0
        relay = 'ctrl_set_elevator_maintenance_mode'

        self.robot['stationIoBound'] = True
        self.robot['Cfg']['hmiTimeout'] = 60
        self.robot['Cfg']['manualHoldTimeout'] = 60
        self.robot['Plant']['retentionVerified'] = True
        station.update(LocalIoHealthy=True, StopPolarityVerified=True, StopHighWhenPressed=True, ElevatorCfgVerified=True,
                       DriveFrequencyValid=True, ElevatorServiceMotionPermitted=True, ElevatorServiceMotionPermitValid=True)
        station['ElevatorCfg'].update(xFwdIsUp=True, rMaxSpeed_Hz=40, rStopSpeedThreshold_Hz=1,
                                      wStsMask_Fault=8, tVfdResetPulse=20)
        context['stationParameters'][2].update(verified=True, slowHz=5, sensorStableMs=10,
                                              moveTimeoutMs=1000, stopDelayMs=30)
        self.cell.eip_health[257] = 1
        raw['di'].update(ind_mcm_ready=True, ind_robot_cell_doors_closed=True, ind_robot_cell_doors_locked=True,
                         doorDeviceStatusValid=True, doorLockStatusValid=True)
        controller.v['fbSafetyDoor'].v['Cfg']['tStable'] = 10
        # Manual zostało wybrane przed utratą łącza z robotem.
        controller.v['robot'].v['Order'].v['manualMode'] = True
        link['uiActivePanel'] = 112

        def scan(heartbeat=True):
            if heartbeat:
                link['uiHmiHeartbeat'] += 1
            nonlocal sequence
            sequence = sequence % 255 + 1
            shared['diManualFrame'] = (sequence << 23) | (2 << 20) | ((int(up) + 2 * int(down)) << 2)
            self.cell.scan()

        def toggle(request_id, accepted, active):
            command.update(xReq=True, udiSessionId=link['udiSessionId'], udiRequestId=request_id)
            scan()
            self.assertEqual(raw['dout'][relay], active)
            self.assertEqual(shared['hmiStatus']['xElevatorMaintenanceActive'], active)
            scan()
            reply = hmi['rsp']['elevatorMaintenanceToggle']
            self.assertTrue(reply['xAck'])
            self.assertEqual(reply['uiResult'], 1 if accepted else 2)
            command['xReq'] = False
            scan()

        def assert_direction(up=False, down=False):
            self.assertEqual(native_atv['i_xFwd'], up)
            self.assertEqual(native_atv['i_xRev'], down)
            self.assertEqual(native_atv['i_wSpdRef'], 50 if up or down else 0)

        for _ in range(4):
            scan()
        link['xArmReq'] = True
        scan()
        link['xArmReq'] = False

        self.assertFalse(link['xArmed'])
        self.assertTrue(link['xElevatorServiceArmed'])
        self.assertFalse(station['Io']['valid'])
        self.assertFalse(self.robot['Sts']['session'])

        raw['di']['ATV320_currentFrequency_RFR3202'] = 40
        scan()
        toggle(1, accepted=False, active=False)
        raw['di']['ATV320_currentFrequency_RFR3202'] = 0
        for _ in range(4):
            scan()
        toggle(2, accepted=True, active=True)
        toggle(2, accepted=False, active=True)

        hmi['cmd']['modeAuto'].update(xReq=True, udiSessionId=link['udiSessionId'], udiRequestId=3)
        scan()
        self.assertEqual(hmi['rsp']['modeAuto']['uiResult'], 2)
        hmi['cmd']['modeAuto']['xReq'] = False

        up = True
        scan()
        assert_direction(up=True)
        raw['di']['ind_elevator_in_top_pos'] = True
        scan()
        assert_direction()
        raw['di']['ind_elevator_in_top_pos'] = False
        for _ in range(4):
            scan()
        assert_direction()

        up = False
        scan()
        down = True
        scan()
        assert_direction(down=True)
        station['ElevatorServiceMotionPermitValid'] = False
        scan()
        assert_direction()
        self.assertTrue(raw['dout'][relay])
        station['ElevatorServiceMotionPermitValid'] = True
        for _ in range(3):
            scan()
        assert_direction()

        down = False
        scan()
        up = True
        scan()
        assert_direction(up=True)
        toggle(3, accepted=True, active=False)
        assert_direction()

        up = False
        for _ in range(3):
            scan()
        toggle(4, accepted=True, active=True)
        up = True
        down = True
        scan()
        assert_direction()
        down = False
        scan()
        assert_direction()
        up = False
        scan()
        up = True
        scan()
        assert_direction(up=True)
        for _ in range(8):
            scan(heartbeat=False)
        self.assertFalse(link['xElevatorServiceArmed'])
        self.assertFalse(raw['dout'][relay])
        assert_direction()

        up = False
        scan()
        link['xArmReq'] = True
        scan()
        link['xArmReq'] = False

        toggle(1, accepted=True, active=True)
        controller.v['robot'].v['Order'].v['manualMode'] = False
        scan()
        self.assertFalse(raw['dout'][relay])
        assert_direction()

    def test_input_bit_positions_endianness_and_current_scan_decode(self):
        import struct
        frames = [[0] * 40, [65535] * 40]
        frames += [[1 << bit] * 40 for bit in range(16)]
        frames += [[((index + 1) * 0x0102 + 0x0080) & 65535 for index in range(40)], [0] * 40]
        self.robot['EipOutWords'].update({index: 0xA55A for index in range(40)})
        self.robot['RawOut'].update({index: 0x5A for index in range(80)})
        for number, words in enumerate(frames):
            with self.subTest(frame=number):
                self.robot['EipInWords'].update(dict(enumerate(words)))
                self.robot['RawIn'].update({index: 0xCC for index in range(80)})
                self.cell.g['PRG_IO_Read'].run()
                self.assertEqual(bytes(self.robot['RawIn'][index] for index in range(80)),
                                 struct.pack('<40H', *words))
                self.assertEqual(self.robot['Rx']['link_version'], words[4])
                self.assertEqual(self.robot['Rx']['link_heartbeat'], words[5])
                self.assertEqual(list(self.robot['EipInWords'].values()), words)
                self.assertTrue(all(value == 0xA55A for value in self.robot['EipOutWords'].values()))
                self.assertTrue(all(value == 0x5A for value in self.robot['RawOut'].values()))

    def test_festo_input_bits_reach_only_the_documented_hmi_signal(self):
        def limit_switches(first, last):
            return [f'V{valve}_{position}' for valve in range(first, last + 1)
                    for position in ('HP', 'WP')]

        expected = {
            0: limit_switches(401, 402) + ['B401', 'B402'],
            2: limit_switches(101, 104),
            3: limit_switches(105, 108),
            4: limit_switches(109, 110) + ['B101', 'B102', 'B103'],
            5: limit_switches(301, 304),
            6: [None, 'B302', 'B303', 'B304'],
            9: limit_switches(201, 203),
            11: limit_switches(501, 501),
        }
        self.cell.connect_festo_scanner()
        image = self.cell.g['GVL_Festo']['EipInBytes']
        hmi = self.cell.g['GVL_HMI']['vijeo']
        all_signals = {f'ind_{alias}' for aliases in expected.values() for alias in aliases if alias}
        for byte, aliases in expected.items():
            for bit in range(8):
                with self.subTest(byte=byte, bit=bit):
                    image[byte] = 1 << bit
                    self.cell.scan()
                    alias = aliases[bit] if bit < len(aliases) else None
                    active = {name for name in all_signals if hmi['value'][name]}
                    self.assertEqual(active, {f'ind_{alias}'} if alias else set())
                    if alias:
                        self.assertTrue(hmi['valid'][f'ind_{alias}'])
                    image[byte] = 0

    def test_v501_hmi_indicates_the_sensor_without_authorizing_motion(self):
        festo = self.cell.g['GVL_Festo']
        hmi = self.cell.g['GVL_HMI']['vijeo']
        for byte, home, work in ((2, False, True), (1, True, False),
                                 (3, False, False), (0, False, False)):
            with self.subTest(byte=byte):
                festo['EipInBytes'][11] = byte
                self.cell.scan()
                self.assertEqual(hmi['cylinders'][0]['atHome'], home)
                self.assertEqual(hmi['cylinders'][0]['atWork'], work)
                self.assertFalse(hmi['valid']['ind_V501_HP'])
                self.assertFalse(hmi['valid']['ind_V501_WP'])
                self.assertFalse(hmi['cylinders'][0]['valid'])
                self.assertFalse(self.robot['Tx']['cyl_V501_atHome'])
                self.assertFalse(self.robot['Tx']['cyl_V501_atWork'])
                self.assertEqual(festo['EipOutWords'][2] & 0x03, 0)
                self.assertFalse(hmi['cylinders'][1]['atHome'])
                self.assertFalse(hmi['cylinders'][1]['atWork'])

    def test_feedback_reaches_consumers_and_stale_values_lose_validity(self):
        station = self.cell.g['GVL_Station']
        station['B301PolarityVerified'] = False
        station['IoCfg'].update(configured=True, stable=10)
        self.cell.connect_festo_scanner()
        station.update(LocalIoHealthy=True, StopPolarityVerified=True, StopHighWhenPressed=True)
        self.robot['stationIoBound'] = True
        self.robot['storageIn']['Left']['configured'] = True
        self.robot['storageIn']['Right']['configured'] = True
        self.robot['Plant']['imm']['valid'] = True
        raw = self.cell.g['GVL_IO_RAW']['di']
        raw.update(ind_gripper_1_work=True, ind_e67_imm_mould_open=True,
                   ind_spacer_storage_robot_side_doors_opening_permission=True)
        festo = self.cell.g['GVL_Festo']['EipInBytes']
        festo.update({0: 0x29, 4: 0x50, 5: 0x41, 6: 0x0B, 11: 0x01})
        self.cell.scan()
        inp = self.cell.main.v['inp']
        inputs = inp['station_Inputs']
        self.assertEqual(list(inputs['occupied'].values()), [True, False, True, False, True, False, True])
        self.assertTrue(inputs['lowerStop'][1]['ind_1_bwd'])
        self.assertTrue(inputs['lowerStop'][2]['ind_2_bwd'])
        self.assertTrue(inputs['lowerFeedbackValid'])
        self.assertTrue(inp['robot_storageIn']['Left']['atHome'])
        self.assertTrue(inp['robot_storageIn']['Right']['atWork'])
        self.assertTrue(inp['robot_storageIn']['Empty'])
        self.assertTrue(inp['robot_storageIn']['RobotSideOpeningPermission'])
        self.assertTrue(inp['robot_Plant']['cylinders'][1]['atHome'])
        self.assertTrue(inp['robot_Plant']['cylinders'][2]['atWork'])
        self.assertTrue(inp['robot_Plant']['imm']['mouldOpen'])
        hmi = self.cell.g['GVL_HMI']['vijeo']
        self.assertFalse(hmi['valid']['ind_B301'])
        self.assertFalse(self.cell.main.v['station'].v['fbBottom567'].v['Inp']['Valid'])
        station['B301PolarityVerified'] = True
        self.cell.scan()
        bottom = self.cell.main.v['station'].v['fbBottom567']
        self.assertTrue(bottom.v['Inp']['Valid'])
        self.assertTrue(bottom.v['Inp']['sElevatorEmptied_raw'])
        self.assertTrue(hmi['valid']['ind_B301'])
        self.assertFalse(hmi['value']['ind_B301'])
        festo[6] &= ~1
        self.cell.scan()
        self.assertFalse(bottom.v['Inp']['sElevatorEmptied_raw'])
        self.assertTrue(hmi['value']['ind_B301'])
        station['B301HighWhenOccupied'] = False
        self.cell.scan()
        self.assertTrue(bottom.v['Inp']['sElevatorEmptied_raw'])
        self.assertFalse(hmi['value']['ind_B301'])
        exchange = self.cell.g['PRG_IO_Read'].v['festoDiag'].v['exchange'].v
        exchange['q_abyResponseData'][12 + (9 - 1) * 12 + 4] = 0
        exchange['q_abyResponseData'][12 + (16 - 1) * 12 + 4] = 0
        self.cell.g['PLC_GVL']['PLC_R']['i_lwSystemFault_1'] = 1
        station['StopPolarityVerified'] = False
        self.cell.wait_festo_poll()
        inp = self.cell.main.v['inp']
        self.assertFalse(hmi['valid']['ind_B301'])
        self.assertFalse(hmi['value']['ind_B301'])
        self.assertFalse(bottom.v['Inp']['Valid'])
        self.assertTrue(hmi['valid']['ind_V301_HP'])
        self.assertFalse(hmi['valid']['ind_B302'])
        self.assertFalse(hmi['valid']['ind_V501_HP'])
        self.assertFalse(hmi['valid']['ind_V502_WP'])
        self.assertFalse(inp['robot_Plant']['cylinders'][1]['atHome'])
        self.assertFalse(inp['robot_Plant']['imm']['valid'])
        self.assertTrue(inp['robot_Plant']['physicalStop'])

    def test_held_start_requires_release_after_io_returns(self):
        station = self.cell.g['GVL_Station']
        self.robot['stationIoBound'] = True
        raw = self.cell.g['GVL_IO_RAW']['di']
        raw['ind_button_start_process'] = True
        self.cell.scan()
        station.update(LocalIoHealthy=True, StopPolarityVerified=True, StopHighWhenPressed=True)
        self.cell.scan()
        self.assertFalse(self.cell.main.v['inp']['io_di']['ind_button_start_process'])
        self.assertTrue(self.cell.g['GVL_HMI']['vijeo']['value']['ind_S5'])
        raw['ind_button_start_process'] = False
        self.cell.scan()
        raw['ind_button_start_process'] = True
        self.cell.scan()
        self.assertTrue(self.cell.main.v['inp']['io_di']['ind_button_start_process'])

    def test_s4_is_process_stop_and_invalid_input_cannot_authorize_start(self):
        station = self.cell.g['GVL_Station']
        raw = self.cell.g['GVL_IO_RAW']['di']
        self.robot['stationIoBound'] = True
        station.update(LocalIoHealthy=True, StopPolarityVerified=False, StopHighWhenPressed=False)
        raw['ind_button_stop_process'] = True
        self.cell.scan()
        self.assertTrue(self.cell.main.v['inp']['robot_Plant']['physicalStop'])
        station['StopPolarityVerified'] = True
        self.cell.scan()
        self.assertFalse(self.cell.main.v['inp']['robot_Plant']['physicalStop'])
        raw['ind_button_stop_process'] = False
        self.cell.scan()
        self.assertTrue(self.cell.main.v['inp']['robot_Plant']['physicalStop'])
        self.assertTrue(self.cell.g['GVL_HMI']['vijeo']['value']['ind_S4'])
        self.cell.g['PLC_GVL']['PLC_R']['i_lwSystemFault_1'] = 1
        self.cell.scan()
        self.assertTrue(self.cell.main.v['inp']['robot_Plant']['physicalStop'])
        self.assertFalse(self.cell.g['GVL_HMI']['vijeo']['valid']['ind_S4'])

    def test_vacuum_feedback_needs_valid_status_and_live_process_image(self):
        festo = self.cell.g['GVL_Festo']
        self.cell.connect_festo_scanner()
        festo['VacuumFeedbackCfg'][1].update(verified=True, useOutB=False, vacuumBelowThreshold=True,
            holdThreshold=-300, releaseThreshold=-20, statusMask=1, statusExpected=1,
            qualityMask=3, qualityExpected=2)
        festo['EipInBytes'].update({13: 0x70, 14: 0xFE, 15: 1, 16: 2})
        self.cell.scan()
        def feedback():
            return self.cell.main.v['inp']['robot_Plant']['vacuum'][1]
        self.assertTrue(feedback()['valid'] and feedback()['ok'])
        self.assertFalse(feedback()['releaseConfirmed'])
        festo['EipInBytes'].update({13: 0, 14: 0})
        self.cell.scan()
        self.assertTrue(feedback()['releaseConfirmed'])
        festo['EipInBytes'][16] = 0
        self.cell.scan()
        self.assertFalse(feedback()['valid'] or feedback()['releaseConfirmed'])
        festo['EipInBytes'][16] = 2
        self.cell.eip_health[260] = 0
        self.cell.scan()
        self.assertFalse(feedback()['valid'] or feedback()['releaseConfirmed'])

    def test_vacuum_out_b_uses_module_hysteresis_and_releases_at_minus_5_kpa(self):
        festo = self.cell.g['GVL_Festo']
        self.cell.connect_festo_scanner()
        for index in range(1, 6):
            cfg = festo['VacuumFeedbackCfg'][index]
            self.assertTrue(cfg['useOutB'])
            self.assertEqual(cfg['releaseThreshold'], -500)
            cfg['verified'] = True
        def pressure_sample(index, pressure, status, quality):
            start = 13 + 4 * (index - 1)
            raw_value = pressure & 0xFFFF
            festo['EipInBytes'].update({start: raw_value & 0xFF, start + 1: raw_value >> 8,
                                      start + 2: status, start + 3: quality})
        def feedback(index):
            return self.cell.main.v['inp']['robot_Plant']['vacuum'][index]
        for index in range(1, 6):
            pressure_sample(index, -3500, 0x02, 75)
        self.cell.scan()
        for index in range(1, 6):
            self.assertTrue(feedback(index)['valid'] and feedback(index)['ok'])
            self.assertFalse(feedback(index)['releaseConfirmed'])
        pressure_sample(1, -2900, 0, 50)
        pressure_sample(2, -501, 0, 33)
        pressure_sample(3, -500, 0, 0)
        pressure_sample(4, 0, 0x02, 0)
        pressure_sample(5, -6000, 0x0A, 100)
        self.cell.scan()
        self.assertTrue(feedback(1)['valid']);self.assertFalse(feedback(1)['ok'])
        self.assertFalse(feedback(2)['releaseConfirmed'])
        self.assertTrue(feedback(3)['releaseConfirmed'])
        self.assertFalse(feedback(4)['releaseConfirmed'])
        self.assertFalse(feedback(5)['valid'] or feedback(5)['ok'])
        self.cell.eip_health[260] = 0
        self.cell.scan()
        self.assertFalse(any(feedback(i)['valid'] or feedback(i)['ok'] or feedback(i)['releaseConfirmed'] for i in range(1, 6)))

    def test_oi_fault_is_never_used_as_lock_confirmation(self):
        station = self.cell.g['GVL_Station']
        raw = self.cell.g['GVL_IO_RAW']['di']
        shared = self.cell.g['GVL_HMI']
        controller = self.cell.main.v['station']
        station['LocalIoHealthy'] = True
        self.robot['stationIoBound'] = True
        raw.update(ind_robot_cell_doors_closed=True, doorDeviceStatusValid=True)
        for fault in (False, True):
            raw['ind_robot_cell_door_fault'] = fault
            self.cell.scan()
            self.assertTrue(shared['vijeo']['valid']['ind_LCK1_X5_4'])
            self.assertEqual(shared['vijeo']['value']['ind_LCK1_X5_4'], fault)
            self.assertFalse(controller.v['Outp']['hmi_hmiIo']['valid']['ind_robot_cell_doors_locked'])
            self.assertFalse(controller.v['fbSafetyDoor'].v['Sts']['ReadyToRun'])
        self.assertIn('OI', shared['hmiV2']['permit']['recoveryConfirm']['sReason'])

    def test_mcm_input_controls_readiness_without_synthesizing_ol(self):
        raw = self.cell.g['GVL_IO_RAW']['di']
        self.cell.g['GVL_Station']['LocalIoHealthy'] = True
        self.robot['stationIoBound'] = True
        controller = self.cell.main.v['station']
        raw.update(ind_mcm_ready=True, ind_robot_cell_doors_closed=True)
        self.cell.scan()
        self.assertTrue(self.robot['Plant']['safetyValid'] and self.robot['Plant']['safetyOK'])
        self.assertTrue(controller.v['xSafetyOK'])
        self.assertFalse(controller.v['Outp']['hmi_hmiIo']['valid']['ind_robot_cell_doors_locked'])
        self.assertFalse(controller.v['Outp']['io_dout']['ctrl_open_robot_cell_doors_lock'])
        for name, available in (('ind_mcm_ready', False), ('ind_robot_cell_doors_closed', False),
                                ('ind_robot_cell_door_fault', True)):
            previous = raw[name]
            raw[name] = available
            self.cell.scan()
            self.assertTrue(self.robot['Plant']['safetyValid'])
            self.assertFalse(controller.v['xSafetyOK'] or controller.v['plantNow']['safetyOK'])
            self.assertTrue(controller.v['Outp']['station_Alarms']['entries'][12]['active'])
            raw[name] = previous

    def test_festo_diagnostics_validate_module_numbers_and_expire(self):
        self.cell.connect_festo_scanner()
        festo = self.cell.g['GVL_Station']['Inputs']
        diag = self.cell.g['PRG_IO_Read'].v['festoDiag']
        exchange = diag.v['exchange'].v
        self.assertTrue(festo['moduleHealthy'][10])
        self.assertEqual((exchange['i_byService'], exchange['i_dwClass'],
                          exchange['i_dwInstance'], exchange['i_dwAttribute']), (14, 4, 129, 3))
        exchange['q_wDataSize'] += 1
        self.cell.wait_festo_poll()
        self.assertTrue(festo['gatewayHealthy'])
        self.assertFalse(diag.v['Valid'])
        self.assertFalse(festo['moduleHealthy'][10])

        self.cell.connect_festo_scanner()
        self.assertTrue(diag.v['Valid'])
        exchange['replyAvailable'] = False
        for _ in range(110):
            self.cell.scan()
        self.assertFalse(diag.v['Valid'])
        self.assertFalse(festo['moduleHealthy'][10])

    def test_wired_output_addresses_are_unique_and_leave_sto_out(self):
        import re

        source = self.cell.r.root / 'MachineExpert/GVLs/ST_GVL_IO_DO_RAW.st'
        pairs = re.findall(r'(\w+)\s+AT\s+(%QX\d+\.\d+)\s*:', source.read_text(encoding='utf-8'))
        addresses = dict(pairs)
        self.assertEqual(len(pairs), len(set(addresses.values())))
        self.assertNotIn('%QX7.1', addresses.values())
        self.assertNotIn('%QX7.5', addresses.values())
        self.assertNotIn('%QX7.7', addresses.values())
        for name, address in (
            ('ctrl_turn_on_elevator_conveyor_out', '%QX1.0'),
            ('ctrl_turn_on_elevator_conveyor_in', '%QX1.1'),
            ('ctrl_set_elevator_maintenance_mode', '%QX6.0'),
            ('ctrl_turn_on_buzzer', '%QX7.6'),
        ):
            with self.subTest(name=name):
                self.assertEqual(addresses[name], address)
                commands = self.cell.g['GVL_IO']['dout']
                commands[name] = True
                self.cell.g['PRG_IO_Write'].run()
                raw = self.cell.g['GVL_IO_RAW']['dout']
                self.assertEqual({n for n, value in raw.items() if value}, {name})
                commands[name] = False
        self.assertEqual(addresses['ctrl_e67_imm_mould_area_free'], '%QX4.0')
        self.assertEqual(addresses['ctrl_e67_imm_enable_mould_closure'], '%QX4.1')

    def test_space_outputs_require_verified_mapping_and_live_io(self):
        g=self.cell.g
        flags=g['GVL_Robot']
        flags['ScannerHealthy']=True
        flags['ImageFresh']=True
        flags['Sts']['session']=True
        imm=flags['Sts']['imm']
        raw=g['GVL_IO_RAW']['dout']
        signals=(('mouldAreaFree','ctrl_e67_imm_mould_area_free'),
                 ('mouldClose','ctrl_e67_imm_enable_mould_closure'),
                 ('mouldFullOpen','ctrl_e67_imm_enable_full_mould_opening'),
                 ('standaloneAllowed','ctrl_e67_imm_robot_operation_mode'),
                 ('ejectorBack','ctrl_e67_imm_enable_ejector_back'),
                 ('ejectorForward','ctrl_e67_imm_enable_ejector_forward'),
                 ('mouldEntryPermit','ctrl_robot_mould_entry_permit'))
        g['GVL_Station']['LocalIoHealthy']=True
        for flag,name in signals:
            imm[flag]=True
            flags['immOutputsVerified']=False;g['PRG_IO_Write'].run()
            self.assertFalse(raw[name])
            flags['immOutputsVerified']=True;g['PRG_IO_Write'].run()
            self.assertEqual({key for _,key in signals if raw[key]}, {name})
            self.assertEqual(flags['EipOutWords'][36], int(flag == 'mouldEntryPermit'))
            imm[flag]=False
        imm['mouldClose']=True
        g['GVL_Station']['LocalIoHealthy']=False;g['PRG_IO_Write'].run()
        self.assertFalse(any(raw[name] for _,name in signals))

    def test_space_bits_use_only_their_assigned_word_and_clear_on_link_loss(self):
        g=self.cell.g
        robot=self.robot
        raw=g['GVL_IO_RAW']['di']
        g['GVL_Station']['LocalIoHealthy']=True
        robot['immOutputsVerified']=True
        robot['Sts']['imm']['mouldEntryPermit']=True
        for health, fresh, session in ((True, True, True), (False, True, True),
                                       (True, False, True), (True, True, False)):
            with self.subTest(health=health, fresh=fresh, session=session):
                self.cell.connect_robot_scanner()
                self.cell.eip_health[258] = int(health)
                if not fresh:
                    for _ in range(11):
                        g['PRG_IO_Read'].run()
                robot['Sts']['session']=session
                robot['Sts']['imm']['mouldEntryPermit']=True
                robot['EipInWords'][32]=0xFFFE
                g['PRG_IO_Read'].run()
                self.assertFalse(raw['ind_robot_mould_space_clear'])
                robot['EipInWords'][32]=0xFFFF
                g['PRG_IO_Read'].run()
                self.assertEqual(raw['ind_robot_mould_space_clear'], health and fresh)
                g['PRG_IO_Write'].run()
                self.assertEqual(robot['EipOutWords'][36], int(health and fresh and session))
                self.assertEqual([robot['EipOutWords'][word] for word in (37, 38, 39)], [0, 0, 0])

    def test_reconnected_scanner_waits_for_a_new_heartbeat(self):
        self.cell.connect_robot_scanner()
        self.assertTrue(self.robot['ImageFresh'])
        self.cell.eip_health[258] = 0
        self.cell.scan()
        self.assertFalse(self.robot['ImageFresh'])
        self.cell.eip_health[258] = 1
        self.cell.scan()
        self.assertTrue(self.robot['ScannerHealthy'])
        self.assertFalse(self.robot['ImageFresh'])
        self.robot['EipInWords'][5] += 1
        self.cell.scan()
        self.assertTrue(self.robot['ImageFresh'])

    def test_festo_output_bits_have_independent_owners_and_clear_reserves(self):
        coil_order = (
            (0, 8, 2), (0, 10, 3), (0, 12, 4), (0, 14, 1), (1, 0, 5),
            (1, 2, 9), (1, 4, 10), (1, 8, 6), (1, 10, 8), (1, 12, 7),
        )
        commands = self.cell.g['GVL_Station']['Coils']
        storage = self.robot['storageOut']
        bindings = [(word, bit + index, commands[coil], key)
                    for word, bit, coil in coil_order
                    for index, key in enumerate(('work', 'home'))]
        bindings += [(0, index, storage, name) for index, name in enumerate(
            ('Q_V401Work', 'Q_V401Home', 'Q_V402Work', 'Q_V402Home'))]
        for i in range(1, 6):
            bindings += [(2, 2 * (i - 1) + bit, self.robot['Sts']['cylinders'][i], key)
                         for bit, key in enumerate(('work', 'home'))]
            bindings += [(i + 2, bit, self.robot['Sts']['vacuum'][i], key)
                         for bit, key in enumerate(('hold', 'blow'))]
        self.assertEqual(len(bindings), 44)
        actual = self.cell.g['GVL_Festo']['EipOutWords']
        for word, bit, owner, key in bindings:
            with self.subTest(word=word, bit=bit):
                actual.update({i: 0xFFFF for i in range(8)})
                owner[key] = True
                self.cell.g['PRG_IO_Write'].run()
                self.assertEqual(list(actual.values()), [1 << bit if i == word else 0 for i in range(8)])
                owner[key] = False

    def test_output_uses_current_encoded_frame_and_clears_stale_reserves(self):
        import json
        import struct
        from check_plc_robot import ROOT
        from build_plc_robot import field
        signals = json.loads((ROOT / 'fanuc-robot/COMM/mapping.json').read_text(encoding='utf-8'))['signals']
        self.robot['EipInWords'].update({index: 0xA55A for index in range(40)})
        self.robot['RawIn'].update({index: 0x5A for index in range(80)})
        for number, value in enumerate([0, 1, 32768, 65535, 0]):
            with self.subTest(value=value, frame=number):
                tx = self.cell.r.value('ST_RobotTxV2')
                for index, row in enumerate(signals):
                    if row['id'].startswith('p2r.'):
                        tx[field(row['id'])] = bool((index + number) % 2) if row['type'] == 'BOOL' else value
                self.robot['Tx'] = tx
                self.robot['EipOutWords'].update({index: 0xDEAD for index in range(40)})
                self.cell.g['PRG_IO_Write'].run()
                packet = bytes(self.robot['RawOut'][index] for index in range(80))
                self.assertEqual(tuple(self.robot['EipOutWords'][index] for index in range(40)),
                                 struct.unpack('<40H', packet))
                self.assertEqual(self.robot['EipOutWords'][8], value)
                self.assertEqual(self.robot['EipOutWords'][9], value)
                self.assertTrue(all(self.robot['EipOutWords'][index] == 0 for index in range(36, 40)))
                self.assertTrue(all(value == 0xA55A for value in self.robot['EipInWords'].values()))
                self.assertTrue(all(value == 0x5A for value in self.robot['RawIn'].values()))

if __name__=='__main__':unittest.main(verbosity=2)
