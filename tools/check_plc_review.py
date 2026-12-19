"""Review regressions: actual ST/LS; no device access or hardware approval."""
import copy
import unittest
from check_plc_robot import coil_reactions, runtime, plant, config


class DeviceReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.r=runtime()

    def test_manual_frame_timeout_with_live_panel_heartbeat(self):
        from plc_station_main import MainCell

        cell = MainCell()
        plc = cell.g['GVL_Robot']
        plc['Cfg'].update(hmiTimeout=300, manualHoldTimeout=50)
        exchange = cell.g['GVL_HMI']
        panel = exchange['hmiV2']['link']
        panel['uiActivePanel'] = 112
        reader = cell.main.v['vijeoRead']
        hmi = cell.r.value('ST_RobotHmiV2')
        control = cell.r.instance('FB_StationManual')
        interlocks = cell.r.value('ST_StationManualIn')
        interlocks.update(manual=True, safe=True, idle=True, panel=112)
        interlocks['allowPositive'][12] = True

        def scan(sequence, buttons):
            panel['uiHmiHeartbeat'] += 1
            exchange['diManualFrame'] = (sequence << 23) | (2 << 20) | buttons
            reader.run(Hmi=hmi)
            interlocks['frameValid'] = hmi['manualFrameValid']
            control.run(Cmd=hmi['stationManual'], Inp=interlocks)
            return control.v['Sts']['positive'][12]

        self.assertFalse(scan(1, 0))
        self.assertTrue(scan(2, 1 << 8))
        for _ in range(10):
            active = scan(2, 1 << 8)
        self.assertFalse(active)
        self.assertFalse(hmi['manualFrameValid'])
        self.assertFalse(scan(3, 1 << 8))
        self.assertFalse(scan(4, 0))
        self.assertTrue(scan(5, 1 << 8))
        self.assertFalse(scan(5, 0))  # Zmiana danych bez nowego znacznika.
        self.assertFalse(hmi['manualFrameValid'])

    def test_alarm_panel_reset_has_own_neutral_frame_and_no_manual_selection(self):
        from plc_station_main import MainCell

        cell = MainCell()
        cell.g['GVL_Robot']['Cfg'].update(hmiTimeout=300, manualHoldTimeout=100)
        reader = cell.main.v['vijeoRead']
        hmi = cell.r.value('ST_RobotHmiV2')
        sequence = 0

        def scan(panel, buttons, valid=True, reset=False, manual=False):
            nonlocal sequence
            sequence += 1
            cell.publish_manual_frame(panel, 7, buttons, sequence)
            reader.run(Hmi=hmi)
            self.assertEqual(hmi['manualFrameValid'], valid)
            self.assertEqual(hmi['manualReset'], reset)
            self.assertEqual(hmi['manualSelect'], manual)
            self.assertEqual(hmi['setupApply'], 0)
            self.assertEqual(hmi['setupReload'], 0)

        scan(3, 22, valid=False)  # Bez neutralnej próbki Alarmów żądanie nie jest przyjęte.
        scan(3, 20)
        scan(3, 22, reset=True)
        scan(3, 22)
        scan(3, 21, valid=False)  # Wybór Manual jest niedostępny na Alarmach.
        scan(3, 23, valid=False)
        scan(3, 22, valid=False)
        scan(3, 0, valid=False)  # Neutralna ramka HOME nie uzbraja Alarmów.
        scan(1, 20, valid=False)
        scan(3, 20)
        scan(1, 2, valid=False)  # Po zmianie ekranu wymagana nowa neutralna próbka.
        scan(1, 0)
        scan(1, 2, reset=True)
        scan(1, 0)
        scan(1, 1, manual=True)

    def test_actuator_reaction_is_local_and_preserves_accepted_loss(self):
        r = self.r
        coils = r.instance('FB_StationCoils')
        commands = coils.v['Cmd']
        reactions = coils.v['Reaction']
        reactions[7]['configured'] = True
        reactions[7]['onLoss']['home'] = True
        reactions[7]['onRelease']['home'] = True
        commands[7]['work'] = True
        commands[8]['work'] = True
        for index in (7, 8):
            coils.v['ReactionReady'][index] = index == 7
            coils.v['CommandValid'][index] = True
            coils.v['ChangeAllowed'][index] = True
            coils.v['ManualActive'][index] = True
        coils.run(Manual=True, NewPermit=True)
        self.assertTrue(coils.v['Applied'][7]['work'])
        self.assertFalse(coils.v['Applied'][8]['work'])
        reactions[7]['configured'] = False
        coils.v['ReactionReady'][7] = False
        coils.run(Critical=True)
        self.assertTrue(coils.v['Applied'][7]['home'])
        self.assertFalse(coils.v['Applied'][7]['work'])

    def test_local_actuators_use_the_same_gate_without_production_session(self):
        from plc_station_cosim import StationCell

        cell = StationCell(bootstrap=False)
        cell.cfg['station_ActuatorReaction'][10]['configured'] = False
        cell.c['stationParameters'][3]['verified'] = False
        cell.inp['robot_Plant']['retentionVerified'] = False
        for index in (1, 7):
            cell.cfg['station_ActuatorReaction'][index]['configured'] = True
        cell.hmi.update(manualFrameValid=True)
        cell.inp['robot_Rx'].update(link_version=2, production_home=True, production_loadKnown=True)
        for channel in (5, 12):
            cell.inp['station_ManualInterlocks']['allowPositive'][channel] = True

        def scan():
            cell.inputs()
            cell.inp['robot_Rx']['link_heartbeat'] += 1
            cell.controller.run(Cfg=cell.cfg, Inp=cell.inp, Context=cell.c, Proposal=cell.proposal, Hmi=cell.hmi)

        for _ in range(12):
            scan()
        cell.hmi['manualSelect'] = True
        scan()
        cell.hmi['manualSelect'] = False
        out = cell.controller.v['Outp']
        self.assertTrue(out['robot_Sts']['order']['manual'])
        self.assertFalse(out['robot_Sts']['session'])
        self.assertFalse(cell.hmi['link']['xArmed'])
        for panel, channel, coil in ((111, 5, 1), (112, 12, 7)):
            cell.hmi['link']['uiActivePanel'] = panel
            scan()
            cell.hmi['stationManual']['positive'][channel] = True
            scan()
            self.assertTrue(out['station_Coils'][coil]['work'])
            cell.hmi['stationManual']['positive'][channel] = False
            scan()
            self.assertFalse(out['station_Coils'][coil]['work'])

    def test_manual_belt_interlock_return_requires_release(self):
        r=self.r; f=r.instance('FB_StationManual')
        cmd=r.value('ST_StationManualCmd'); inp=r.value('ST_StationManualIn')
        inp.update(frameValid=True,manual=True,safe=True,idle=True,panel=111)
        inp['allowPositive'][1]=True
        f.run(Cmd=cmd,Inp=inp)
        cmd['positive'][1]=True; f.run(Cmd=cmd,Inp=inp)
        self.assertTrue(f.v['Sts']['positive'][1])
        inp['allowPositive'][1]=False; f.run(Cmd=cmd,Inp=inp)
        inp['allowPositive'][1]=True; f.run(Cmd=cmd,Inp=inp)
        self.assertFalse(f.v['Sts']['positive'][1])
        cmd['positive'][1]=False; f.run(Cmd=cmd,Inp=inp)
        cmd['positive'][1]=True; f.run(Cmd=cmd,Inp=inp)
        self.assertTrue(f.v['Sts']['positive'][1])

    def test_latched_cylinder_checks_direction_after_request_release(self):
        r=self.r; p=plant(r); f=r.instance('FB_RobotGripper')
        home={i:False for i in range(1,6)}; work=dict(home); work[1]=True
        a=dict(Cfg=config(r)['gripper'],Session=True,Permit=True,CylHome=home,CylWork=work,
               CylIn=p['cylinders'],VacIn=p['vacuum'])
        f.run(**a); self.assertTrue(f.v['Cyl'][1]['work'])
        work[1]=False; f.run(**a); self.assertTrue(f.v['Cyl'][1]['work'])
        p['cylinders'][1]['workAllowed']=False; f.run(**a)
        self.assertFalse(f.v['Cyl'][1]['work']); self.assertFalse(f.v['Cyl'][1]['acceptedWork'])

    def test_manual_gripper_coils_release_on_button_release(self):
        r=self.r; p=plant(r); f=r.instance('FB_RobotGripper')
        home={i:False for i in range(1,6)}; work=dict(home); work[1]=True
        a=dict(Cfg=config(r)['gripper'],Session=True,Permit=True,CylHome=home,CylWork=work,
               CylIn=p['cylinders'],VacIn=p['vacuum'],ManualCylinderRequest=True)
        f.run(**a); self.assertTrue(f.v['Cyl'][1]['work'])
        work[1]=False; f.run(**a)
        self.assertFalse(f.v['Cyl'][1]['home'] or f.v['Cyl'][1]['work'] or f.v['Cyl'][1]['busy'])
        f.run(**a); self.assertFalse(f.v['Cyl'][1]['work'])
        work[1]=True; f.run(**{**a,'ManualCylinderRequest':False})
        work[1]=False; f.run(**a)
        self.assertTrue(f.v['Cyl'][1]['work'])

    def test_storage_permission_loss_keeps_reservation_but_removes_open_command(self):
        r=self.r; p=plant(r); f=r.instance('FB_Storage')
        cfg=r.value('ST_StorageCfg'); cfg.update(tStable=10,tM8Timeout=1000)
        cmd=r.value('ST_StorageCmd'); cmd.update(Enable=True,RobotAccessReq=True,RobotAccessPermit=True,RobotReserved=True)
        inp=r.value('ST_StorageIn'); inp.update(RobotSideOpeningPermission=True)
        inp['Left']=p['cylinders'][1]; inp['Right']=p['cylinders'][2]
        f.run(Cfg=cfg,Cmd=cmd,Inp=inp); self.assertTrue(f.v['Outp']['Q_V401Home'])
        inp['RobotSideOpeningPermission']=False
        f.run(Cfg=cfg,Cmd=cmd,Inp=inp)
        self.assertFalse(f.v['Outp']['Q_V401Home']); self.assertFalse(f.v['Sts']['RobotAccessGranted'])
        self.assertTrue(f.v['Sts']['RobotAccessActive'])

    def test_fault_reason_remains_after_timeout_and_idle_is_not_fault(self):
        r=self.r; p=plant(r); f=r.instance('FB_RobotGripper')
        work={i:False for i in range(1,6)}; work[1]=True
        cfg=config(r)['gripper']; cfg['motionTimeout']=20
        a=dict(Cfg=cfg,Session=True,Permit=True,CylWork=work,CylIn=p['cylinders'],VacIn=p['vacuum'])
        for _ in range(5): f.run(**a)
        self.assertTrue(f.v['Cyl'][1]['fault']); self.assertEqual(f.v['Cyl'][1]['faultCode'],60)
        f.run(**{**a,'Permit':False})
        self.assertEqual(f.v['Cyl'][1]['reason'],60)
        idle=r.instance('FB_RobotGripper'); idle.run(**{**a,'Permit':False})
        self.assertFalse(idle.v['Cyl'][1]['fault']); self.assertFalse(idle.v['Vac'][1]['fault'])

    def test_manual_first_press_after_idle_and_release_after_stale_hold(self):
        f = self.r.instance('FB_RobotManual')
        cmd = self.r.value('ST_RobotManual')
        feedback = plant(self.r)

        def scan(held, valid=True):
            cmd['cylWork'][1] = held
            f.run(Cmd=cmd, Permit=True, ActivePanel=115, FrameValid=valid,
                  CylIn=feedback['cylinders'], VacIn=feedback['vacuum'])
            return f.v['CylWork'][1]

        for _ in range(10):
            self.assertFalse(scan(False))
        self.assertTrue(scan(True))
        self.assertFalse(scan(True, valid=False))
        self.assertFalse(scan(True))
        self.assertFalse(scan(False))
        self.assertTrue(scan(True))

    def test_local_timeout_reaches_final_coil_without_global_critical(self):
        r=self.r; stopper=r.instance('FB_StopperPair'); coils=r.instance('FB_StationCoils')
        cfg=r.value('ST_StopperPairCfg'); cfg.update(requireValid=True,requireApplied=True,tStable=10,tTimeout=20)
        inp=r.value('ST_StopperPairIn'); inp.update(valid=True,commandApplied=True)
        cmd={i:r.value('ST_StationCoil') for i in range(1,11)}; loss=copy.deepcopy(cmd)
        local=copy.deepcopy(cmd); valid={i:True for i in cmd}; fault={i:False for i in cmd}
        for _ in range(5):
            stopper.run(Cfg=cfg,Enable=True,HoldUp=True,Inp=inp)
            cmd[1].update(home=stopper.v['Outp']['Q_Bwd'],work=stopper.v['Outp']['Q_Fwd'])
            valid[1]=not stopper.v['Diag']['Fault']; fault[1]=not valid[1]
            coils.run(**coil_reactions(r, loss=loss, fault=local, NewPermit=True, CommandValid=valid, Cmd=cmd, LocalFault=fault))
        self.assertTrue(stopper.v['Diag']['Fault']); self.assertFalse(coils.v['Applied'][1]['work'])
        self.assertFalse(coils.v['Fault'])


