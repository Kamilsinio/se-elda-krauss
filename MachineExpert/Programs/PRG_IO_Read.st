PROGRAM PRG_IO_Read
VAR
    decoder : FB_RobotCodec;
    iEip : INT; // Indeks slowa obrazu EtherNet/IP: 0..39.
    robotImageSeen : BOOL;
    robotHeartbeatChanged : BOOL;
    robotHeartbeatPreviouslySeen : BOOL;
    lastRobotHeartbeat : UINT;
    robotImageTimeout : TON;
    festoDiag : FB_FestoDiagnostics;
    vacuumIndex : INT;
    manualIndex : INT;
    devicePermission : BOOL;
END_VAR
(**************************)	
(********* INPUTS *********)	
(**************************)

(* Assembly 100: bajty wejsc CPX-AP-A-8DI-M8-3P wedlug numeru modulu AP.
   Waznosc danych jest oceniana w PRG_Main i FB_StationIo. *)
GVL_Station.Inputs.gatewayHealthy := FALSE;
IF GVL_Festo.ConnectionId <> 0 AND GVL_Festo.ConnectionId <> GVL_Robot.FanucConnectionId AND
    GVL_Festo.ConnectionId <> GVL_Station.AltivarConnectionId THEN
    GVL_Station.Inputs.gatewayHealthy := EIPSC.EipGetHealth(GVL_Festo.ConnectionId) = 1;
END_IF;
// Health Bit skanera nadzoruje terminowość wymiany; obraz może mieć stałą wartość.
GVL_Station.Inputs.imageFresh := GVL_Station.Inputs.gatewayHealthy AND GVL_Station.Inputs.mappingVerified;
festoDiag(LinkHealthy := GVL_Station.Inputs.gatewayHealthy);

// Indeksy BAT w aplikacji nie są numerami AP.
GVL_Station.Inputs.moduleHealthy[1] := festoDiag.GatewayOk;
GVL_Festo.StorageOutputsHealthy := festoDiag.ModuleHealthy[3];
GVL_Station.Inputs.moduleHealthy[2] := festoDiag.ModuleHealthy[2];
GVL_Station.Inputs.moduleHealthy[3] := festoDiag.ModuleHealthy[10] AND festoDiag.ModuleHealthy[11];
GVL_Station.Inputs.moduleHealthy[4] := festoDiag.ModuleHealthy[5];
GVL_Station.Inputs.moduleHealthy[5] := festoDiag.ModuleHealthy[6];
GVL_Station.Inputs.moduleHealthy[6] := festoDiag.ModuleHealthy[7];
GVL_Station.Inputs.moduleHealthy[7] := festoDiag.ModuleHealthy[8];
GVL_Station.Inputs.moduleHealthy[8] := festoDiag.ModuleHealthy[9];
GVL_Station.Inputs.moduleHealthy[9] := festoDiag.ModuleHealthy[14];
GVL_Station.Inputs.moduleHealthy[10] := festoDiag.ModuleHealthy[13];
GVL_Station.Inputs.moduleHealthy[11] := festoDiag.ModuleHealthy[16] AND festoDiag.ModuleHealthy[17];
GVL_Station.Inputs.moduleHealthy[12] := FALSE; // Brak osobnego BAT401.
FOR vacuumIndex := 1 TO 5 DO
    GVL_Festo.VacuumModuleHealthy[vacuumIndex] := festoDiag.ModuleHealthy[17 + vacuumIndex];
END_FOR;

GVL_Festo.RawDiByModule[2] := GVL_Festo.EipInBytes[0];
GVL_Festo.RawDiByModule[5] := GVL_Festo.EipInBytes[2];
GVL_Festo.RawDiByModule[6] := GVL_Festo.EipInBytes[3];
GVL_Festo.RawDiByModule[7] := GVL_Festo.EipInBytes[4];
GVL_Festo.RawDiByModule[8] := GVL_Festo.EipInBytes[5];
GVL_Festo.RawDiByModule[9] := GVL_Festo.EipInBytes[6];
GVL_Festo.RawDiByModule[13] := GVL_Festo.EipInBytes[9];

(* DI: RAW -> di *)

