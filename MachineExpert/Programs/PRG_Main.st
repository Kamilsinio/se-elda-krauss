PROGRAM PRG_Main
VAR
 station : FB_StationController;
 hmiRuntime : ST_RobotHmiV2;
 vijeoRead : FB_VijeoRead;
 vijeoPublish : FB_VijeoPublish;
 driveAdapter : FB_ElevatorDriveAdapter;
 cfg : ST_StationCfg;
 inp : ST_StationInputs;
 festoImageValid : BOOL;
 festoDiagStorageReady : BOOL;
 festoValid : ARRAY[1..12] OF BOOL;
 moduleIndex : INT;
 cylinderIndex : INT;
 vacuumIndex : INT;
 vacuumByte : INT;
 vacuumCfg : ST_FestoVacuumFeedbackCfg;
 vacuumValue : INT;
 vacuumThresholdsValid : BOOL;
 startInputArmed : BOOL;
 immObserved : BOOL;
 immLastClosed : BOOL;
 immLastOpen : BOOL;
 immAutoWithRobot : BOOL;
 immCycleActive : BOOL;
 immKnown : BOOL;
 immRejectKnown : BOOL;
 immUnpicked : BOOL;
 immIndex : INT;
END_VAR
PRG_IO_Read();
(* Zatwierdzone nastawy uruchomieniowe. Inicjalizacja tylko przy pustej pamięci
   konfiguracji; zapisane parametry i ich rewizje pozostają w Context. *)
IF NOT GVL_RobotRetain.Context.valid AND GVL_RobotRetain.Context.schema = 0 AND
   NOT GVL_RobotRetain.Context.orderActive AND NOT GVL_RobotRetain.Context.ending THEN
 FOR moduleIndex := 1 TO 4 DO
  IF GVL_RobotRetain.Context.stationParamRevision[moduleIndex] = 0 AND
     NOT GVL_RobotRetain.Context.stationParameters[moduleIndex].verified THEN
   GVL_RobotRetain.Context.stationParameters[moduleIndex].sensorStableMs := 50;
   GVL_RobotRetain.Context.stationParameters[moduleIndex].stopDelayMs := 2000;
   GVL_RobotRetain.Context.stationParameters[moduleIndex].moveTimeoutMs := 10000;
   GVL_RobotRetain.Context.stationParameters[moduleIndex].actuatorTimeoutMs := 3000;
   IF moduleIndex = 2 THEN
    GVL_RobotRetain.Context.stationParameters[moduleIndex].slowHz := 5.0;
    GVL_RobotRetain.Context.stationParameters[moduleIndex].fastHz := 15.0;
   END_IF;
   GVL_RobotRetain.Context.stationParameters[moduleIndex].verified := TRUE;
   GVL_RobotRetain.Context.stationParamRevision[moduleIndex] := 1;
  END_IF;
 END_FOR;
END_IF;
(* GAP-12: uzgodniona macierz alarmów. Pozycja 13 wycofana, BAT401 jest rezerwą. *)
GVL_Station.AlarmCfg.policyVerified := TRUE;
FOR moduleIndex := 1 TO 52 DO
 GVL_Station.AlarmCfg.configured[moduleIndex] := moduleIndex <> 13;
 GVL_Station.AlarmCfg.critical[moduleIndex] := moduleIndex = 12 OR
  (moduleIndex >= 14 AND moduleIndex <= 25) OR moduleIndex = 27 OR moduleIndex = 28 OR
  (moduleIndex >= 31 AND moduleIndex <= 40);
 GVL_Station.AlarmCfg.latched[moduleIndex] := moduleIndex <= 11 OR
  (moduleIndex >= 15 AND moduleIndex <= 24) OR moduleIndex = 27 OR moduleIndex = 28 OR
  (moduleIndex >= 31 AND moduleIndex <= 40);
 GVL_Station.AlarmCfg.station[moduleIndex] := 0;
END_FOR;
GVL_Station.AlarmCfg.station[14] := 2;
GVL_Station.AlarmCfg.station[15] := 2;
GVL_Station.AlarmCfg.station[16] := 1;
GVL_Station.AlarmCfg.station[17] := 2;
GVL_Station.AlarmCfg.station[18] := 3;
GVL_Station.AlarmCfg.station[19] := 1;
GVL_Station.AlarmCfg.station[20] := 3;
GVL_Station.AlarmCfg.station[23] := 5;
GVL_Station.AlarmCfg.station[24] := 5;
FOR moduleIndex := 31 TO 40 DO
 GVL_Station.AlarmCfg.station[moduleIndex] := 5;
END_FOR;
GVL_Station.AlarmCfg.station[42] := 4;
FOR moduleIndex := 44 TO 46 DO
 GVL_Station.AlarmCfg.station[moduleIndex] := 1;