class ControllerReviewTests(unittest.TestCase):
    def cell(self):
        from plc_station_cosim import StationCell
        return StationCell(2)

    def test_pendant_macros_toggle_axis_and_apply_parts_vacuum_as_group(self):
        from check_fanuc_tray import COMMON

        c = self.cell()
        c.command('modeManual')
        c.command('robotDisable')
        c.c['orderActive'] = False
        c.inp['robot_Plant']['manualGripperHandover'] = True
        robot = c.native
        robot.v.tasks[robot.main] = None
        robot.v.memory[COMMON['owner']] = 0
        robot.set(robot.b, 'selected', False)
        robot.set(robot.c, 'productionRequired', False)
        robot.set(robot.app, 'r2p.production.loadKnown', True)
        robot.set(robot.native, 'taskRunning', False)
        robot.set(robot.native, 'autoMode', False)
        robot.set(robot.native, 't1Mode', True)
        robot.set(robot.native, 'tpEnabled', True)

        def press(name):
            c.until(lambda: c.controller.v['Outp']['robot_Tx']['production_blockCode'] == 610, limit=30)
            robot.v.start_task(name)
            holds = []
            for _ in range(10):
                waiting = robot.v.resume_task(name)
                c.scan()
                holds.append(vacuum_holds())
                if not waiting:
                    return holds
            self.fail(f'{name} did not complete')

        def vacuum_holds():
            return [c.controller.v['Outp']['robot_Tx'][f'vac_{i}_holdApplied'] for i in range(1, 6)]

        axis = c.inp['robot_Plant']['cylinders'][1]
        press('MC_AXIS7')
        self.assertTrue(axis['atWork'])
        press('MC_AXIS7')
        self.assertTrue(axis['atHome'])

        vacuum = c.inp['robot_Plant']['vacuum']
        vacuum[3]['onAllowed'] = False
        self.assertTrue(all(hold == [False] * 5 for hold in press('MC_VAC4')))
        vacuum[3]['onAllowed'] = True
        off = [False] * 5
        on = [True] * 4 + [False]
        holds = press('MC_VAC4')
        self.assertTrue(all(hold in (off, on) for hold in holds))
        self.assertEqual(holds[-1], on)
        vacuum[2]['offAllowed'] = False
        self.assertTrue(all(hold == on for hold in press('MC_VAC4')))
        vacuum[2]['offAllowed'] = True
        holds = press('MC_VAC4')
        self.assertTrue(all(hold in (off, on) for hold in holds))
        self.assertEqual(holds[-1], off)

        # Cofniecie przekazania pomiedzy wcisnieciem i dotarciem zadania do PLC.
        c.until(lambda: c.controller.v['Outp']['robot_Tx']['production_blockCode'] == 610, limit=30)
        robot.v.start_task('MC_VAC4')
        self.assertTrue(robot.v.resume_task('MC_VAC4'))
        c.inp['robot_Plant']['manualGripperHandover'] = False
        c.scan()
        c.scan()
        c.inp['robot_Plant']['manualGripperHandover'] = True
        c.scan()
        self.assertEqual(c.controller.v['Outp']['robot_Tx']['production_blockCode'], 619)
        self.assertFalse(robot.v.resume_task('MC_VAC4'))
        c.scan()
        self.assertEqual(vacuum_holds(), off)

    def test_invalid_loss_policy_never_applies_two_coils_and_retains_last_valid_policy(self):
        c=self.cell(); c.inp['robot_Plant']['cylinders'][1].update(lossHome=True,lossWork=False)
        c.scan()
        c.inp['robot_Plant']['cylinders'][1]['lossWork']=True
        c.inp['robot_Plant']['critical']=True; c.scan()
        coil=c.controller.v['Outp']['robot_Sts']['cylinders'][1]
        self.assertTrue(coil['home']); self.assertFalse(coil['work'])
        self.assertTrue(c.controller.v['Outp']['robot_Tx']['production_criticalBlock'])

    def test_unrelated_manual_coil_profile_does_not_stop_belt(self):
        c=self.cell(); c.command('modeManual')
        c.hmi['link']['uiActivePanel']=111; cmd=c.hmi['stationManual']

        c.inp['station_ManualInterlocks']['allowPositive'][1]=True; c.scan()
        cmd['positive'][1]=True
        for _ in range(4): c.scan()
        self.assertTrue(c.controller.v['Outp']['io_dout']['ctrl_turn_on_top_conveyor'])
        c.cfg['station_ActuatorReaction'][10]['onLoss'].update(home=True,work=True)

        c.scan(); out=c.controller.v['Outp']
        self.assertTrue(out['io_dout']['ctrl_turn_on_top_conveyor'])
        self.assertTrue(out['robot_Tx']['production_criticalBlock'])

    def test_manual_elevator_axis_and_belt_cannot_start_across_scan_boundary(self):
        for simultaneous in (False,True):
            with self.subTest(simultaneous=simultaneous):
                c=self.cell(); c.command('modeManual'); c.hmi['link']['uiActivePanel']=112
                cmd=c.hmi['stationManual']
                c.inp['station_ManualInterlocks']['allowPositive'][2]=True
                c.inp['station_ManualInterlocks']['allowNegative'][4]=True; c.scan()
                cmd['positive'][2]=True
                if simultaneous: cmd['negative'][4]=True

                c.scan()
                cmd['negative'][4]=True
                for _ in range(4):

                    c.scan()
                    out=c.controller.v['Outp']
                    belt=out['io_dout']['ctrl_turn_on_elevator_conveyor_in']
                    axis=out['drive']['forward'] or out['drive']['reverse']
                    self.assertFalse(belt and axis)
                self.assertFalse(c.controller.v['manual'].v['Sts']['active'])

    def test_recovery_rebases_discarded_material_event_without_reusing_id(self):
        c=self.cell(); v=c.controller.v
        c.c['station'].update(nextMaterialEventId=1,lastMaterialEventId=0)
        v['material'].v['Sts'].update(known=False,fault=True,lastEventId=0)
        v['reconcileRequired']=True; c.scan()
        c.proposal.update(copy.deepcopy(c.c)); c.proposal['occupancyKnown']=True
        c.proposal['occupied']={i:c.positions[i] is not None for i in range(1,8)}
        c.proposal['elevatorLoadPresent']=False; c.command('recoveryConfirm'); c.scan()
        self.assertTrue(v['material'].v['Sts']['known'])
        c.positions[1]={'trays':4}
        for _ in range(3): c.scan()
        self.assertTrue(v['material'].v['Sts']['known']); self.assertFalse(v['material'].v['Sts']['fault'])
        self.assertTrue(v['material'].v['Sts']['occupied'][1])
        self.assertGreater(c.c['station']['nextMaterialEventId'],1)

    def test_quantity_apply_rejected_during_manual_gripper_motion(self):
        c=self.cell(); c.command('modeManual'); c.command('robotDisable'); c.c['orderActive']=False
        c.inp['robot_Plant']['manualGripperHandover']=True
        c.hmi['link']['uiActivePanel']=115
        original=c.inputs
        def inputs():
            original(); c.inp['robot_Plant']['cylinders'][1].update(atHome=False,atWork=False)

        c.inputs=inputs; c.scan(); c.hmi['manual']['cylWork'][1]=True; c.scan(); c.scan()
        self.assertTrue(c.controller.v['Outp']['robot_Sts']['cylinders'][1]['busy'])
        old=c.c['batchCount']; c.hmi['edit']['uiBatchCount']=9; c.reqid+=1
        req=c.hmi['cmd']['station5ParamApply']
        req.update(xReq=True,udiSessionId=c.hmi['link']['udiSessionId'],udiRequestId=c.reqid)
        c.until(lambda:c.hmi['rsp']['station5ParamApply']['xAck'],limit=40)
        self.assertEqual(c.hmi['rsp']['station5ParamApply']['uiResult'],2)
        self.assertEqual(c.c['batchCount'],old)

    def test_idle_gripper_is_not_ten_device_alarms(self):
        c=self.cell()
        for i in range(31,41): self.assertFalse(c.controller.v['alarmIn']['active'][i],i)

    def test_final_vacuum_applied_matches_wire_and_preserves_existing_hold(self):
        c = self.cell()
        c.command('modeManual')
        c.command('robotDisable')
        c.inp['robot_Plant']['manualGripperHandover'] = True
        c.hmi['link']['uiActivePanel'] = 115
        manual = c.hmi['manual']

        c.scan()
        for i in (1, 2):
            manual['vacValid'][i] = True
            manual['vacHold'][i] = i == 1

        c.scan()
        out = c.controller.v['Outp']
        self.assertTrue(out['robot_Tx']['vac_1_holdApplied'])
        self.assertFalse(out['robot_Tx']['vac_2_holdApplied'])
        for i in (1, 2):
            manual['vacHold'][i] = i == 2

        manual['blowReq'][1] = True
        c.cfg['station_AlarmCfg']['critical'][53] = True
        c.inp['station_AlarmInputs']['active'][53] = True
        for _ in range(4):
            c.scan()
            out = c.controller.v['Outp']
            self.assertTrue(out['robot_Tx']['production_criticalBlock'])
            for i in (1, 2):
                vacuum = out['robot_Sts']['vacuum'][i]
                self.assertEqual(vacuum['hold'], i == 1)
                self.assertEqual(out['robot_Tx'][f'vac_{i}_holdApplied'], i == 1)
                self.assertEqual(out['hmi_hmiIo']['value'][f'ctrl_turn_on_robot_gripper_vacuum_{i}'], i == 1)
                self.assertFalse(vacuum['blow'] or vacuum['accepted'] or vacuum['busy'])
                self.assertFalse(out['robot_Tx'][f'vac_{i}_blowAck'])
                self.assertEqual(out['robot_Tx'][f'vac_{i}_blowResult'], 0)

    def test_prg_main_decodes_signed_rfr_before_scaling(self):
        from plc_station_main import MainCell
        c=MainCell()
        for raw,expected in ((0,0.0),(50,5.0),(65535,-0.1),(65486,-5.0)):
            c.g['GVL_IO_RAW']['di']['ATV320_currentFrequency_RFR3202']=raw
            c.scan()
            self.assertAlmostEqual(c.main.v['driveAdapter'].v['Feedback']['actualHz'],expected)


class RetryAndArithmeticReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.r=runtime()

    def test_local_reset_does_not_restart_auto_coil_without_fresh_start(self):
        r=self.r; f=r.instance('FB_StationCoils')
        cmd={i:r.value('ST_StationCoil') for i in range(1,11)}
        loss=copy.deepcopy(cmd); local=copy.deepcopy(cmd)
        fault={i:False for i in cmd}; valid={i:True for i in cmd}
        cmd[1]['work']=True
        args=coil_reactions(r, loss=loss, fault=local, NewPermit=True, Cmd=cmd, CommandValid=valid, LocalFault=fault)
        f.run(**args); self.assertTrue(f.v['Applied'][1]['work'])
        fault[1]=True; f.run(**args)
        self.assertTrue(f.v['RestartRequired'][1]); self.assertFalse(f.v['Applied'][1]['work'])
        fault[1]=False
        for _ in range(3): f.run(**args)
        self.assertFalse(f.v['Applied'][1]['work']); self.assertFalse(f.v['Fault'])
        f.run(**args,RestartPulse=True)
        self.assertTrue(f.v['Applied'][1]['work']); self.assertFalse(f.v['RestartRequired'][1])

    def test_manual_timeout_requires_release_then_new_press(self):
        r=self.r; f=r.instance('FB_StationCoils')
        cmd={i:r.value('ST_StationCoil') for i in range(1,11)}
        loss=copy.deepcopy(cmd); local=copy.deepcopy(cmd); active={i:False for i in cmd}
        fault=copy.deepcopy(active); active[1]=True; cmd[1]['work']=True
        a=coil_reactions(r, loss=loss, fault=local, release=local, NewPermit=True, Manual=True, ManualActive=active, Cmd=cmd, LocalFault=fault)
        f.run(**a); fault[1]=True; f.run(**a); fault[1]=False; f.run(**a)
        self.assertFalse(f.v['Applied'][1]['work'])
        active[1]=False; f.run(**a); active[1]=True; f.run(**a)
        self.assertTrue(f.v['Applied'][1]['work']); self.assertFalse(f.v['Fault'])

    def test_scalar_assignments_and_real_conversion_follow_declared_boundaries(self):
        from plc_st_runtime import Ref, TypedValues, Parser
        values=TypedValues(dict(unsigned=0,signed=0),dict(unsigned='UINT',signed='INT'))
        Ref(values,'unsigned').set(65536); Ref(values,'signed').set(65535)
        self.assertEqual(values['unsigned'],0); self.assertEqual(values['signed'],-1)
        for number,expected in ((1.6,2),(2.5,2),(3.5,4)):
            expr=Parser('REAL_TO_UINT('+str(number)+')').expr()
            self.assertEqual(self.r.eval(expr,{}),expected)
        with self.assertRaises(ValueError): self.r.eval(Parser('REAL_TO_UINT(65536.0)').expr(),{})

    def test_impossible_cycle_components_cannot_hide_in_overflow(self):
        from check_plc_robot import context
        r=self.r; c=context(r)
        c['cycles'][1].update(occupied=True,id=1,quantity=7,good=4294967295,samples=1)
        f=r.instance('FB_RobotCycleLedger')
        f.run(Context=c,Session=True,StartValid=True,CyclesKnown=True,Quantity=7,StackId=10,Program_=2)
        self.assertTrue(f.v['Fault'])
        proposal=copy.deepcopy(c); cmd=r.value('ST_RobotCommands'); cmd['recover']=True
        rx=r.value('ST_RobotRxV2'); rx.update(production_home=True,production_loadKnown=True)
        recovery=r.instance('FB_RobotRecovery')
        recovery.run(Context=c,Proposal=proposal,Plant=plant(r),Rx=rx,Cmd=cmd,AtRecovery=True,Neutral=True)
        self.assertFalse(recovery.v['Approved'])

    def test_unverified_policy_blocks_auto_but_local_readiness_remains_per_channel(self):
        r=self.r; f=r.instance('FB_StationOutputPolicy'); cfg=r.value('ST_StationCfg')
        p=plant(r); storage=r.value('ST_StorageIn')
        storage['Left']=p['cylinders'][1]; storage['Right']=p['cylinders'][2]
        for reaction in cfg['station_ActuatorReaction'].values():
            reaction['configured']=False
        f.run(Cfg=cfg,Plant=p,Storage=storage); self.assertFalse(f.v['Ready'])
        for reaction in cfg['station_ActuatorReaction'].values():
            reaction['configured']=True
        f.run(Cfg=cfg,Plant=p,Storage=storage); self.assertTrue(f.v['Ready'])
        cfg['station_ActuatorReaction'][1]['onLoss'].update(home=True,work=True)
        f.run(Cfg=cfg,Plant=p,Storage=storage)
        self.assertFalse(f.v['Ready']); self.assertFalse(f.v['StationReady'][1])
        self.assertTrue(f.v['StationReady'][7])