(* M1 *)
GVL_IO.di.ind_M1_1_fwd := (GVL_Festo.RawDiByModule[6] AND 32) <> 0;
GVL_IO.di.ind_M1_2_fwd := (GVL_Festo.RawDiByModule[6] AND 128) <> 0;
GVL_IO.di.ind_M1_1_bwd := (GVL_Festo.RawDiByModule[6] AND 16) <> 0;
GVL_IO.di.ind_M1_2_bwd := (GVL_Festo.RawDiByModule[6] AND 64) <> 0;

(* M2 *)
GVL_IO.di.ind_M2_1_fwd := (GVL_Festo.RawDiByModule[5] AND 2) <> 0;
GVL_IO.di.ind_M2_2_fwd := (GVL_Festo.RawDiByModule[5] AND 8) <> 0;
GVL_IO.di.ind_M2_1_bwd := (GVL_Festo.RawDiByModule[5] AND 1) <> 0;
GVL_IO.di.ind_M2_2_bwd := (GVL_Festo.RawDiByModule[5] AND 4) <> 0;

(* Containers Pos 1 & 2 *)
GVL_IO.di.ind_container_in_pos_1 := (GVL_Festo.RawDiByModule[7] AND 16) <> 0;
GVL_IO.di.ind_container_in_pos_2 := (GVL_Festo.RawDiByModule[7] AND 32) <> 0;

(* M3 *)
GVL_IO.di.ind_M3_1_fwd := (GVL_Festo.RawDiByModule[5] AND 32) <> 0;
GVL_IO.di.ind_M3_2_fwd := (GVL_Festo.RawDiByModule[5] AND 128) <> 0;
GVL_IO.di.ind_M3_1_bwd := (GVL_Festo.RawDiByModule[5] AND 16) <> 0;
GVL_IO.di.ind_M3_2_bwd := (GVL_Festo.RawDiByModule[5] AND 64) <> 0;

(* M4 & Container Pos 3 *)
GVL_IO.di.ind_M4_1_fwd := (GVL_Festo.RawDiByModule[6] AND 2) <> 0;
GVL_IO.di.ind_M4_2_fwd := (GVL_Festo.RawDiByModule[6] AND 8) <> 0;
GVL_IO.di.ind_M4_1_bwd := (GVL_Festo.RawDiByModule[6] AND 1) <> 0;
GVL_IO.di.ind_M4_2_bwd := (GVL_Festo.RawDiByModule[6] AND 4) <> 0;
GVL_IO.di.ind_container_in_pos_3 := (GVL_Festo.RawDiByModule[7] AND 64) <> 0;

(* M5 *)
GVL_IO.di.ind_M5_1_fwd := (GVL_Festo.RawDiByModule[7] AND 2) <> 0;
GVL_IO.di.ind_M5_2_fwd := (GVL_Festo.RawDiByModule[7] AND 8) <> 0;
GVL_IO.di.ind_M5_1_bwd := (GVL_Festo.RawDiByModule[7] AND 1) <> 0;
GVL_IO.di.ind_M5_2_bwd := (GVL_Festo.RawDiByModule[7] AND 4) <> 0;

(* M6 *)
GVL_IO.di.ind_M6_1_fwd := (GVL_Festo.RawDiByModule[13] AND 2) <> 0;
GVL_IO.di.ind_M6_2_fwd := (GVL_Festo.RawDiByModule[13] AND 8) <> 0;
GVL_IO.di.ind_M6_1_bwd := (GVL_Festo.RawDiByModule[13] AND 1) <> 0;
GVL_IO.di.ind_M6_2_bwd := (GVL_Festo.RawDiByModule[13] AND 4) <> 0;

(* M7 *)
GVL_IO.di.ind_M7_fwd := (GVL_Festo.RawDiByModule[13] AND 32) <> 0;
GVL_IO.di.ind_M7_bwd := (GVL_Festo.RawDiByModule[13] AND 16) <> 0;