END_FOR;
GVL_Station.AlarmCfg.station[47] := 3;
GVL_Station.AlarmCfg.station[48] := 3;
GVL_Station.AlarmCfg.station[49] := 2;
GVL_Station.AlarmCfg.station[50] := 2;
GVL_Station.AlarmCfg.station[51] := 5;
cfg.robot_Cfg := GVL_Robot.Cfg;
cfg.immCloseVerified := GVL_Robot.immOutputsVerified;
cfg.robot_stationIoBound := GVL_Robot.stationIoBound AND GVL_Station.LocalIoHealthy;
cfg.station_McmStatusCoversGuardLock := TRUE; // P0001, SoSafe D786H, odbiór KEC2/I13.
cfg.station_IoCfg := GVL_Station.IoCfg;
cfg.station_AlarmCfg := GVL_Station.AlarmCfg;
cfg.station_ParameterCfg := GVL_Station.ParameterCfg;
cfg.station_ElevatorCfg := GVL_Station.ElevatorCfg;
cfg.station_ElevatorCfgVerified := GVL_Station.ElevatorCfgVerified;
cfg.station_ActuatorReaction := GVL_Station.ActuatorReaction;
inp.robot_ScannerHealthy := GVL_Robot.ScannerHealthy;
inp.robot_ImageFresh := GVL_Robot.ImageFresh;
inp.robot_Plant := GVL_Robot.Plant;
inp.robot_Plant.physicalStopSignal := GVL_IO.di.ind_button_stop_process;
inp.robot_Plant.physicalStop := inp.robot_Plant.physicalStopSignal OR NOT GVL_Station.PhysicalStopValid;
inp.physicalStopValid := GVL_Station.PhysicalStopValid;
inp.robot_Plant.processOK := inp.robot_Plant.processOK AND GVL_Station.PhysicalStopValid;
inp.robot_Rx := GVL_Robot.Rx;
inp.robot_storageIn := GVL_Robot.storageIn;
inp.robot_vfdCommHealthy := GVL_Robot.vfdCommHealthy;
inp.station_Inputs := GVL_Station.Inputs;
inp.station_AlarmInputs := GVL_Station.AlarmInputs;
inp.station_DiagnosticValue := GVL_Station.DiagnosticValue;
inp.station_DiagnosticValid := GVL_Station.DiagnosticValid;
inp.station_ManualInterlocks := GVL_Station.ManualInterlocks;
inp.elevatorServiceMotionPermitted := GVL_Station.ElevatorServiceMotionPermitValid AND
 GVL_Station.ElevatorServiceMotionPermitted;
inp.io_di := GVL_IO.di;

(* Diagnostyka modułów pochodzi z adaptera natywnego. Indeksy według tabeli BAT. *)
festoImageValid := inp.station_Inputs.mappingVerified AND inp.station_Inputs.gatewayHealthy AND
 inp.station_Inputs.imageFresh;
FOR moduleIndex := 1 TO 12 DO
 festoValid[moduleIndex] := festoImageValid AND inp.station_Inputs.moduleHealthy[moduleIndex];
END_FOR;
// BAT201–BAT205 i BAT301 zasilają automat transportu.
FOR moduleIndex := 3 TO 9 DO
 cfg.station_IoCfg.required[moduleIndex] := TRUE;
END_FOR;
cfg.station_IoCfg.required[10] := TRUE;
cfg.station_IoCfg.required[12] := FALSE; // Fizycznie brak osobnego BAT401.

(* B205/P4 jest przewodowy i korzysta z ważności lokalnych I/O. *)
inp.station_Inputs.occupied[4] := inp.io_di.ind_container_in_elevator_position;
inp.station_Inputs.positionValid[4] := cfg.robot_stationIoBound;
inp.station_Inputs.occupied[1] := inp.io_di.ind_container_in_pos_1;
inp.station_Inputs.positionValid[1] := festoValid[6];
inp.station_Inputs.occupied[2] := inp.io_di.ind_container_in_pos_2;
inp.station_Inputs.positionValid[2] := festoValid[6];
inp.station_Inputs.occupied[3] := inp.io_di.ind_container_in_pos_3;
inp.station_Inputs.positionValid[3] := festoValid[6];
inp.station_Inputs.occupied[5] := inp.io_di.ind_container_in_pos_5;
inp.station_Inputs.positionValid[5] := festoValid[8];
inp.station_Inputs.occupied[6] := inp.io_di.ind_container_in_pos_6;
inp.station_Inputs.positionValid[6] := festoValid[8];
inp.station_Inputs.occupied[7] := inp.io_di.ind_container_in_pos_7;
inp.station_Inputs.positionValid[7] := festoValid[8];

(* ST.2: BAT301, V201/V202. *)
inp.station_Inputs.v201.IsRet := inp.io_di.ind_M6_1_bwd;
inp.station_Inputs.v201.IsExt := inp.io_di.ind_M6_1_fwd;
inp.station_Inputs.v201.valid := festoValid[10];
inp.station_Inputs.v202.IsRet := inp.io_di.ind_M6_2_bwd;
inp.station_Inputs.v202.IsExt := inp.io_di.ind_M6_2_fwd;
inp.station_Inputs.v202.valid := festoValid[10];

(* ST.3: BAT204 (stopery), BAT205 (czujniki). B301 = zajętość dla sekwencji. *)
inp.station_Inputs.lowerStop := inp.io_di.lowerStop;
inp.station_Inputs.lowerFeedbackValid := festoValid[7];
inp.station_Inputs.b301Valid := festoValid[8] AND GVL_Station.B301PolarityVerified;
inp.io_di.ind_elevator_emptied := inp.station_Inputs.b301Valid AND
 (inp.io_di.ind_B301_raw = GVL_Station.B301HighWhenOccupied);

(* ST.4: BAT101 i zezwolenia z KEB1. Parametry i polityki pochodzą z GVL_Robot.storageIn. *)
festoDiagStorageReady := GVL_Festo.StorageOutputsHealthy;
inp.robot_storageIn.Left.valid := inp.robot_storageIn.Left.configured AND festoValid[2] AND festoDiagStorageReady;
inp.robot_storageIn.Left.atHome := festoValid[2] AND inp.io_di.ind_V401_home;
inp.robot_storageIn.Left.atWork := festoValid[2] AND inp.io_di.ind_V401_work;
inp.robot_storageIn.Right.valid := inp.robot_storageIn.Right.configured AND festoValid[2] AND festoDiagStorageReady;
inp.robot_storageIn.Right.atHome := festoValid[2] AND inp.io_di.ind_V402_home;
inp.robot_storageIn.Right.atWork := festoValid[2] AND inp.io_di.ind_V402_work;
inp.robot_storageIn.LowLevel := festoValid[2] AND inp.io_di.ind_low_level_of_spacers;
inp.robot_storageIn.Empty := festoValid[2] AND inp.io_di.ind_spacer_storage_empty;
inp.robot_storageIn.BtnOpenClose := cfg.robot_stationIoBound AND inp.io_di.ind_button_open_close_spacer_storage;
inp.robot_storageIn.RobotSideOpeningPermission := cfg.robot_stationIoBound AND
 inp.io_di.ind_spacer_storage_robot_side_doors_opening_permission;