class AdditionalControllerReviewTests(unittest.TestCase):
    def test_local_manual_without_imm_cycle_or_production_context(self):
        from plc_station_cosim import StationCell

        cell = StationCell(2, bootstrap=False)
        parameters = cell.c['stationParameters']
        cell.c = cell.r.value('ST_RobotContext')
        cell.c['stationParameters'] = parameters
        cell.positions = {i: None for i in range(1, 8)}
        cell.proposal = copy.deepcopy(cell.c)
        p = cell.inp['robot_Plant']
        p['imm'].update(cycleKnown=False, settled=False, startSignalValid=False,
                        mouldOpen=False, mouldClosed=False, withRobot=False)
        p['manualGripperHandover'] = True
        p['retentionVerified'] = False
        rx = cell.inp['robot_Rx']
        rx.update(link_version=2, production_home=True, production_loadKnown=False)

        def scan():
            rx['link_heartbeat'] += 1
            cell.controller.run(Cfg=cell.cfg, Inp=cell.inp, Context=cell.c, Proposal=cell.proposal, Hmi=cell.hmi)

        cell.inputs()
        cell.hmi['link']['uiActivePanel'] = 1
        p['loadsConfirmed'] = False
        for _ in range(12):
            scan()
        self.assertFalse(cell.hmi['permit']['modeManual']['xAllowed'])
        p['loadsConfirmed'] = True
        rx['production_running'] = True
        scan()
        self.assertFalse(cell.hmi['permit']['modeManual']['xAllowed'])
        rx['production_running'] = False
        rx['area_elevator_accessReq'] = True
        scan()
        self.assertFalse(cell.hmi['permit']['modeManual']['xAllowed'])
        rx['area_elevator_accessReq'] = False
        scan()
        self.assertTrue(cell.hmi['permit']['modeManual']['xAllowed'])
        cell.hmi['manualSelect'] = True
        scan()
        cell.hmi['manualSelect'] = False
        out = cell.controller.v['Outp']
        self.assertTrue(out['robot_Sts']['order']['manual'])
        self.assertFalse(out['robot_Sts']['session'])
        self.assertTrue(out['robot_Sts']['recoveryRequired'])
        self.assertFalse(out['robot_Tx']['imm_newCyclePermit'])
        self.assertFalse(out['robot_Tx']['production_newOperationPermit'])

        cell.hmi['link']['uiActivePanel'] = 111
        cell.inp['station_ManualInterlocks']['allowPositive'][1] = True
        scan()
        cell.hmi['stationManual']['positive'][1] = True
        for _ in range(3):
            scan()
        self.assertTrue(out['io_dout']['ctrl_turn_on_top_conveyor'])
        cell.cfg['station_AlarmCfg']['critical'][25] = True
        cell.cfg['station_AlarmCfg']['critical'][49] = False
        cell.inp['station_Inputs']['moduleHealthy'][9] = False
        scan()
        self.assertTrue(out['station_Alarms']['entries'][49]['active'])
        self.assertFalse(out['station_Alarms']['entries'][25]['active'])
        self.assertTrue(out['io_dout']['ctrl_turn_on_top_conveyor'])
        cell.inp['station_Inputs']['moduleHealthy'][9] = True
        cell.hmi['stationManual']['positive'][1] = False
        scan()
        self.assertFalse(out['io_dout']['ctrl_turn_on_top_conveyor'])

        cell.hmi['link']['uiActivePanel'] = 112
        cell.cfg['station_McmStatusCoversGuardLock'] = True
        cell.inp['io_di']['doorLockStatusValid'] = False
        cell.inp['station_ManualInterlocks']['allowNegative'][4] = True
        scan()
        cell.hmi['stationManual']['negative'][4] = True
        for _ in range(3):
            scan()
        self.assertTrue(out['drive']['forward'] or out['drive']['reverse'])
        cell.hmi['stationManual']['negative'][4] = False
        for _ in range(3):
            scan()
        self.assertFalse(out['drive']['forward'] or out['drive']['reverse'])

        cell.hmi['link']['uiActivePanel'] = 115
        scan()
        cell.hmi['manual']['vacValid'][1] = True
        cell.hmi['manual']['vacHold'][1] = True
        scan()
        self.assertTrue(out['robot_Tx']['vac_1_holdApplied'])
        cell.hmi['manual']['vacValid'][1] = False
        p['vacuum'][1]['valid'] = False
        scan()
        self.assertTrue(out['robot_Sts']['vacuum'][1]['fault'])
        self.assertTrue(out['robot_Tx']['vac_1_holdApplied'])
        self.assertFalse(cell.controller.v['robot'].v['protocolFault'])
        p['vacuum'][1]['valid'] = True
        cell.hmi['link']['uiActivePanel'] = 3
        cell.hmi['manualReset'] = True
        scan()
        cell.hmi['manualReset'] = False
        self.assertFalse(out['robot_Sts']['vacuum'][1]['fault'])
        self.assertTrue(out['robot_Tx']['vac_1_holdApplied'])
        cell.hmi['link']['uiActivePanel'] = 115
        scan()
        p['safetyOK'] = False
        cell.hmi['manual']['vacValid'][2] = True
        cell.hmi['manual']['vacHold'][2] = True
        scan()
        self.assertFalse(out['robot_Sts']['manualStandstill'])
        self.assertFalse(out['robot_Tx']['vac_2_holdApplied'])
        self.assertTrue(out['robot_Tx']['vac_1_holdApplied'])

    def test_setup_and_plc_reset_are_available_before_production_recovery(self):
        from plc_station_cosim import StationCell

        cell = StationCell(2, bootstrap=False)
        cell.inp['robot_Plant']['retentionVerified'] = False
        rx = cell.inp['robot_Rx']
        rx.update(link_version=2, production_home=True, production_loadKnown=True)

        def scan():
            cell.inputs()
            rx['link_heartbeat'] += 1
            cell.controller.run(Cfg=cell.cfg, Inp=cell.inp, Context=cell.c, Proposal=cell.proposal, Hmi=cell.hmi)

        for _ in range(12):
            scan()
        self.assertFalse(cell.hmi['link']['xArmed'])
        self.assertFalse(cell.controller.v['Outp']['robot_Sts']['session'])
        cell.hmi['link']['uiActivePanel'] = 1
        cell.hmi['manualReset'] = True
        scan()
        self.assertTrue(cell.controller.v['xResetAll'])
        cell.hmi['manualReset'] = False
        cell.hmi['link']['uiActivePanel'] = 121
        cell.hmi['setupReload'] = 1
        scan()
        cell.hmi['setupReload'] = 0
        self.assertTrue(cell.hmi['stationEdit'][1]['verified'])
        cell.hmi['stationEdit'][1]['sensorStableMs'] = 15
        cell.hmi['setupApply'] = 1
        scan()
        self.assertEqual(cell.hmi['setupResult'], 1)
        self.assertEqual(cell.c['stationParameters'][1]['sensorStableMs'], 15)

    def test_alarm_panel_reset_reaches_door_at_standstill_without_arm(self):
        from plc_station_cosim import StationCell

        cell = StationCell(2, bootstrap=False)
        cell.inp['robot_Plant']['retentionVerified'] = False
        rx = cell.inp['robot_Rx']
        rx.update(link_version=2, production_home=True, production_loadKnown=True)
        cell.hmi['link']['uiActivePanel'] = 3
        cell.inp['io_di']['doorDeviceOk'] = False
        state = cell.controller.v
        out = state['Outp']['io_dout']
        state['fbSafetyDoor'].v['Cfg']['tDeviceResetPulse'] = 30

        def scan(stopped=True):
            cell.inputs()
            cell.inp['station_Inputs']['beltsStopped'][2] = stopped
            rx['link_heartbeat'] += 1
            cell.controller.run(Cfg=cell.cfg, Inp=cell.inp, Context=cell.c, Proposal=cell.proposal, Hmi=cell.hmi)

        for _ in range(12):
            scan()
        self.assertFalse(cell.hmi['link']['xArmed'])
        self.assertTrue(cell.hmi['permit']['resetFaults']['xAllowed'])
        self.assertFalse(out['ctrl_reset_robot_cell_doors'])

        cell.hmi['manualReset'] = True
        scan(stopped=False)
        self.assertFalse(state['xResetAll'])
        cell.hmi['manualReset'] = False
        scan()
        self.assertFalse(out['ctrl_reset_robot_cell_doors'])

        cell.hmi['manualReset'] = True
        scan()
        self.assertTrue(state['xResetAll'])
        cell.hmi['manualReset'] = False
        scan(stopped=False)  # Utrata postoju przed obsługą klamki odrzuca impuls.
        self.assertFalse(out['ctrl_reset_robot_cell_doors'])
        scan()
        self.assertFalse(out['ctrl_reset_robot_cell_doors'])

        cell.hmi['manualReset'] = True
        scan()
        self.assertTrue(state['xResetAll'])
        self.assertFalse(out['ctrl_reset_robot_cell_doors'])
        cell.hmi['manualReset'] = False
        scan()
        self.assertTrue(out['ctrl_reset_robot_cell_doors'])
        self.assertFalse(state['xResetAll'])
        for _ in range(8):
            scan()
        self.assertFalse(out['ctrl_reset_robot_cell_doors'])
        self.assertFalse(state['fbSafetyDoor'].v['Sts']['ReadyToRun'])

    def test_manual_local_timeout_reaches_output_and_reset_needs_new_press(self):
        from plc_station_cosim import StationCell
        c=StationCell(2); c.command('modeManual')
        c.hmi['link']['uiActivePanel']=112; cmd=c.hmi['stationManual']

        c.inp['station_ManualInterlocks']['allowPositive'][10]=True
        c.c['stationParameters'][2]['actuatorTimeoutMs']=20
        original=c.inputs
        def inputs():
            original(); c.inp['station_Inputs']['v201'].update(IsExt=False,IsRet=False)

        c.inputs=inputs; c.scan(); cmd['positive'][10]=True
        for _ in range(6): c.scan()
        v=c.controller.v
        self.assertTrue(v['fbV201'].v['Diag']['Fault'])
        self.assertFalse(v['Outp']['station_V201Out']['work'])
        self.assertFalse(v['currentCritical'])
        c.command('resetFaults')
        self.assertFalse(v['Outp']['station_V201Out']['work'])
        c.hmi['link']['uiActivePanel']=112; c.scan()
        self.assertFalse(v['Outp']['station_V201Out']['work'])
        cmd['positive'][10]=False; c.scan(); cmd['positive'][10]=True; c.scan()
        self.assertTrue(v['Outp']['station_V201Out']['work'])
        self.assertFalse(v['currentCritical'])

    def test_station_parameters_also_reject_active_gripper(self):
        from plc_station_cosim import StationCell
        c=StationCell(2); c.command('modeManual'); c.command('robotDisable')
        c.inp['robot_Plant']['manualGripperHandover']=True
        c.hmi['link']['uiActivePanel']=115

        original=c.inputs
        def inputs():
            original(); c.inp['robot_Plant']['cylinders'][1].update(atHome=False,atWork=False)

        c.inputs=inputs; c.scan(); c.hmi['manual']['cylWork'][1]=True; c.scan(); c.scan()
        old=copy.deepcopy(c.c['stationParameters'][1])
        c.hmi['stationEdit'][1]=copy.deepcopy(old); c.hmi['stationEdit'][1]['sensorStableMs']=15
        c.hmi['stationEditRevision'][1]=c.c['stationParamRevision'][1]
        c.hmi['setupApply']=1; c.scan(); c.hmi['setupApply']=0
        self.assertEqual(c.hmi['setupResult'],30)
        self.assertEqual(c.c['stationParameters'][1],old)


if __name__=='__main__': unittest.main(verbosity=2)