(* Elevator *)
GVL_IO.di.ind_elevator_in_top_pos := GVL_IO_RAW.di.ind_elevator_in_top_pos;
GVL_IO.di.ind_elevator_in_intermediate_top_pos := GVL_IO_RAW.di.ind_elevator_in_intermediate_top_pos;
GVL_IO.di.ind_elevator_in_intermediate_bottom_pos := GVL_IO_RAW.di.ind_elevator_in_intermediate_bottom_pos;
GVL_IO.di.ind_elevator_in_bottom_pos := GVL_IO_RAW.di.ind_elevator_in_bottom_pos;
GVL_IO.di.ind_container_in_elevator_position := GVL_IO_RAW.di.ind_container_in_elevator_position;

(* B301: stan elektryczny przed sprawdzeniem polaryzacji. *)
GVL_IO.di.ind_B301_raw := (GVL_Festo.RawDiByModule[9] AND 1) <> 0;

(* Containers Pos 5, 6, 7 *)
GVL_IO.di.ind_container_in_pos_5 := (GVL_Festo.RawDiByModule[9] AND 2) <> 0;
GVL_IO.di.ind_container_in_pos_6 := (GVL_Festo.RawDiByModule[9] AND 4) <> 0;
GVL_IO.di.ind_container_in_pos_7 := (GVL_Festo.RawDiByModule[9] AND 8) <> 0;

(* V301–V304: dwie pary dolnych stoperów. *)
GVL_IO.di.lowerStop[1].ind_1_bwd := (GVL_Festo.RawDiByModule[8] AND 1) <> 0;
GVL_IO.di.lowerStop[1].ind_1_fwd := (GVL_Festo.RawDiByModule[8] AND 2) <> 0;
GVL_IO.di.lowerStop[1].ind_2_bwd := (GVL_Festo.RawDiByModule[8] AND 4) <> 0;
GVL_IO.di.lowerStop[1].ind_2_fwd := (GVL_Festo.RawDiByModule[8] AND 8) <> 0;
GVL_IO.di.lowerStop[2].ind_1_bwd := (GVL_Festo.RawDiByModule[8] AND 16) <> 0;
GVL_IO.di.lowerStop[2].ind_1_fwd := (GVL_Festo.RawDiByModule[8] AND 32) <> 0;
GVL_IO.di.lowerStop[2].ind_2_bwd := (GVL_Festo.RawDiByModule[8] AND 64) <> 0;
GVL_IO.di.lowerStop[2].ind_2_fwd := (GVL_Festo.RawDiByModule[8] AND 128) <> 0;

(* V401/V402 i poziomy magazynu przekładek. *)
GVL_IO.di.ind_V401_home := (GVL_Festo.RawDiByModule[2] AND 1) <> 0;
GVL_IO.di.ind_V401_work := (GVL_Festo.RawDiByModule[2] AND 2) <> 0;
GVL_IO.di.ind_V402_home := (GVL_Festo.RawDiByModule[2] AND 4) <> 0;
GVL_IO.di.ind_V402_work := (GVL_Festo.RawDiByModule[2] AND 8) <> 0;
GVL_IO.di.ind_low_level_of_spacers := (GVL_Festo.RawDiByModule[2] AND 16) <> 0;
GVL_IO.di.ind_spacer_storage_empty := (GVL_Festo.RawDiByModule[2] AND 32) <> 0;