inp.robot_storageIn.OperatorSideOpeningPermission := cfg.robot_stationIoBound AND
 inp.io_di.ind_spacer_storage_operator_side_doors_opening_permission;

(* Ważność stref wynika z ich rzeczywistych źródeł. Gotowość i rezerwacje wyznacza kontroler. *)
inp.robot_Plant.areas[1].valid := cfg.robot_stationIoBound AND festoValid[3] AND festoValid[5] AND festoValid[6];
inp.robot_Plant.areas[2].valid := cfg.robot_stationIoBound AND festoValid[9] AND festoValid[10] AND GVL_Station.DriveFrequencyValid;
inp.robot_Plant.areas[3].valid := cfg.robot_stationIoBound AND inp.robot_storageIn.Left.valid AND inp.robot_storageIn.Right.valid;

(* ST.5: AP16 w BAT400 oraz KEC3. Polityki i dopuszczenia zachowują dotychczasowe źródło. *)
inp.robot_Plant.cylinders[1].valid := festoValid[11];
inp.robot_Plant.cylinders[1].atHome := festoValid[11] AND inp.io_di.ind_axis_7_home;
inp.robot_Plant.cylinders[1].atWork := festoValid[11] AND inp.io_di.ind_axis_7_work;
FOR cylinderIndex := 2 TO 5 DO
 inp.robot_Plant.cylinders[cylinderIndex].valid := cfg.robot_stationIoBound;
 inp.robot_Plant.cylinders[cylinderIndex].atHome := cfg.robot_stationIoBound AND inp.io_di.gripperHome[cylinderIndex];
 inp.robot_Plant.cylinders[cylinderIndex].atWork := cfg.robot_stationIoBound AND inp.io_di.gripperWork[cylinderIndex];
END_FOR;

