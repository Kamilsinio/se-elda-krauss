"""Regresje Stop/Pauza, rozliczenia transportu i jogu. Wyłącznie model offline."""
import copy
import unittest

from plc_station_cosim import StationCell


class StationWithLoad(StationCell):
    """Stan początkowy mechaniki przed uzgodnieniem materiału w PLC."""

    def __init__(self, mode, start_positions):
        self.start_positions = start_positions
        self.top_coasting = False
        self.m4_contradiction = False
        super().__init__(mode)

    def inputs(self):
        if self.step == 1:
            self.positions.update(self.start_positions)
        super().inputs()
        if self.top_coasting:
            self.inp['station_Inputs']['beltsStopped'][1] = False
        if self.m4_contradiction:
            self.inp['io_di'].update(ind_M4_1_fwd=True, ind_M4_1_bwd=True)


class TransferTests(unittest.TestCase):
    def reconcile_load(self, cell):
        cell.proposal.update(copy.deepcopy(cell.c))
        cell.proposal['occupancyKnown'] = True
        cell.proposal['occupied'] = {i: load is not None for i, load in cell.positions.items()}
        cell.proposal['elevatorLoadPresent'] = cell.positions[4] is not None
        cell.command('recoveryConfirm')
        cell.until(lambda: cell.controller.v['Outp']['robot_Sts']['order']['canStart'], limit=15)
        self.assertFalse(cell.controller.v['plantNow']['transferBusy'])

    def check_top(self, cell, source, target, pause):
        cell.start()
        cell.until(lambda: cell.topTransit is not None, limit=50)
        self.assertEqual(cell.topTransit[:2], [source, target])
        state = cell.controller.v
        top = state['fbTopFlow'].v
        operation = top['Outp']['AcceptedId']
        self.assertGreater(operation, 0)
        if pause:
            cell.command('pause')
        else:
            cell.physicalStop = True
            cell.scan()
            cell.physicalStop = False

        # Odłączenie silnika poprzedza potwierdzenie postoju taśmy.
        cell.until(lambda: top['Sts']['State'] == 50, limit=150 if cell.mode == 1 and target == 4 else 20)
        cell.top_coasting = True
        for _ in range(6):
            cell.scan()
            self.assertEqual(top['Sts']['State'], 50)
            self.assertFalse(state['Outp']['robot_Sts']['order']['settled'])
        cell.top_coasting = False

        # Wyhamowanie nie jest potwierdzeniem zakończenia operacji.
        waited = False
        for _ in range(45):
            order = state['Outp']['robot_Sts']['order']
            self.assertFalse(order['newPermit'])
            self.assertEqual(top['Outp']['AcceptedId'], operation)
            if order['stopped']:
                break
            self.assertFalse(order['canStart'] or order['canResume'])
            if top['Sts']['State'] == 50 and state['physicalIdle']:
                waited = True
                self.assertFalse(order['settled'])
                self.assertTrue(order['finishPermit'])
            cell.scan()
        self.assertTrue(waited)
        self.assertTrue(order['stopped'] and order['settled'])
        self.assertEqual(order['paused'], pause)
        self.assertEqual(top['Outp']['CompletedId'], operation)
        self.assertEqual(top['Sts']['State'], 10)
        self.assertIsNone(cell.positions[source])
        self.assertIsNotNone(cell.positions[target])
        hmi = cell.hmi['station']
        self.assertTrue(hmi['dataValid'] and hmi['materialKnown'])
        self.assertFalse(hmi['occupied'][source] or cell.c['occupied'][source])
        self.assertTrue(hmi['occupied'][target] and cell.c['occupied'][target])

    def test_box_stop_and_pause_finish_p3_to_elevator(self):
        for pause in (False, True):
            with self.subTest(pause=pause):
                self.check_top(StationWithLoad(1, {}), 3, 4, pause)

    def test_timeout_during_stop_needs_reconciliation_after_reset(self):
        cell = StationCell(1)
        cell.start()
        cell.until(lambda: cell.topTransit is not None, limit=50)
        state = cell.controller.v
        top = state['fbTopFlow'].v
        operation = top['Outp']['AcceptedId']
        cell.hmi['link']['uiActivePanel'] = 1
        cell.physicalStop = True
        cell.scan()
        cell.physicalStop = False
        top['motionCfg']['tMoveTimeout'] = 0
        cell.until(lambda: top['Diag']['Fault'], limit=10)
        cell.until(lambda: cell.hmi['permit']['resetFaults']['xAllowed'], limit=15)
        self.assertTrue(state['physicalIdle'])
        cell.command('resetFaults')
        cell.until(lambda: cell.hmi['permit']['recoveryConfirm']['xAllowed'], limit=15)
        self.assertFalse(top['Diag']['Fault'])
        self.assertNotEqual(top['Outp']['CompletedId'], operation)
        self.assertTrue(state['plantNow']['transferBusy'])
        self.assertFalse(state['Outp']['robot_Sts']['order']['canStart'])
        self.assertFalse(state['Outp']['io_dout']['ctrl_turn_on_top_conveyor'])

        # W modelu ładunek wrócił na P3 przed potwierdzeniem rzeczywistej zajętości.
        cell.positions[3] = cell.topTransit[2]
        cell.topTransit = None
        self.reconcile_load(cell)
        cell.start()
        cell.until(lambda: cell.positions[4] is not None, limit=50)
        self.assertNotEqual(top['Outp']['AcceptedId'], operation)

    def test_stop_with_m4_warning_allows_reset_at_standstill_then_reconciliation(self):
        cell = StationWithLoad(2, {3: None})
        cell.start()
        cell.until(lambda: cell.topTransit is not None, limit=50)
        state = cell.controller.v
        top = state['fbTopFlow'].v
        cell.hmi['link']['uiActivePanel'] = 1
        cell.physicalStop = True
        cell.scan()
        cell.physicalStop = False
        cell.until(lambda: top['Sts']['State'] == 50, limit=15)
        cell.m4_contradiction = cell.top_coasting = True
        for _ in range(3):
            cell.scan()
            self.assertFalse(cell.hmi['permit']['resetFaults']['xAllowed'])
        self.assertTrue(state['fbStopM4'].v['Diag']['Fault'])
        cell.m4_contradiction = cell.top_coasting = False
        cell.until(lambda: cell.hmi['permit']['resetFaults']['xAllowed'], limit=15)
        self.assertTrue(state['physicalIdle'])
        self.assertFalse(state['Outp']['station_Transport']['fault'])
        cell.command('resetFaults')
        cell.until(lambda: cell.hmi['permit']['recoveryConfirm']['xAllowed'], limit=15)
        self.assertFalse(state['fbStopM4'].v['Diag']['Fault'])
        self.assertTrue(state['plantNow']['transferBusy'])
        self.assertFalse(state['Outp']['robot_Sts']['order']['canStart'])
        self.assertFalse(state['Outp']['io_dout']['ctrl_turn_on_top_conveyor'])
        self.assertNotEqual(top['Outp']['AcceptedId'], top['Outp']['CompletedId'])
        self.reconcile_load(cell)
        self.assertTrue(cell.hmi['station']['occupied'][3])

    def test_tray_stop_finishes_buffer_transfer_and_target_lock(self):
        cell = StationWithLoad(2, {3: None})
        self.check_top(cell, 2, 3, False)
        self.assertTrue(cell.controller.v['fbTopFlow'].v['Inp']['StopP3_IsUp'])

    def test_stop_settles_bottom_advance_and_s7_remains_available_in_pause(self):
        cell = StationWithLoad(2, {5: {'trays': 4}})
        cell.start()
        cell.until(lambda: cell.lowerTransit is not None, limit=20)
        self.assertEqual(cell.lowerTransit[:2], [5, 6])
        bottom = cell.controller.v['fbBottom567'].v['Outp']
        out = cell.controller.v['Outp']
        operation = bottom['AcceptedId']
        self.assertGreater(operation, 0)
        cell.physicalStop = True
        cell.scan()
        cell.physicalStop = False
        cell.until(lambda: out['robot_Sts']['order']['stopped'], limit=30)
        self.assertEqual(bottom['AdvanceDoneId'], operation)
        self.assertFalse(cell.hmi['station']['occupied'][5])
        self.assertTrue(cell.hmi['station']['occupied'][6])

        cell.start()
        cell.command('pause')
        cell.until(lambda: cell.hmi['state']['xHmiPaused'], limit=30)
        cell.inp['io_di']['ind_button_start_emptying_process'] = True
        cell.scan()
        self.assertTrue(out['robot_singleUnloadRequest'])
        self.assertEqual(out['station_Transport']['owner'], 30)

    def test_s7_requires_fresh_edge_after_stop_and_finishes_accepted_unload(self):
        cell = StationWithLoad(2, {6: {'trays': 4}})
        out = cell.controller.v['Outp']
        switch = 'ind_button_start_emptying_process'
        cell.until(lambda: out['robot_singleUnloadReady'], limit=10)
        for pressed, valid in ((True, True), (False, False)):
            with self.subTest(pressed=pressed, valid=valid):
                cell.physicalStop = pressed
                cell.inp['physicalStopValid'] = valid
                cell.inp['io_di'][switch] = True
                cell.scan()
                self.assertFalse(out['robot_singleUnloadReady'] or out['robot_singleUnloadRequest'])
                self.assertFalse(out['io_dout']['ctrl_LED_button_start_emptying_process'])
                cell.physicalStop = False
                cell.inp['physicalStopValid'] = True
                for _ in range(3):
                    cell.scan()
                    self.assertFalse(out['robot_singleUnloadRequest'])
                    self.assertFalse(out['io_dout']['ctrl_turn_on_bottom_conveyor'])
                cell.inp['io_di'][switch] = False
                cell.scan()
                self.assertTrue(out['robot_singleUnloadReady'])

        cell.autoPickup = False
        cell.inp['io_di'][switch] = True
        cell.scan()
        self.assertTrue(out['robot_singleUnloadRequest'])
        self.assertEqual(out['station_Transport']['owner'], 30)
        cell.inp['io_di'][switch] = False
        cell.until(lambda: cell.lowerTransit is not None, limit=20)
        cell.physicalStop = True
        cell.until(lambda: cell.controller.v['fbBottom567'].v['Sts']['WaitingPickup'], limit=30)
        self.assertIsNone(cell.positions[6])
        self.assertIsNotNone(cell.positions[7])
        self.assertFalse(out['robot_singleUnloadReady'])
        self.assertFalse(out['io_dout']['ctrl_turn_on_bottom_conveyor'])

    def test_jog_keeps_own_permit_but_blocks_auto_and_respects_other_transfer(self):
        cell = StationCell(2)
        cell.command('modeManual')
        cell.inp['station_ManualInterlocks']['allowNegative'][4] = True
        cell.hmi['link']['uiActivePanel'] = 112
        cell.scan()
        cell.hmi['stationManual']['negative'][4] = True
        out = cell.controller.v['Outp']
        for _ in range(4):
            cell.scan()
            self.assertTrue(out['drive']['reverse'])
        self.assertGreater(cell.inp['drive']['actualHz'], 0)
        self.assertFalse(cell.hmi['permit']['modeAuto']['xAllowed'])
        cell.inp['robot_Plant']['transferBusy'] = True
        cell.scan()
        self.assertFalse(out['drive']['reverse'])
        cell.inp['robot_Plant']['transferBusy'] = False
        for _ in range(6):
            cell.scan()
            self.assertFalse(out['drive']['reverse'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
