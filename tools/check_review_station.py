"""Regresje PLC i HMI w interpreterze ST. Wejścia sprzętowe pochodzą z modelu."""
import copy
import unittest

from plc_station_cosim import StationCell
from plc_station_main import MainCell


class PanelCell(MainCell):
    """PRG_Main z ramkami HMI, lokalnym IO i modelem skanera ATV320."""

    def __init__(self, ol=True):
        super().__init__()
        self.station = self.g['GVL_Station']
        self.hmi = self.g['GVL_HMI']
        self.io = self.g['GVL_IO_RAW']
        self.words = self.g['GVL_Robot']['EipInWords']
        self.state = self.main.v['station'].v
        self.g['GVL_Robot']['stationIoBound'] = True
        self.g['GVL_Robot']['Cfg'].update(hmiTimeout=60, manualHoldTimeout=60)
        self.g['GVL_Robot']['Plant']['retentionVerified'] = True
        self.station.update(StopPolarityVerified=True, StopHighWhenPressed=True, ElevatorCfgVerified=True,
                            ElevatorServiceMotionPermitted=True, ElevatorServiceMotionPermitValid=True)
        self.station['ElevatorCfg'].update(xFwdIsUp=True, rMaxSpeed_Hz=40, rStopSpeedThreshold_Hz=1,
                                          wStsMask_Fault=8, tVfdResetPulse=20)
        self.station['Inputs']['beltsStopped'].update({1: True, 2: True, 3: True})
        self.g['GVL_RobotRetain']['Context']['stationParameters'][2].update(
            verified=True, slowHz=5, sensorStableMs=10, moveTimeoutMs=1000, stopDelayMs=30, actuatorTimeoutMs=1000)
        self.io['di'].update(ind_mcm_ready=True, ind_robot_cell_doors_closed=True, ind_robot_cell_doors_locked=True,
                             doorDeviceStatusValid=True, doorLockStatusValid=ol)
        self.state['fbSafetyDoor'].v['Cfg'].update(tStable=10, tDeviceResetPulse=30)
        self.eip_health[257] = 1

    def frame(self, panel=112, group=2, buttons=0, repeat=1):
        for _ in range(repeat):
            self.words[5] += 1
            self.publish_manual_frame(panel, group, buttons, (self.hmi['diManualFrame'] >> 23) % 255 + 1)
            self.scan()