(* AP18–AP22: INT16 / 100 = kPa, status i jakość procesu. Chwyt przez OUT B uzgodniony dla VBH FW 1.6.13. *)
FOR vacuumIndex := 1 TO 5 DO
 vacuumCfg := GVL_Festo.VacuumFeedbackCfg[vacuumIndex];
 vacuumByte := 13 + 4 * (vacuumIndex - 1);
 IF vacuumCfg.highByteFirst THEN
  vacuumValue := WORD_TO_INT(SHL(UINT_TO_WORD(TO_UINT(GVL_Festo.EipInBytes[vacuumByte])), 8) OR UINT_TO_WORD(TO_UINT(GVL_Festo.EipInBytes[vacuumByte + 1])));
 ELSE
  vacuumValue := WORD_TO_INT(SHL(UINT_TO_WORD(TO_UINT(GVL_Festo.EipInBytes[vacuumByte + 1])), 8) OR UINT_TO_WORD(TO_UINT(GVL_Festo.EipInBytes[vacuumByte])));
 END_IF;
 vacuumThresholdsValid := (vacuumCfg.vacuumBelowThreshold AND vacuumCfg.holdThreshold < vacuumCfg.releaseThreshold) OR
  (NOT vacuumCfg.vacuumBelowThreshold AND vacuumCfg.holdThreshold > vacuumCfg.releaseThreshold);
 inp.robot_Plant.vacuum[vacuumIndex].valid := festoImageValid AND vacuumCfg.verified AND vacuumThresholdsValid AND
  GVL_Festo.VacuumModuleHealthy[vacuumIndex] AND
  (GVL_Festo.EipInBytes[vacuumByte + 2] AND vacuumCfg.statusMask) = vacuumCfg.statusExpected AND
  (GVL_Festo.EipInBytes[vacuumByte + 3] AND vacuumCfg.qualityMask) = vacuumCfg.qualityExpected;
 IF vacuumCfg.useOutB THEN
  // Komparator B zapewnia histerezę niezależnie od cyklu Air-Save.
  inp.robot_Plant.vacuum[vacuumIndex].ok := inp.robot_Plant.vacuum[vacuumIndex].valid AND
   (GVL_Festo.EipInBytes[vacuumByte + 2] AND 16#02) <> 0;
 ELSE
  inp.robot_Plant.vacuum[vacuumIndex].ok := inp.robot_Plant.vacuum[vacuumIndex].valid AND
   ((vacuumCfg.vacuumBelowThreshold AND vacuumValue <= vacuumCfg.holdThreshold) OR
    (NOT vacuumCfg.vacuumBelowThreshold AND vacuumValue >= vacuumCfg.holdThreshold));
 END_IF;
 inp.robot_Plant.vacuum[vacuumIndex].releaseConfirmed := inp.robot_Plant.vacuum[vacuumIndex].valid AND
  (NOT vacuumCfg.useOutB OR (GVL_Festo.EipInBytes[vacuumByte + 2] AND 16#02) = 0) AND
  ((vacuumCfg.vacuumBelowThreshold AND vacuumValue >= vacuumCfg.releaseThreshold) OR
   (NOT vacuumCfg.vacuumBelowThreshold AND vacuumValue <= vacuumCfg.releaseThreshold));
END_FOR;

(* EUROMAP 67. Odbior potwierdzil: KF202 - KF102 - KF203 - KF103.
   Lokalna diagnostyka TM3 nie mierzy zasilania interfejsu po stronie IMM. *)
inp.robot_Plant.imm.configured := GVL_Robot.immOutputsVerified;
inp.robot_Plant.imm.sharedSupplyVerified := GVL_Robot.immOutputsVerified;
inp.robot_Plant.imm.mouldClosed := cfg.robot_stationIoBound AND inp.io_di.ind_e67_imm_mould_closed;
inp.robot_Plant.imm.mouldOpen := cfg.robot_stationIoBound AND inp.io_di.ind_e67_imm_mould_open;
inp.robot_Plant.imm.mouldIntermediate := cfg.robot_stationIoBound AND inp.io_di.ind_e67_imm_mould_in_intermediate_position;
inp.robot_Plant.imm.valid := GVL_Robot.immOutputsVerified AND cfg.robot_stationIoBound AND
 NOT (inp.robot_Plant.imm.mouldClosed AND inp.robot_Plant.imm.mouldOpen) AND NOT inp.robot_Plant.imm.mouldIntermediate;
inp.robot_Plant.imm.spaceConfigured := GVL_Robot.immOutputsVerified;
inp.robot_Plant.imm.spaceValid := inp.robot_Plant.imm.spaceConfigured AND cfg.robot_stationIoBound AND
 inp.robot_ScannerHealthy AND inp.robot_ImageFresh;
inp.robot_Plant.imm.spaceClear := inp.robot_Plant.imm.spaceValid AND GVL_IO_RAW.di.ind_robot_mould_space_clear;
(* Brak odrebnego DI blokady. Potwierdzono reakcje KF201/KF202.
   Poprzedni fizyczny obraz wyjsc potwierdza wycofanie zgody przez co najmniej skan. *)
inp.robot_Plant.imm.mouldClosingBlocked := inp.robot_Plant.imm.valid AND
 inp.robot_Plant.imm.mouldOpen AND NOT GVL_IO_RAW.dout.ctrl_e67_imm_enable_mould_closure;
inp.robot_Plant.imm.withRobot := cfg.robot_stationIoBound AND inp.io_di.ind_e67_imm_operation_with_robot_enabled;
inp.robot_Plant.imm.ejectorBack := cfg.robot_stationIoBound AND inp.io_di.ind_e67_imm_ejector_in_back_position;
inp.robot_Plant.imm.ejectorForward := cfg.robot_stationIoBound AND inp.io_di.ind_e67_imm_ejector_in_forward_position;
inp.robot_Plant.imm.processInterlocks := inp.robot_Plant.safetyValid AND inp.robot_Plant.safetyOK;
immAutoWithRobot := GVL_RobotRetain.Context.withRobot AND NOT GVL_Robot.Sts.order.manual;
inp.robot_Plant.imm.startConfirmed := FALSE;
immUnpicked := FALSE;
FOR immIndex := 1 TO 2 DO
 immUnpicked := immUnpicked OR (GVL_RobotRetain.Context.cycles[immIndex].occupied AND
  NOT GVL_RobotRetain.Context.cycles[immIndex].picked) OR
  (GVL_Robot.Sts.recoveryRequired AND GVL_Robot.Proposal.cycles[immIndex].occupied AND
   NOT GVL_Robot.Proposal.cycles[immIndex].picked);
END_FOR;
IF NOT inp.robot_Plant.imm.valid THEN
 immObserved := FALSE;
 immKnown := FALSE;
 immCycleActive := FALSE;
 immRejectKnown := FALSE;
ELSE
 (* Uzgodnienie na postoju ustala stan poczatkowy. Zastane KF102 nie jest zboczem cyklu. *)
 IF NOT immKnown AND inp.robot_Plant.cyclesConfirmed AND
  (inp.robot_Plant.imm.mouldOpen OR inp.robot_Plant.imm.mouldClosed) THEN
  immKnown := TRUE;
  immCycleActive := immAutoWithRobot AND immUnpicked AND inp.robot_Plant.imm.mouldClosed;
  immRejectKnown := immAutoWithRobot AND immUnpicked AND inp.robot_Plant.imm.mouldOpen;
  immObserved := FALSE;
 END_IF;
 IF NOT immAutoWithRobot THEN
  immCycleActive := FALSE;
  immRejectKnown := FALSE;
 ELSIF immObserved AND immKnown THEN
  IF inp.robot_Plant.imm.mouldClosed AND NOT immLastClosed THEN
   inp.robot_Plant.imm.startConfirmed := TRUE;
   IF immCycleActive OR NOT GVL_IO_RAW.dout.ctrl_e67_imm_enable_mould_closure THEN
    immKnown := FALSE; // Zamkniecie poza przyjetym cyklem wymaga uzgodnienia.
   ELSE
    immCycleActive := TRUE;
   END_IF;
   immRejectKnown := FALSE;
  END_IF;
  IF inp.robot_Plant.imm.mouldOpen AND NOT immLastOpen AND immCycleActive THEN
   immCycleActive := FALSE;
   IF GVL_IO_RAW.dout.ctrl_e67_imm_enable_full_mould_opening THEN
    immRejectKnown := TRUE;
   ELSE
    immKnown := FALSE; // Otwarcie poza potwierdzona sekwencja wymaga uzgodnienia.
    immRejectKnown := FALSE;
   END_IF;
  END_IF;
 END_IF;
 immObserved := TRUE;
END_IF;
immLastClosed := inp.robot_Plant.imm.mouldClosed;
immLastOpen := inp.robot_Plant.imm.mouldOpen;
inp.robot_Plant.imm.startSignalValid := inp.robot_Plant.imm.valid AND immKnown AND
 (NOT immAutoWithRobot OR GVL_RobotRetain.Context.program_ <> 2 OR GVL_Robot.immTraySequenceVerified);
inp.robot_Plant.imm.cycleKnown := inp.robot_Plant.imm.valid AND immKnown;
inp.robot_Plant.imm.settled := inp.robot_Plant.imm.cycleKnown AND NOT immCycleActive AND
 (NOT immAutoWithRobot OR NOT GVL_IO_RAW.dout.ctrl_e67_imm_enable_mould_closure) AND
 (inp.robot_Plant.imm.mouldOpen OR (immAutoWithRobot AND inp.robot_Plant.imm.mouldClosed));
inp.robot_Plant.imm.rejectResultValid := inp.robot_Plant.imm.cycleKnown AND immRejectKnown AND inp.robot_Plant.imm.mouldOpen;
inp.robot_Plant.imm.reject := inp.robot_Plant.imm.rejectResultValid AND inp.io_di.ind_e67_imm_reject;
inp.robot_Plant.imm.completionMouldClose := FALSE;
inp.robot_Plant.imm.completionFullOpen := immCycleActive AND immKnown;
inp.robot_Plant.imm.completionEjectorBack := FALSE;
inp.robot_Plant.imm.completionEjectorForward := FALSE;

(* Diagnostyka HMI z tej samej próbki wejść. *)
inp.station_DiagnosticValue.ind_loading_elevator_1_left_in_home_position := inp.io_di.ind_M2_1_bwd;
inp.station_DiagnosticValid.ind_loading_elevator_1_left_in_home_position := festoValid[4];
inp.station_DiagnosticValue.ind_loading_elevator_1_left_in_work_position := inp.io_di.ind_M2_1_fwd;
inp.station_DiagnosticValid.ind_loading_elevator_1_left_in_work_position := festoValid[4];
inp.station_DiagnosticValue.ind_loading_elevator_1_right_in_home_position := inp.io_di.ind_M2_2_bwd;
inp.station_DiagnosticValid.ind_loading_elevator_1_right_in_home_position := festoValid[4];
inp.station_DiagnosticValue.ind_loading_elevator_1_right_in_work_position := inp.io_di.ind_M2_2_fwd;
inp.station_DiagnosticValid.ind_loading_elevator_1_right_in_work_position := festoValid[4];
inp.station_DiagnosticValue.ind_loading_elevator_2_left_in_home_position := inp.io_di.ind_M3_1_bwd;
inp.station_DiagnosticValid.ind_loading_elevator_2_left_in_home_position := festoValid[4];
inp.station_DiagnosticValue.ind_loading_elevator_2_left_in_work_position := inp.io_di.ind_M3_1_fwd;
inp.station_DiagnosticValid.ind_loading_elevator_2_left_in_work_position := festoValid[4];
inp.station_DiagnosticValue.ind_loading_elevator_2_right_in_home_position := inp.io_di.ind_M3_2_bwd;
inp.station_DiagnosticValid.ind_loading_elevator_2_right_in_home_position := festoValid[4];
inp.station_DiagnosticValue.ind_loading_elevator_2_right_in_work_position := inp.io_di.ind_M3_2_fwd;
inp.station_DiagnosticValid.ind_loading_elevator_2_right_in_work_position := festoValid[4];
inp.station_DiagnosticValue.ind_loading_elevator_3_left_in_home_position := inp.io_di.ind_M4_1_bwd;
inp.station_DiagnosticValid.ind_loading_elevator_3_left_in_home_position := festoValid[5];
inp.station_DiagnosticValue.ind_loading_elevator_3_left_in_work_position := inp.io_di.ind_M4_1_fwd;
inp.station_DiagnosticValid.ind_loading_elevator_3_left_in_work_position := festoValid[5];
inp.station_DiagnosticValue.ind_loading_elevator_3_right_in_home_position := inp.io_di.ind_M4_2_bwd;
inp.station_DiagnosticValid.ind_loading_elevator_3_right_in_home_position := festoValid[5];
inp.station_DiagnosticValue.ind_loading_elevator_3_right_in_work_position := inp.io_di.ind_M4_2_fwd;
inp.station_DiagnosticValid.ind_loading_elevator_3_right_in_work_position := festoValid[5];
inp.station_DiagnosticValue.ind_loading_stopper_1_left_in_home_position := inp.io_di.ind_M1_1_bwd;
inp.station_DiagnosticValid.ind_loading_stopper_1_left_in_home_position := festoValid[5];
inp.station_DiagnosticValue.ind_loading_stopper_1_left_in_work_position := inp.io_di.ind_M1_1_fwd;
inp.station_DiagnosticValid.ind_loading_stopper_1_left_in_work_position := festoValid[5];
inp.station_DiagnosticValue.ind_loading_stopper_1_right_in_home_position := inp.io_di.ind_M1_2_bwd;
inp.station_DiagnosticValid.ind_loading_stopper_1_right_in_home_position := festoValid[5];
inp.station_DiagnosticValue.ind_loading_stopper_1_right_in_work_position := inp.io_di.ind_M1_2_fwd;
inp.station_DiagnosticValid.ind_loading_stopper_1_right_in_work_position := festoValid[5];
inp.station_DiagnosticValue.ind_loading_stopper_2_left_in_home_position := inp.io_di.ind_M5_1_bwd;
inp.station_DiagnosticValid.ind_loading_stopper_2_left_in_home_position := festoValid[6];
inp.station_DiagnosticValue.ind_loading_stopper_2_left_in_work_position := inp.io_di.ind_M5_1_fwd;
inp.station_DiagnosticValid.ind_loading_stopper_2_left_in_work_position := festoValid[6];
inp.station_DiagnosticValue.ind_loading_stopper_2_right_in_home_position := inp.io_di.ind_M5_2_bwd;
inp.station_DiagnosticValid.ind_loading_stopper_2_right_in_home_position := festoValid[6];
inp.station_DiagnosticValue.ind_loading_stopper_2_right_in_work_position := inp.io_di.ind_M5_2_fwd;
inp.station_DiagnosticValid.ind_loading_stopper_2_right_in_work_position := festoValid[6];
inp.station_DiagnosticValue.ind_container_in_loading_position_1 := inp.station_Inputs.occupied[1];
inp.station_DiagnosticValid.ind_container_in_loading_position_1 := festoValid[6];
inp.station_DiagnosticValue.ind_container_in_loading_position_2 := inp.station_Inputs.occupied[2];
inp.station_DiagnosticValid.ind_container_in_loading_position_2 := festoValid[6];
inp.station_DiagnosticValue.ind_container_in_loading_position_3 := inp.station_Inputs.occupied[3];
inp.station_DiagnosticValid.ind_container_in_loading_position_3 := festoValid[6];
inp.station_DiagnosticValue.ind_container_in_unloading_position_1 := inp.station_Inputs.occupied[5];
inp.station_DiagnosticValid.ind_container_in_unloading_position_1 := festoValid[8];
inp.station_DiagnosticValue.ind_container_in_unloading_position_2 := inp.station_Inputs.occupied[6];
inp.station_DiagnosticValid.ind_container_in_unloading_position_2 := festoValid[8];
inp.station_DiagnosticValue.ind_container_in_unloading_position_3 := inp.station_Inputs.occupied[7];
inp.station_DiagnosticValid.ind_container_in_unloading_position_3 := festoValid[8];
inp.station_DiagnosticValue.ind_blister_positioner_left_in_home_position := inp.io_di.ind_M6_1_bwd;
inp.station_DiagnosticValid.ind_blister_positioner_left_in_home_position := festoValid[10];
inp.station_DiagnosticValue.ind_blister_positioner_left_in_work_position := inp.io_di.ind_M6_1_fwd;
inp.station_DiagnosticValid.ind_blister_positioner_left_in_work_position := festoValid[10];
inp.station_DiagnosticValue.ind_blister_positioner_right_in_home_position := inp.io_di.ind_M6_2_bwd;
inp.station_DiagnosticValid.ind_blister_positioner_right_in_home_position := festoValid[10];
inp.station_DiagnosticValue.ind_blister_positioner_right_in_work_position := inp.io_di.ind_M6_2_fwd;
inp.station_DiagnosticValid.ind_blister_positioner_right_in_work_position := festoValid[10];
inp.station_DiagnosticValue.ind_blue_box_positioner_left_in_home_position := inp.io_di.ind_M7_bwd;
inp.station_DiagnosticValid.ind_blue_box_positioner_left_in_home_position := festoValid[10];
inp.station_DiagnosticValue.ind_blue_box_positioner_left_in_work_position := inp.io_di.ind_M7_fwd;
inp.station_DiagnosticValid.ind_blue_box_positioner_left_in_work_position := festoValid[10];
inp.station_DiagnosticValue.ind_elevator_in_top_position := inp.io_di.ind_elevator_in_top_pos;
inp.station_DiagnosticValid.ind_elevator_in_top_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_elevator_in_intermediate_top_position := inp.io_di.ind_elevator_in_intermediate_top_pos;
inp.station_DiagnosticValid.ind_elevator_in_intermediate_top_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_elevator_in_intermediate_bottom_position := inp.io_di.ind_elevator_in_intermediate_bottom_pos;
inp.station_DiagnosticValid.ind_elevator_in_intermediate_bottom_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_elevator_in_bottom_position := inp.io_di.ind_elevator_in_bottom_pos;
inp.station_DiagnosticValid.ind_elevator_in_bottom_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_container_in_elevator_position := inp.station_Inputs.occupied[4];
inp.station_DiagnosticValid.ind_container_in_elevator_position := inp.station_Inputs.positionValid[4];
inp.station_DiagnosticValue.ind_unloading_stopper_1_left_in_home_position := inp.io_di.lowerStop[1].ind_1_bwd;
inp.station_DiagnosticValid.ind_unloading_stopper_1_left_in_home_position := festoValid[7];
inp.station_DiagnosticValue.ind_unloading_stopper_1_left_in_work_position := inp.io_di.lowerStop[1].ind_1_fwd;
inp.station_DiagnosticValid.ind_unloading_stopper_1_left_in_work_position := festoValid[7];
inp.station_DiagnosticValue.ind_unloading_stopper_1_right_in_home_position := inp.io_di.lowerStop[1].ind_2_bwd;
inp.station_DiagnosticValid.ind_unloading_stopper_1_right_in_home_position := festoValid[7];
inp.station_DiagnosticValue.ind_unloading_stopper_1_right_in_work_position := inp.io_di.lowerStop[1].ind_2_fwd;
inp.station_DiagnosticValid.ind_unloading_stopper_1_right_in_work_position := festoValid[7];
inp.station_DiagnosticValue.ind_unloading_stopper_2_left_in_home_position := inp.io_di.lowerStop[2].ind_1_bwd;
inp.station_DiagnosticValid.ind_unloading_stopper_2_left_in_home_position := festoValid[7];
inp.station_DiagnosticValue.ind_unloading_stopper_2_left_in_work_position := inp.io_di.lowerStop[2].ind_1_fwd;
inp.station_DiagnosticValid.ind_unloading_stopper_2_left_in_work_position := festoValid[7];
inp.station_DiagnosticValue.ind_unloading_stopper_2_right_in_home_position := inp.io_di.lowerStop[2].ind_2_bwd;
inp.station_DiagnosticValid.ind_unloading_stopper_2_right_in_home_position := festoValid[7];
inp.station_DiagnosticValue.ind_unloading_stopper_2_right_in_work_position := inp.io_di.lowerStop[2].ind_2_fwd;
inp.station_DiagnosticValid.ind_unloading_stopper_2_right_in_work_position := festoValid[7];
inp.station_DiagnosticValue.ind_elevator_unloading_area_empty := inp.station_Inputs.b301Valid AND
 NOT inp.io_di.ind_elevator_emptied;
inp.station_DiagnosticValid.ind_elevator_unloading_area_empty := inp.station_Inputs.b301Valid;
inp.station_DiagnosticValue.ind_spacer_barrier_left_in_home_position := inp.io_di.ind_V401_home;
inp.station_DiagnosticValid.ind_spacer_barrier_left_in_home_position := festoValid[2];
inp.station_DiagnosticValue.ind_spacer_barrier_left_in_work_position := inp.io_di.ind_V401_work;
inp.station_DiagnosticValid.ind_spacer_barrier_left_in_work_position := festoValid[2];
inp.station_DiagnosticValue.ind_spacer_barrier_right_in_home_position := inp.io_di.ind_V402_home;
inp.station_DiagnosticValid.ind_spacer_barrier_right_in_home_position := festoValid[2];
inp.station_DiagnosticValue.ind_spacer_barrier_right_in_work_position := inp.io_di.ind_V402_work;
inp.station_DiagnosticValid.ind_spacer_barrier_right_in_work_position := festoValid[2];
inp.station_DiagnosticValue.ind_low_level_of_spacers := inp.io_di.ind_low_level_of_spacers;
inp.station_DiagnosticValid.ind_low_level_of_spacers := festoValid[2];
inp.station_DiagnosticValue.ind_spacer_storage_empty := inp.io_di.ind_spacer_storage_empty;
inp.station_DiagnosticValid.ind_spacer_storage_empty := festoValid[2];
inp.station_DiagnosticValue.ind_robot_axis_7_in_home_position := inp.io_di.ind_axis_7_home;
inp.station_DiagnosticValid.ind_robot_axis_7_in_home_position := festoValid[11];
inp.station_DiagnosticValue.ind_robot_axis_7_in_work_position := inp.io_di.ind_axis_7_work;
inp.station_DiagnosticValid.ind_robot_axis_7_in_work_position := festoValid[11];
inp.station_DiagnosticValue.ind_robot_gripper_1_in_home_position := inp.io_di.gripperHome[2];
inp.station_DiagnosticValid.ind_robot_gripper_1_in_home_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_robot_gripper_1_in_work_position := inp.io_di.gripperWork[2];
inp.station_DiagnosticValid.ind_robot_gripper_1_in_work_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_robot_gripper_2_in_home_position := inp.io_di.gripperHome[3];
inp.station_DiagnosticValid.ind_robot_gripper_2_in_home_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_robot_gripper_2_in_work_position := inp.io_di.gripperWork[3];
inp.station_DiagnosticValid.ind_robot_gripper_2_in_work_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_robot_gripper_3_in_home_position := inp.io_di.gripperHome[4];
inp.station_DiagnosticValid.ind_robot_gripper_3_in_home_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_robot_gripper_3_in_work_position := inp.io_di.gripperWork[4];
inp.station_DiagnosticValid.ind_robot_gripper_3_in_work_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_robot_gripper_4_in_home_position := inp.io_di.gripperHome[5];
inp.station_DiagnosticValid.ind_robot_gripper_4_in_home_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_robot_gripper_4_in_work_position := inp.io_di.gripperWork[5];
inp.station_DiagnosticValid.ind_robot_gripper_4_in_work_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_e67_imm_reject := inp.io_di.ind_e67_imm_reject;
inp.station_DiagnosticValid.ind_e67_imm_reject := inp.robot_Plant.imm.valid AND inp.robot_Plant.imm.mouldOpen;
inp.station_DiagnosticValue.ind_e67_imm_mould_closed := inp.io_di.ind_e67_imm_mould_closed;
inp.station_DiagnosticValid.ind_e67_imm_mould_closed := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_e67_imm_mould_open := inp.io_di.ind_e67_imm_mould_open;
inp.station_DiagnosticValid.ind_e67_imm_mould_open := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_e67_imm_mould_in_intermediate_position := inp.io_di.ind_e67_imm_mould_in_intermediate_position;
inp.station_DiagnosticValid.ind_e67_imm_mould_in_intermediate_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_e67_imm_operation_with_robot_enabled := inp.io_di.ind_e67_imm_operation_with_robot_enabled;
inp.station_DiagnosticValid.ind_e67_imm_operation_with_robot_enabled := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_e67_imm_ejector_in_back_position := inp.io_di.ind_e67_imm_ejector_in_back_position;
inp.station_DiagnosticValid.ind_e67_imm_ejector_in_back_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_e67_imm_ejector_in_forward_position := inp.io_di.ind_e67_imm_ejector_in_forward_position;
inp.station_DiagnosticValid.ind_e67_imm_ejector_in_forward_position := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_e67_imm_core_1_in_position_1 := inp.io_di.ind_e67_imm_core_1_in_position_1;
inp.station_DiagnosticValid.ind_e67_imm_core_1_in_position_1 := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_e67_imm_core_1_in_position_2 := inp.io_di.ind_e67_imm_core_1_in_position_2;
inp.station_DiagnosticValid.ind_e67_imm_core_1_in_position_2 := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_e67_imm_core_2_in_position_1 := inp.io_di.ind_e67_imm_core_2_in_position_1;
inp.station_DiagnosticValid.ind_e67_imm_core_2_in_position_1 := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_e67_imm_core_2_in_position_2 := inp.io_di.ind_e67_imm_core_2_in_position_2;
inp.station_DiagnosticValid.ind_e67_imm_core_2_in_position_2 := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_button_open_close_spacer_storage := inp.io_di.ind_button_open_close_spacer_storage;
inp.station_DiagnosticValid.ind_button_open_close_spacer_storage := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_button_open_close_robot_cell_doors := inp.io_di.ind_button_open_close_robot_cell_doors;
inp.station_DiagnosticValid.ind_button_open_close_robot_cell_doors := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_button_samples := inp.io_di.ind_button_samples;
inp.station_DiagnosticValid.ind_button_samples := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_button_stop_process := inp.io_di.ind_button_stop_process;
inp.station_DiagnosticValid.ind_button_stop_process := GVL_Station.PhysicalStopValid;
inp.station_DiagnosticValue.ind_button_start_process := inp.io_di.ind_button_start_process;
inp.station_DiagnosticValid.ind_button_start_process := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_button_container_ready := inp.io_di.ind_button_container_ready;
inp.station_DiagnosticValid.ind_button_container_ready := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_button_start_emptying_process := inp.io_di.ind_button_start_emptying_process;
inp.station_DiagnosticValid.ind_button_start_emptying_process := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_robot_cell_doors_closed := inp.io_di.ind_robot_cell_doors_closed;
inp.station_DiagnosticValid.ind_robot_cell_doors_closed := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_robot_cell_doors_locked := inp.io_di.ind_robot_cell_doors_locked;
inp.station_DiagnosticValid.ind_robot_cell_doors_locked := cfg.robot_stationIoBound AND inp.io_di.doorLockStatusValid;
inp.station_DiagnosticValue.ind_spacer_storage_robot_side_doors_opening_permission := inp.io_di.ind_spacer_storage_robot_side_doors_opening_permission;
inp.station_DiagnosticValid.ind_spacer_storage_robot_side_doors_opening_permission := cfg.robot_stationIoBound;
inp.station_DiagnosticValue.ind_spacer_storage_operator_side_doors_opening_permission := inp.io_di.ind_spacer_storage_operator_side_doors_opening_permission;
inp.station_DiagnosticValid.ind_spacer_storage_operator_side_doors_opening_permission := cfg.robot_stationIoBound;

(* Start przytrzymany podczas utraty ważności wymaga zwolnienia po jej powrocie. *)
IF NOT cfg.robot_stationIoBound OR inp.robot_Plant.physicalStop THEN
 startInputArmed := FALSE;
ELSIF NOT inp.io_di.ind_button_start_process THEN
 startInputArmed := TRUE;
END_IF;
inp.io_di.ind_button_start_process := startInputArmed AND inp.io_di.ind_button_start_process;

(* Status GIATV pochodzi z poprzedniego wywołania. Bieżące dane skanera
   odbierają ważność już przed arbitrażem wyjść, również dla V201–V203. *)
inp.drive := driveAdapter.Feedback;
inp.drive.commHealthy := inp.drive.commHealthy AND GVL_Robot.vfdCommHealthy;
inp.drive.valid := inp.drive.valid AND inp.drive.commHealthy AND GVL_Station.DriveFrequencyValid;
inp.drive.actualHz := INT_TO_REAL(WORD_TO_INT(GVL_IO.di.ATV320_currentFreq)) / 10.0;
vijeoRead(Hmi := hmiRuntime);
station(Cfg := cfg, Inp := inp, Context := GVL_RobotRetain.Context,
 Proposal := GVL_Robot.Proposal, Hmi := hmiRuntime);
GVL_Robot.Sts := station.Outp.robot_Sts;
GVL_Robot.Tx := station.Outp.robot_Tx;
GVL_Robot.storageOut := station.Outp.robot_storageOut;
GVL_Robot.singleUnloadReady := station.Outp.robot_singleUnloadReady;
GVL_Robot.singleUnloadRequest := station.Outp.robot_singleUnloadRequest;
GVL_Station.Io := station.Outp.station_Io;
GVL_Station.Alarms := station.Outp.station_Alarms;
GVL_Station.Coils := station.Outp.station_Coils;
GVL_Station.LocalRestartRequired := station.Outp.station_LocalRestartRequired;
GVL_Station.Transport := station.Outp.station_Transport;
GVL_Station.DrainStatus := station.Outp.station_DrainStatus;
GVL_Station.Material := station.Outp.station_Material;
GVL_Station.V201Out := station.Outp.station_V201Out;
GVL_Station.V202Out := station.Outp.station_V202Out;
GVL_Station.LowerStopOut := station.Outp.station_LowerStopOut;
GVL_IO.dout := station.Outp.io_dout;
GVL_HMI.hmiStatus := station.Outp.hmi_hmiStatus;
GVL_Robot.Drain := station.Outp.drain;
GVL_Station.ReconcileRequired := station.Outp.reconcileRequired;
driveAdapter(Cmd := station.Outp.drive, MappingVerified := GVL_Station.ElevatorCfgVerified,
 CommHealthy := GVL_Robot.vfdCommHealthy, FrequencyValid := GVL_Station.DriveFrequencyValid,
 ActualHz := inp.drive.actualHz);
vijeoPublish(
    Hmi := hmiRuntime,
    Io := station.Outp.hmi_hmiIo,
    ReloadedStation := station.Outp.hmi_reloadedStation);
PRG_IO_Write();
