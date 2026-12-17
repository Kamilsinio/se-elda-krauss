(* Zlecenie, Stop po operacjach i trwale zadanie oprozniania. *)
FUNCTION_BLOCK FB_OrderManager
VAR_INPUT
 Cmd : ST_RobotCommands;
 PhysicalStart : BOOL;
 PhysicalStop : BOOL;
 PhysicalStopSignal : BOOL;
 ProductionEvidence : BOOL;
 RobotAuto : BOOL := TRUE;
 CommunicationValid : BOOL := TRUE;
 SafetyBlocked : BOOL;
 Session : BOOL;
 ProgramOK : BOOL;
 HomeValid : BOOL;
 ProcessOK : BOOL;
 RecoveryRequired : BOOL;
 Critical : BOOL;
 OperationsSettled : BOOL;
 LocalManualIdle : BOOL;
 TransferBusy : BOOL;
 AreasClear : BOOL;
 StationIdle : BOOL;
 RecoveryResumeAllowed : BOOL;
 NewOrderReady : BOOL;
END_VAR
VAR_IN_OUT
 Context : ST_RobotContext;
 Drain : ST_RobotDrain;
END_VAR
VAR_OUTPUT
 Sts : ST_RobotOrderStatus;
 AwaitingNew : BOOL;
 Permits : ST_RobotHmiPermits;
 StartBlockReason : STRING[80];
END_VAR
VAR
 startEdge : R_TRIG;
 physicalStopLatched : BOOL;
 productionConfirmed : BOOL;
 starting : BOOL;
 startupInterrupted : BOOL;
 startReady : BOOL;
 stopLatched : BOOL;
 pauseRequested : BOOL;
 running : BOOL;
 manualMode : BOOL;
 drainInFlight : BOOL;
 drainAccepted : BOOL;
 drainAuthorized : BOOL;
 autoDrainAfterFinish : BOOL;
 initialized : BOOL;
 ready : BOOL;
 initializeSequence : BOOL;
END_VAR
startEdge(CLK := PhysicalStart);
initializeSequence := FALSE;
Sts.startAccepted := FALSE; Sts.physicalStartAccepted := FALSE; Sts.reason := 0;
Sts.settled := OperationsSettled AND NOT TransferBusy AND AreasClear;
ready := Session AND ProgramOK AND ProcessOK AND NOT Critical AND NOT RecoveryRequired;
IF NOT initialized THEN
 initialized := TRUE; drainAuthorized := FALSE; autoDrainAfterFinish := FALSE;
 IF Context.ending THEN Context.drainResumeRequired := TRUE; END_IF;
END_IF;
IF NewOrderReady THEN AwaitingNew := FALSE; END_IF;
Permits.station5ParamApply.xAllowed := NOT Context.orderActive AND StationIdle AND Sts.settled AND Cmd.quantity > 0 AND NOT RecoveryRequired;
Permits.orderOpen.xAllowed := NOT AwaitingNew AND NOT Context.orderActive AND NOT RecoveryRequired AND Context.valid AND
 Context.batchCount > 0 AND (Cmd.program_ = 1 OR (Cmd.program_ = 2 AND Context.batchCount = 8)) AND NOT manualMode AND Sts.settled;
Permits.modeManual.xAllowed := NOT running AND NOT starting AND NOT drainAuthorized AND
 (Sts.settled OR LocalManualIdle);
Permits.modeAuto.xAllowed := NOT running AND Sts.settled;
Permits.robotEnable.xAllowed := NOT running AND NOT drainAuthorized AND HomeValid AND Sts.settled;
Permits.robotDisable.xAllowed := Permits.robotEnable.xAllowed;
Permits.orderEnd.xAllowed := Context.orderActive AND NOT Context.ending;
IF Cmd.applyQuantity THEN
 IF Permits.station5ParamApply.xAllowed THEN Context.batchCount := Cmd.quantity;
 ELSE Sts.reason := 30; END_IF;
END_IF;
IF Cmd.openOrder THEN
 IF Permits.orderOpen.xAllowed THEN
  initializeSequence := TRUE;
  Context.orderActive := TRUE; Context.ending := FALSE; Context.program_ := Cmd.program_;
  Context.drainRequested := FALSE; Context.drainResumeRequired := FALSE;
 ELSE Sts.reason := 30; END_IF;
END_IF;
IF Cmd.manual THEN
 IF Permits.modeManual.xAllowed THEN
  manualMode := TRUE; productionConfirmed := FALSE; starting := FALSE; startupInterrupted := FALSE;
 ELSE Sts.reason := 30; END_IF;
END_IF;
IF Cmd.automatic THEN
 IF Permits.modeAuto.xAllowed THEN
  IF manualMode THEN productionConfirmed := FALSE; starting := FALSE; startupInterrupted := FALSE; END_IF;
  manualMode := FALSE;
 ELSE Sts.reason := 30; END_IF;