class MainReviewTests(unittest.TestCase):
    def test_gap05_blister_start_requires_separate_sequence_acceptance(self):
        c=MainCell()
        plc=c.g['GVL_Robot']
        plc['stationIoBound']=True
        plc['Plant']['cyclesConfirmed']=True
        ctx=c.g['GVL_RobotRetain']['Context']
        ctx.update(withRobot=True,program_=2)
        c.g['GVL_IO_RAW']['di']['ind_e67_imm_mould_open']=True
        c.scan()
        self.assertTrue(c.main.v['inp']['robot_Plant']['imm']['cycleKnown'])
        self.assertFalse(c.main.v['inp']['robot_Plant']['imm']['startSignalValid'])
        ctx['program_']=1
        c.scan()
        self.assertTrue(c.main.v['inp']['robot_Plant']['imm']['startSignalValid'])

    def test_gap05_detects_cycle_and_reject_only_after_verified_sequence(self):
        c = MainCell()
        plc = c.g['GVL_Robot']
        plc['stationIoBound'] = True
        plc['immOutputsVerified'] = True
        plc['Plant']['cyclesConfirmed'] = True
        ctx = c.g['GVL_RobotRetain']['Context']
        ctx['withRobot'] = True
        raw = c.g['GVL_IO_RAW']
        d = raw['di']
        d.update(ind_e67_imm_mould_open=True,ind_e67_imm_mould_closed=False,
                 ind_e67_imm_reject=True)
        def sample():
            c.scan()
            return copy.deepcopy(c.main.v['inp']['robot_Plant']['imm'])
        observed=sample()
        self.assertTrue(observed['cycleKnown'])
        self.assertFalse(observed['startConfirmed'] or observed['rejectResultValid'])
        raw['dout']['ctrl_e67_imm_enable_mould_closure']=True
        d.update(ind_e67_imm_mould_open=False,ind_e67_imm_mould_closed=True)
        observed=sample()
        self.assertTrue(observed['startConfirmed'] and observed['completionFullOpen'])
        self.assertFalse(observed['rejectResultValid'])
        observed=sample()
        self.assertFalse(observed['startConfirmed'])
        raw['dout']['ctrl_e67_imm_enable_full_mould_opening']=True
        d.update(ind_e67_imm_mould_open=True,ind_e67_imm_mould_closed=False)
        observed=sample()
        self.assertTrue(observed['rejectResultValid'] and observed['reject'])
        self.assertFalse(observed['completionFullOpen'])
        self.assertTrue(observed['mouldClosingBlocked'])
        d.update(ind_e67_imm_mould_open=False,ind_e67_imm_mould_closed=True)
        observed=sample()
        self.assertTrue(observed['startConfirmed'])
        self.assertFalse(observed['cycleKnown'])

        # An opening without the preceding KF203 must invalidate the sequence.
        c.main.v['immKnown'] = True
        c.main.v['immCycleActive'] = True
        raw['dout']['ctrl_e67_imm_enable_full_mould_opening'] = False
        d.update(ind_e67_imm_mould_open=True,ind_e67_imm_mould_closed=False)
        observed = sample()
        self.assertFalse(observed['cycleKnown'] or observed['rejectResultValid'])


    def test_manual_reply_once_per_press_including_wrap_and_rejection(self):
        c = PanelCell()
        c.main.v['vijeoPublish'].v['replyCounter'] = 32766
        c.publish_manual_frame(121, 7, 4, 254)
        c.scan()
        self.assertEqual(c.hmi['diManualReply'], 0)
        c.frame(121, 7, 6)  # Wczytaj, ostatni numer próbki i odpowiedzi
        reply = (32767 << 16) | (255 << 8) | 1
        self.assertEqual(c.hmi['diManualReply'], reply)
        c.frame(121, 7, 6)  # Trzymanie
        self.assertEqual(c.hmi['diManualReply'], reply)
        c.frame(121, 7, 4)
        self.assertEqual(c.hmi['diManualReply'], reply)
        c.frame(121, 7, 5)  # Zastosuj bez potwierdzonego postoju
        self.assertEqual(c.hmi['diManualReply'], (1 << 16) | (3 << 8) | 30)

    def test_v203_checks_current_atv_input_and_requires_release(self):
        c = PanelCell(ol=False)
        festo = c.g['GVL_Festo']
        c.station['IoCfg'].update(configured=True, stable=10)
        c.station['ActuatorReaction'][7]['configured'] = True
        c.station['ManualInterlocks']['allowPositive'][12] = True
        c.station['AlarmCfg']['critical'][14] = False
        festo['EipInBytes'][9] = 0x10  # V203 w HOME
        c.connect_festo_scanner()
        c.words[2] = 0x28  # HOME i znany ładunek
        c.connect_robot_scanner()
        c.frame(1, 7, repeat=3)
        c.frame(1, 7, 1)
        c.frame(repeat=3)
        for link, freq in ((0, 0), (1, 50)):
            with self.subTest(link=link, freq=freq):
                self.assertTrue(c.hmi['vijeo']['allowManualPositive'][11])
                for step in range(5):
                    c.eip_health[257] = link if step < 2 else 1
                    c.io['di']['ATV320_currentFrequency_RFR3202'] = freq if step < 2 else 0
                    c.frame(buttons=256)
                    self.assertFalse(festo['EipOutWords'][1] & 0x1000, step)
                    self.assertFalse(c.hmi['vijeo']['allowManualPositive'][11], step)
                c.frame(repeat=3)
                c.frame(buttons=256)
                self.assertTrue(festo['EipOutWords'][1] & 0x1000)
                c.frame(repeat=4)

    def test_reset_requires_robot_standstill_at_request_and_at_pulse(self):
        c = PanelCell()
        c.state['fbSafetyDoor'].v['Cfg']['tDeviceResetPulse'] = 100
        c.io['di']['ind_robot_cell_door_fault'] = True
        c.words[2] = 0x120  # Robot pracuje poza HOME, znany ładunek.
        c.connect_robot_scanner()
        c.frame(3, 7, 20, repeat=12)
        self.assertTrue(c.state['Outp']['robot_Sts']['diagnosticValid'])
        for moving, moving_next in ((True, False), (False, True), (False, False)):
            with self.subTest(moving=moving, moving_next=moving_next):
                c.words[2] = 0x120 if moving else 0x28
                c.frame(3, 7, 20, repeat=5)
                c.frame(3, 7, 22)
                self.assertEqual(c.state['xResetAll'], not moving)
                self.assertEqual(c.hmi['hmiV2']['permit']['resetFaults']['xAllowed'], not moving)
                c.words[2] = 0x120 if moving_next else 0x28
                c.frame(3, 7, 20)
                pulse = not (moving or moving_next)
                self.assertEqual(c.io['dout']['ctrl_reset_robot_cell_doors'], pulse)
                if pulse:
                    c.words[2] = 0x120  # Przerwanie trwającego impulsu.
                    c.frame(3, 7, 20)
                    self.assertFalse(c.io['dout']['ctrl_reset_robot_cell_doors'])
                c.words[2] = 0x28
                c.frame(3, 7, 20)
                self.assertFalse(c.io['dout']['ctrl_reset_robot_cell_doors'])

    def test_kf601_and_hmi_jog_require_valid_lock(self):
        for ol in (False, True):
            with self.subTest(ol=ol):
                c = PanelCell(ol)
                c.state['robot'].v['Order'].v['manualMode'] = True
                link = c.hmi['hmiV2']['link']
                c.frame(repeat=4)
                link['xArmReq'] = True
                c.frame()
                link['xArmReq'] = False
                cmd = c.hmi['hmiV2']['cmd']['elevatorMaintenanceToggle']
                cmd.update(xReq=True, udiSessionId=link['udiSessionId'], udiRequestId=1)
                c.frame(repeat=2)
                cmd['xReq'] = False
                c.frame()
                # Po utracie OL powrót sygnału nie wznawia ruchu.
                for valid, running in ((ol, ol), (False, False), (True, False)):
                    c.io['di']['doorLockStatusValid'] = valid
                    c.frame(buttons=4)
                    self.assertEqual(c.io['dout']['ctrl_set_elevator_maintenance_mode'], running)
                    self.assertEqual(c.hmi['hmiStatus']['xElevatorServiceUpAllowed'], running)
                    self.assertEqual(c.main.v['driveAdapter'].v['fbAtv'].v['i_xFwd'], running)
                    if not valid:
                        self.assertIn('OL', c.hmi['sManualReason'])
                    elif running:
                        self.assertFalse(c.hmi['sManualReason'])