(* Buttons *)
GVL_IO.di.ind_button_open_close_spacer_storage := GVL_IO_RAW.di.ind_button_open_close_spacer_storage;
GVL_IO.di.ind_button_open_close_robot_cell_doors := GVL_IO_RAW.di.ind_button_open_close_robot_cell_doors;
GVL_IO.di.ind_button_samples := GVL_IO_RAW.di.ind_button_samples;
(* PLCSystem. Bity 0 i 1 są zerowane przy usterce I/O wbudowanego lub TM3. *)
GVL_Station.LocalIoHealthy := (PLC_GVL.PLC_R.i_lwSystemFault_1 AND 16#3) = 16#3;
(* Postój procesowy taśm z końcowego wysterowania PLC; sekwencje zachowują zwłoki hamowania. *)
GVL_Station.Inputs.beltsStopped[1] := GVL_Station.LocalIoHealthy AND NOT GVL_IO_RAW.dout.ctrl_turn_on_top_conveyor;
GVL_Station.Inputs.beltsStopped[2] := GVL_Station.LocalIoHealthy AND
    NOT GVL_IO_RAW.dout.ctrl_turn_on_elevator_conveyor_in AND NOT GVL_IO_RAW.dout.ctrl_turn_on_elevator_conveyor_out;
GVL_Station.Inputs.beltsStopped[3] := GVL_Station.LocalIoHealthy AND NOT GVL_IO_RAW.dout.ctrl_turn_on_bottom_conveyor;
GVL_Station.PhysicalStopValid := GVL_Station.StopPolarityVerified AND GVL_Station.LocalIoHealthy AND
    GVL_Robot.stationIoBound;
GVL_IO.di.ind_button_stop_process := GVL_Station.PhysicalStopValid AND
    (GVL_IO_RAW.di.ind_button_stop_process = GVL_Station.StopHighWhenPressed);
GVL_IO.di.ind_button_start_process := GVL_IO_RAW.di.ind_button_start_process;
GVL_IO.di.ind_button_container_ready := GVL_IO_RAW.di.ind_button_container_ready;

GVL_IO.di.ind_button_start_emptying_process := GVL_IO_RAW.di.ind_button_start_emptying_process;

(* KEB1: stany klamki i zezwolenia magazynu. *)
GVL_IO.di.ind_robot_cell_doors_closed := GVL_IO_RAW.di.ind_robot_cell_doors_closed;
GVL_IO.di.doorLockStatusValid := GVL_Station.LocalIoHealthy AND GVL_IO_RAW.di.doorLockStatusValid;
GVL_IO.di.ind_robot_cell_doors_locked := GVL_IO.di.doorLockStatusValid AND GVL_IO_RAW.di.ind_robot_cell_doors_locked;
GVL_IO.di.ind_spacer_storage_robot_side_doors_opening_permission := GVL_IO_RAW.di.ind_spacer_storage_robot_side_doors_opening_permission;
GVL_IO.di.ind_spacer_storage_operator_side_doors_opening_permission := GVL_IO_RAW.di.ind_spacer_storage_operator_side_doors_opening_permission;

(* V501: AP16, oś prosta = HOME. V502–V505: wejścia KEC3. *)
GVL_IO.di.ind_axis_7_home := (GVL_Festo.EipInBytes[11] AND 1) <> 0;
GVL_IO.di.ind_axis_7_work := (GVL_Festo.EipInBytes[11] AND 2) <> 0;
GVL_IO.di.gripperHome[2] := GVL_IO_RAW.di.ind_gripper_1_home;
GVL_IO.di.gripperWork[2] := GVL_IO_RAW.di.ind_gripper_1_work;
GVL_IO.di.gripperHome[3] := GVL_IO_RAW.di.ind_gripper_2_home;
GVL_IO.di.gripperWork[3] := GVL_IO_RAW.di.ind_gripper_2_work;
GVL_IO.di.gripperHome[4] := GVL_IO_RAW.di.ind_gripper_3_home;
GVL_IO.di.gripperWork[4] := GVL_IO_RAW.di.ind_gripper_3_work;
GVL_IO.di.gripperHome[5] := GVL_IO_RAW.di.ind_gripper_4_home;
GVL_IO.di.gripperWork[5] := GVL_IO_RAW.di.ind_gripper_4_work;

(* KF101–KF111: EUROMAP 67. *)
GVL_IO.di.ind_e67_imm_reject := GVL_IO_RAW.di.ind_e67_imm_reject;
GVL_IO.di.ind_e67_imm_mould_closed := GVL_IO_RAW.di.ind_e67_imm_mould_closed;
GVL_IO.di.ind_e67_imm_mould_open := GVL_IO_RAW.di.ind_e67_imm_mould_open;
GVL_IO.di.ind_e67_imm_mould_in_intermediate_position := GVL_IO_RAW.di.ind_e67_imm_mould_in_intermediate_position;
GVL_IO.di.ind_e67_imm_operation_with_robot_enabled := GVL_IO_RAW.di.ind_e67_imm_operation_with_robot_enabled;
GVL_IO.di.ind_e67_imm_ejector_in_back_position := GVL_IO_RAW.di.ind_e67_imm_ejector_in_back_position;
GVL_IO.di.ind_e67_imm_ejector_in_forward_position := GVL_IO_RAW.di.ind_e67_imm_ejector_in_forward_position;
GVL_IO.di.ind_e67_imm_core_1_in_position_1 := GVL_IO_RAW.di.ind_e67_imm_core_1_in_position_1;
GVL_IO.di.ind_e67_imm_core_1_in_position_2 := GVL_IO_RAW.di.ind_e67_imm_core_1_in_position_2;
GVL_IO.di.ind_e67_imm_core_2_in_position_1 := GVL_IO_RAW.di.ind_e67_imm_core_2_in_position_1;
GVL_IO.di.ind_e67_imm_core_2_in_position_2 := GVL_IO_RAW.di.ind_e67_imm_core_2_in_position_2;

(* Gotowość MCM pochodzi z fizycznego KEC2/I13. safetyValid potwierdza przypisanie kanału. *)
GVL_Robot.Plant.mappingVerified := GVL_Robot.stationIoBound AND GVL_Station.Inputs.mappingVerified AND GVL_Robot.Cfg.link.configured;
GVL_Robot.Plant.safetyValid := GVL_Robot.stationIoBound AND GVL_Station.LocalIoHealthy;
GVL_Robot.Plant.safetyOK := GVL_Robot.Plant.safetyValid AND GVL_IO_RAW.di.ind_mcm_ready;
GVL_IO.di.doorDeviceStatusValid := GVL_Station.LocalIoHealthy AND
    (GVL_Robot.stationIoBound OR GVL_IO_RAW.di.doorDeviceStatusValid);
GVL_IO.di.doorDeviceOk := GVL_IO.di.doorDeviceStatusValid AND NOT GVL_IO_RAW.di.ind_robot_cell_door_fault;

// --- ATV320 ---
GVL_Robot.vfdCommHealthy := EIPSC.EipGetHealth(GVL_Station.AltivarConnectionId) = 1;
// Status główny pobiera FB_Elevator z Control_ATV; częstotliwość zostaje diagnostyczna.
GVL_IO.di.ATV320_stsWord := GVL_IO_RAW.di.ATV320_stsWord_ETA3201;
GVL_IO.di.ATV320_currentFreq := GVL_IO_RAW.di.ATV320_currentFrequency_RFR3202;
GVL_Station.DriveFrequencyValid := GVL_Robot.vfdCommHealthy AND GVL_Station.ElevatorCfgVerified;
GVL_IO.di.ATV320_axisExcess := GVL_IO_RAW.di.ATV320_axisExcessError_L4D4004;

(* FANUC -> PLC: 40 WORD ze skanera -> 80 BYTE kodeka v2.
   Little endian: mlodszy bajt slowa pod indeksem parzystym.
   Przepisujemy cala ramke, lacznie z rezerwami; waznosc ocenia diagnostyka linku. *)
FOR iEip := 0 TO 39 DO
    GVL_Robot.RawIn[2 * iEip] :=
        TO_BYTE(WORD_TO_UINT(GVL_Robot.EipInWords[iEip]) AND 255);
    GVL_Robot.RawIn[2 * iEip + 1] :=
        TO_BYTE(SHR(GVL_Robot.EipInWords[iEip], 8));
END_FOR;

decoder(RawIn := GVL_Robot.RawIn);
GVL_Robot.Rx := decoder.Rx;

(* Sama kondycja połączenia nie potwierdza, że BG wysyła nowy obraz. *)
GVL_Robot.ScannerHealthy := FALSE;
IF GVL_Robot.FanucConnectionId <> 0 AND GVL_Robot.FanucConnectionId <> GVL_Station.AltivarConnectionId AND
    GVL_Robot.FanucConnectionId <> GVL_Festo.ConnectionId THEN
    GVL_Robot.ScannerHealthy := EIPSC.EipGetHealth(GVL_Robot.FanucConnectionId) = 1;
END_IF;
robotHeartbeatChanged := robotImageSeen AND GVL_Robot.Rx.link_heartbeat <> lastRobotHeartbeat;
lastRobotHeartbeat := GVL_Robot.Rx.link_heartbeat;
robotImageSeen := GVL_Robot.ScannerHealthy AND GVL_Robot.Rx.link_version = 2 AND
    GVL_Robot.Cfg.link.configured AND GVL_Robot.Cfg.link.heartbeatPeriod > T#0ms AND
    GVL_Robot.Cfg.link.peerTimeout > GVL_Robot.Cfg.link.heartbeatPeriod AND
    GVL_Robot.Cfg.link.syncTimeout > GVL_Robot.Cfg.link.peerTimeout;
robotImageTimeout(IN := robotImageSeen AND NOT robotHeartbeatChanged, PT := GVL_Robot.Cfg.link.peerTimeout);
IF NOT robotImageSeen OR robotImageTimeout.Q THEN
    robotHeartbeatPreviouslySeen := FALSE;
ELSIF robotHeartbeatChanged THEN
    robotHeartbeatPreviouslySeen := TRUE;
END_IF;
GVL_Robot.ImageFresh := robotHeartbeatPreviouslySeen;

(* SPACE_CLEAR: assembly 101, W32.0, FANUC DO[185]. *)
GVL_IO_RAW.di.ind_robot_mould_space_clear := GVL_Robot.ScannerHealthy AND GVL_Robot.ImageFresh AND
    (GVL_Robot.RawIn[64] AND 1) <> 0;

(* Uruchamiający potwierdził brak dodatkowych fizycznych blokad kierunku.
   Wykonawcy nadal sprawdzają strefy, położenia, ważność kanałów i własność ruchu. *)
devicePermission := GVL_Robot.Plant.safetyOK AND GVL_Station.PhysicalStopValid;
FOR manualIndex := 1 TO 16 DO
    GVL_Station.ManualInterlocks.allowPositive[manualIndex] := devicePermission AND NOT GVL_IO.di.ind_button_stop_process;
    GVL_Station.ManualInterlocks.allowNegative[manualIndex] := GVL_Station.ManualInterlocks.allowPositive[manualIndex];
END_FOR;
FOR vacuumIndex := 1 TO 5 DO
    GVL_Robot.Plant.cylinders[vacuumIndex].homeAllowed := devicePermission;
    GVL_Robot.Plant.cylinders[vacuumIndex].workAllowed := devicePermission;
    GVL_Robot.Plant.vacuum[vacuumIndex].onAllowed := devicePermission;
    GVL_Robot.Plant.vacuum[vacuumIndex].offAllowed := devicePermission;
    GVL_Robot.Plant.vacuum[vacuumIndex].blowAllowed := devicePermission;
END_FOR;
GVL_Robot.storageIn.Left.homeAllowed := devicePermission;
GVL_Robot.storageIn.Left.workAllowed := devicePermission;
GVL_Robot.storageIn.Right.homeAllowed := devicePermission;
GVL_Robot.storageIn.Right.workAllowed := devicePermission;
GVL_Robot.Plant.processOK := devicePermission AND GVL_Robot.Plant.mappingVerified AND
    GVL_Station.Inputs.imageFresh AND GVL_Station.DriveFrequencyValid AND GVL_Robot.ScannerHealthy AND GVL_Robot.ImageFresh;
(* Wybrany Manual i aktualny postój FANUC są procesowym przekazaniem chwytaka.
   FB_RobotController sprawdza ponownie postój, rezerwacje i przydział sterowania. *)
GVL_Robot.Plant.manualGripperHandover := devicePermission AND NOT GVL_IO.di.ind_button_stop_process AND
    GVL_Robot.Sts.order.manual AND GVL_Robot.Sts.manualStandstill AND NOT GVL_RobotRetain.Context.withRobot AND
    GVL_Robot.ScannerHealthy AND GVL_Robot.ImageFresh AND GVL_Robot.Rx.production_home AND
    (NOT GVL_Robot.Rx.production_running OR GVL_Robot.Rx.production_operationsSettled) AND
    NOT GVL_Robot.Rx.production_fault AND NOT GVL_Robot.Rx.production_estopActive AND
    NOT GVL_Robot.Rx.production_inputSimulated AND NOT GVL_Robot.Rx.production_outputSimulated;