END_IF;
IF Cmd.robotEnable THEN
 IF Permits.robotEnable.xAllowed THEN Context.withRobot := TRUE; ELSE Sts.reason := 30; END_IF;
END_IF;
IF Cmd.robotDisable THEN
 IF Permits.robotDisable.xAllowed THEN Context.withRobot := FALSE; productionConfirmed := FALSE; ELSE Sts.reason := 30; END_IF;
END_IF;
IF Cmd.endOrder AND NOT Permits.orderEnd.xAllowed THEN Sts.reason := 30; END_IF;
IF Cmd.endOrder AND Permits.orderEnd.xAllowed THEN
 Context.ending := TRUE;
 productionConfirmed := FALSE;
 IF starting THEN startupInterrupted := TRUE; starting := FALSE; END_IF;
 autoDrainAfterFinish := running AND NOT stopLatched AND NOT manualMode;
 Context.drainResumeRequired := NOT autoDrainAfterFinish;
END_IF;
IF PhysicalStopSignal AND (running OR drainAuthorized) THEN physicalStopLatched := TRUE; END_IF;
IF PhysicalStop THEN
 IF starting THEN startupInterrupted := TRUE; starting := FALSE; END_IF;
 pauseRequested := FALSE;
 stopLatched := TRUE; autoDrainAfterFinish := FALSE; drainAuthorized := FALSE;
END_IF;
IF Context.ending THEN stopLatched := TRUE; END_IF;
IF NOT Session OR RecoveryRequired OR NOT ProgramOK OR NOT RobotAuto OR NOT Context.orderActive THEN
 productionConfirmed := FALSE;
 IF starting THEN startupInterrupted := TRUE; starting := FALSE; END_IF;
END_IF;
IF NOT ready THEN
 IF starting THEN startupInterrupted := TRUE; starting := FALSE; END_IF;
 pauseRequested := FALSE;
 running := FALSE; stopLatched := TRUE; drainAuthorized := FALSE; autoDrainAfterFinish := FALSE;
END_IF;
Sts.canPause := Context.orderActive AND Context.withRobot AND NOT manualMode AND ready AND
 NOT PhysicalStop AND NOT pauseRequested AND ((running AND (NOT stopLatched OR autoDrainAfterFinish)) OR drainAuthorized);
Permits.pause.xAllowed := Sts.canPause;
IF Cmd.pause THEN
 IF Permits.pause.xAllowed THEN
  IF starting THEN startupInterrupted := TRUE; starting := FALSE; END_IF;
  pauseRequested := TRUE; stopLatched := TRUE; autoDrainAfterFinish := FALSE; drainAuthorized := FALSE;
 ELSE Sts.reason := 30; END_IF;
END_IF;
IF stopLatched AND Sts.settled THEN running := FALSE; END_IF;
IF Context.orderActive AND Context.ending AND Sts.settled THEN
 Context.drainRequested := TRUE;
 IF autoDrainAfterFinish AND ready AND NOT manualMode THEN
  drainAuthorized := TRUE; autoDrainAfterFinish := FALSE;
 END_IF;
END_IF;
IF starting AND ProductionEvidence AND running AND NOT stopLatched THEN
 productionConfirmed := TRUE;
 starting := FALSE;
END_IF;

StartBlockReason := '';
IF SafetyBlocked THEN StartBlockReason := 'Sprawdz warunki bezpieczenstwa.';
ELSIF PhysicalStop THEN StartBlockReason := 'Zwolnij S4 i sprawdz waznosc wejscia Stop.';
ELSIF NOT CommunicationValid THEN StartBlockReason := 'Brak aktualnych danych FANUC.';
ELSIF RecoveryRequired THEN StartBlockReason := 'Wymagane uzgodnienie stacji i robota.';
ELSIF NOT Session THEN StartBlockReason := 'Czekaj na synchronizacje FANUC.';
ELSIF manualMode OR NOT RobotAuto THEN StartBlockReason := 'Wybierz tryb Auto.';
ELSIF NOT Context.valid OR NOT Context.orderActive OR NOT Context.withRobot OR initializeSequence OR Cmd.endOrder THEN
 StartBlockReason := 'Wymagane otwarte i uzgodnione zlecenie z robotem.';
ELSIF NOT ProgramOK THEN StartBlockReason := 'Wybierz MAIN zgodny ze zleceniem.';
ELSIF NOT HomeValid THEN StartBlockReason := 'Wymagane aktualne HOME i znany ladunek.';
ELSIF starting THEN StartBlockReason := 'Oczekiwanie na rozpoczecie produkcji.';
ELSIF running OR drainAuthorized OR Cmd.pause THEN StartBlockReason := 'Stacja pracuje lub konczy operacje.';
ELSIF Context.program_ = 2 AND Context.batchCount <> 8 AND NOT Context.ending THEN
 StartBlockReason := 'TRAY wymaga 8 detali na wtrysk.';