class IdleCell(StationCell):
    """Stanowisko przed uzgodnieniem z robotem, bez zlecenia."""

    def __init__(self):
        super().__init__(bootstrap=False)
        self.inp['robot_Rx'].update(link_version=2, production_home=True, production_loadKnown=True)
        self.inp['robot_Plant']['retentionVerified'] = False
        self.inp['station_ManualInterlocks']['allowPositive'][4] = True
        self.inp['station_ManualInterlocks']['allowNegative'][4] = True
        for _ in range(12):
            self.scan()

    def scan(self):
        self.inputs()
        self.inp['robot_Rx']['link_heartbeat'] += 1
        self.controller.run(Cfg=self.cfg, Inp=self.inp, Context=self.c, Proposal=self.proposal, Hmi=self.hmi)


class ControllerReviewTests(unittest.TestCase):
    def test_jog_at_b201_requires_release_and_own_motion_keeps_permit(self):
        c = IdleCell()
        c.command('modeManual')
        c.hmi['link']['uiActivePanel'] = 112
        c.scan()
        self.assertTrue(c.inp['io_di']['ind_elevator_in_top_pos'])
        up = c.hmi['stationManual']['positive']
        up[4] = True
        for position in (1.0, 2.5):
            c.axis = position
            c.scan()
            self.assertFalse(c.controller.v['Outp']['drive']['forward'])
            self.assertFalse(c.hmi['manualAllowedPositive'][4])
        up[4] = False
        c.scan()
        self.assertTrue(c.hmi['manualAllowedPositive'][4])
        c.hmi['stationManual']['negative'][4] = True
        for _ in range(3):
            c.scan()
            self.assertTrue(c.controller.v['Outp']['drive']['reverse'])
            self.assertTrue(c.hmi['manualAllowedNegative'][4])
        self.assertEqual(c.inp['drive']['actualHz'], 5)

    def test_201_toggles_until_next_press_and_clears_on_lost_permit(self):
        c = StationCell(1)
        c.command('robotDisable')
        c.command('modeManual')
        c.cfg['immCloseVerified'] = True
        c.start()
        c.hmi['link']['uiActivePanel'] = 201
        c.scan()
        cmd = c.hmi['immManual']['positive']
        def press(n):
            cmd[n] = True
            c.scan()
            c.scan()
            cmd[n] = False
            c.scan()
        def out(key):
            return c.controller.v['Outp']['robot_Sts']['imm'][key]
        press(1)
        self.assertTrue(out('mouldClose'))
        press(1)
        self.assertFalse(out('mouldClose'))
        press(2)
        self.assertTrue(out('mouldFullOpen'))
        c.inp['robot_Plant']['imm'].update(mouldOpen=False,mouldClosed=True)
        press(4)
        self.assertFalse(out('ejectorForward'))
        c.inp['robot_Plant']['imm'].update(mouldOpen=True,mouldClosed=False)
        press(4)
        self.assertTrue(out('ejectorForward'))
        press(3)
        self.assertTrue(out('ejectorBack'))
        self.assertFalse(out('ejectorForward'))
        # A close request supersedes ejector permission only when retraction is confirmed.
        c.inp['robot_Plant']['imm'].update(ejectorBack=False,ejectorForward=True)
        press(1)
        self.assertFalse(out('mouldClose'))
        c.inp['robot_Plant']['imm'].update(ejectorBack=True,ejectorForward=False)
        self.assertFalse(out('mouldClose'))
        press(1)
        self.assertTrue(out('mouldClose'))
        self.assertFalse(out('ejectorBack') or out('ejectorForward'))
        c.hmi['manualFrameValid'] = False
        c.scan()
        self.assertFalse(out('mouldClose') or out('ejectorBack') or out('mouldFullOpen'))
        c.hmi['manualFrameValid'] = True
        c.scan()
        self.assertFalse(out('ejectorBack') or out('mouldFullOpen'))
        press(2)
        self.assertTrue(out('mouldFullOpen'))
        c.hmi['link']['uiActivePanel'] = 1
        c.scan()
        self.assertFalse(out('mouldFullOpen'))

    def test_201_rejects_all_unverified_outputs_with_reason(self):
        c = StationCell()
        c.command('robotDisable')
        c.command('modeManual')
        c.start()
        c.hmi['link']['uiActivePanel'] = 201
        c.scan()
        self.assertFalse(c.cfg['immCloseVerified'])
        signals = ('mouldClose', 'mouldFullOpen', 'ejectorBack', 'ejectorForward')
        for i, signal in enumerate(signals, 1):
            with self.subTest(signal=signal):
                c.hmi['immManual']['positive'][i] = True
                c.scan()
                imm = c.controller.v['Outp']['robot_Sts']['imm']
                self.assertFalse(any(imm[key] for key in signals))
                self.assertEqual(imm['reason'], 30)
                self.assertIn('EUROMAP', c.hmi['manualReason'])
                c.hmi['immManual']['positive'][i] = False
                c.scan()

    def check_apply(self, c, expected):
        c.scan()
        permit = c.hmi['permit']['station1ParamApply']
        self.assertEqual(permit['xAllowed'], expected == 1, permit)
        self.assertEqual(bool(permit['sReason']), expected != 1, permit)
        before = copy.deepcopy(c.c['stationParameters'])
        revision = c.c['stationParamRevision'][1]
        c.hmi['setupApply'] = 1
        c.scan()
        c.hmi['setupApply'] = 0
        self.assertEqual(c.hmi['setupResult'], expected)
        self.assertEqual(c.c['stationParamRevision'][1], revision + (expected == 1))
        if expected == 1:
            self.assertEqual(c.c['stationParameters'][1], c.hmi['stationEdit'][1])
        else:
            self.assertEqual(c.c['stationParameters'], before)
        c.scan()
        self.assertFalse(c.hmi['permit']['station1ParamApply']['xAllowed'])

    def reload_edit(self, c, panel=121):
        c.hmi['link']['uiActivePanel'] = panel
        c.hmi['setupReload'] = 1
        c.scan()
        c.hmi['setupReload'] = 0
        self.assertEqual(c.hmi['permit']['station1ParamReload']['xAllowed'], panel == 121)
        self.assertEqual(c.hmi['setupResult'], 1 if panel == 121 else 30)
        c.hmi['stationEdit'][1]['sensorStableMs'] = 22

    def test_apply_requires_current_reload_revision_and_verified_base(self):
        c = StationCell()
        c.hmi['link']['uiActivePanel'] = 121
        c.hmi['stationEdit'][1] = copy.deepcopy(c.c['stationParameters'][1])
        self.check_apply(c, 30)  # Nawet poprawne dane nie zastępują Wczytaj.
        self.reload_edit(c, 122)
        self.check_apply(c, 30)
        self.reload_edit(c)
        c.hmi['link']['uiActivePanel'] = 122
        c.scan()
        c.hmi['link']['uiActivePanel'] = 121
        self.check_apply(c, 30)
        self.reload_edit(c)
        c.hmi['manualFrameValid'] = False
        c.scan()
        c.hmi['manualFrameValid'] = True
        self.check_apply(c, 30)
        c.c['stationParameters'][1]['verified'] = False
        self.reload_edit(c)
        self.check_apply(c, 50)
        c.c['stationParameters'][1]['verified'] = True
        self.reload_edit(c)
        c.c['stationParamRevision'][1] += 1
        self.check_apply(c, 50)
        self.reload_edit(c)
        self.check_apply(c, 1)
        self.check_apply(c, 30)

    def test_initial_setup_only_at_revision_zero_without_order_and_verified_retention(self):
        c = IdleCell()
        self.assertTrue(c.hmi['state']['xRecoveryRequired'])
        c.inp['robot_Plant']['retentionVerified'] = True
        self.reload_edit(c)
        self.check_apply(c, 30)
        c.inp['robot_Plant']['retentionVerified'] = False
        c.c['orderActive'] = True
        self.reload_edit(c)
        self.check_apply(c, 30)
        c.c['orderActive'] = False
        self.reload_edit(c)
        self.check_apply(c, 1)
        self.reload_edit(c)
        self.check_apply(c, 30)
        # Starsza propozycja uzgodnienia nie może wycofać nowych nastaw.
        c.inp['robot_Plant']['retentionVerified'] = True
        c.proposal['occupancyKnown'] = True
        cmd = c.r.value('ST_RobotCommands')
        cmd['recover'] = True
        recovery = c.r.instance('FB_RobotRecovery')
        recovery.run(Context=c.c, Proposal=c.proposal, Plant=c.inp['robot_Plant'], Rx=c.inp['robot_Rx'],
                     Cmd=cmd, AtRecovery=True, Neutral=True)
        self.assertTrue(recovery.v['Approved'], recovery.v['RecoverReason'])
        self.assertEqual(c.c['stationParamRevision'][1], 1)
        self.assertEqual(c.c['stationParameters'][1]['sensorStableMs'], 22)


if __name__ == '__main__':
    unittest.main(verbosity=2)