ELSIF NOT ProcessOK OR Critical THEN StartBlockReason := 'Brak gotowosci procesu lub konfiguracji.';
ELSIF NOT Sts.settled AND (pauseRequested OR Context.ending OR NOT RecoveryResumeAllowed OR TransferBusy OR NOT AreasClear) THEN
 StartBlockReason := 'Czekaj na rozliczenie operacji i potwierdzony postoj.';
END_IF;
startReady := StartBlockReason = '';
Permits.resume.xAllowed := pauseRequested AND Sts.settled AND startReady AND (productionConfirmed OR Context.ending);
Permits.resume.sReason := '';
IF NOT Permits.resume.xAllowed THEN
 IF pauseRequested AND NOT productionConfirmed AND NOT Context.ending THEN Permits.resume.sReason := 'Nacisnij S5.';
 ELSIF NOT startReady THEN Permits.resume.sReason := StartBlockReason;
 ELSE Permits.resume.sReason := 'Wymagana zakonczona pauza HMI.'; END_IF;
END_IF;
IF Cmd.resume AND NOT Permits.resume.xAllowed THEN Sts.reason := 30; END_IF;
IF startReady AND (startEdge.Q OR (Cmd.resume AND Permits.resume.xAllowed)) THEN
 pauseRequested := FALSE;
 physicalStopLatched := FALSE;
 startupInterrupted := FALSE;
 IF Context.ending THEN drainAuthorized := TRUE;
 ELSE
  running := TRUE; stopLatched := FALSE;
  starting := NOT productionConfirmed;
 END_IF;
 Sts.startToken := TO_UINT((TO_UDINT(Sts.startToken) + 1) MOD 65536);
 Sts.startAccepted := TRUE;
 Sts.physicalStartAccepted := startEdge.Q;
 StartBlockReason := 'Przyjeto Start.';
END_IF;
Sts.canStart := startReady AND NOT Sts.startAccepted;
Sts.canResume := Permits.resume.xAllowed AND NOT Sts.startAccepted;
Drain.request := Context.orderActive AND Context.ending AND Context.drainRequested;
Drain.runPermit := Drain.request AND drainAuthorized AND ready AND NOT manualMode AND Context.withRobot;
Drain.paused := Drain.request AND NOT Drain.runPermit;
Context.drainResumeRequired := Context.ending AND NOT drainAuthorized;
IF NOT Drain.request OR NOT Drain.connected THEN drainInFlight := FALSE; drainAccepted := FALSE; END_IF;
IF Drain.request AND Drain.connected AND NOT Drain.accepted AND NOT Drain.busy AND NOT Drain.done AND NOT Drain.fault THEN drainInFlight := TRUE; END_IF;
IF drainInFlight AND Drain.request AND Drain.accepted THEN drainAccepted := TRUE; END_IF;
IF Drain.request AND drainInFlight AND drainAccepted AND Drain.connected AND Drain.accepted AND Drain.done AND
 NOT Drain.busy AND NOT Drain.fault AND Drain.emptyConfirmed AND Sts.settled AND ready THEN
 initializeSequence := TRUE; AwaitingNew := TRUE;
 Context.stackId := TO_UINT((TO_UDINT(Context.stackId) + 1) MOD 65536);
 Context.orderActive := FALSE; Context.ending := FALSE; Context.drainRequested := FALSE;
 Context.drainResumeRequired := FALSE; running := FALSE; drainAuthorized := FALSE; pauseRequested := FALSE;
 productionConfirmed := FALSE; starting := FALSE; startupInterrupted := FALSE;
 Drain.request := FALSE; Drain.runPermit := FALSE; Drain.paused := FALSE;
 drainInFlight := FALSE; drainAccepted := FALSE;
END_IF;
IF initializeSequence THEN
 (* Nowe zlecenie inicjalizuje takze zamkniety kontekst starszej wersji. *)
 Context.boxStep := E_BoxSeqState.DISABLED; Context.trayStep := E_TraySeqState.DISABLED;
 Context.trayAction := FALSE; Context.stackFull := FALSE;
 Context.blisterCount := 0; Context.layerCount := 0;
END_IF;
Sts.manual := manualMode;
Sts.running := running;
Sts.productionConfirmed := productionConfirmed;
Sts.starting := starting;
Sts.startupInterrupted := startupInterrupted;
Sts.physicalStopRequested := physicalStopLatched;
Sts.stopping := stopLatched AND NOT Sts.settled;
Sts.stopped := NOT running AND NOT drainAuthorized AND Sts.settled;
Sts.paused := pauseRequested AND Sts.stopped;
Sts.pausePending := pauseRequested AND NOT Sts.stopped;
Sts.canPause := Sts.canPause AND NOT pauseRequested AND Context.orderActive;
Sts.newPermit := running AND NOT stopLatched AND NOT Context.ending AND ready AND Context.withRobot AND NOT manualMode AND
 (Context.program_ <> 2 OR Context.batchCount = 8);
Sts.finishPermit := Context.orderActive AND Context.withRobot AND NOT manualMode AND ready AND running;
