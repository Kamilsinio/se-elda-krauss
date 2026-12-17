{attribute 'qualified_only'}
VAR_GLOBAL
 AltivarConnectionId : UINT := 257; // ATV320, połączenie Native Drive Control.
 ElevatorCfg : ST_ElevatorPar;
 ElevatorCfgVerified : BOOL;
 DriveFrequencyValid : BOOL;
 LocalIoHealthy : BOOL; // Stan lokalnych I/O KEB1/TM3 z diagnostyki projektu natywnego.
 StopPolarityVerified : BOOL; // Odbiór rzeczywistego S4 na KEB1/I3.
 StopHighWhenPressed : BOOL; // Stan wejścia wciśniętego S4 po potwierdzeniu polaryzacji.
 PhysicalStopValid : BOOL; // Bieżąca ważność S4 wyliczona w PRG_IO_Read.
 ElevatorServiceMotionPermitted : BOOL; // Osobna zgoda: wolna strefa i postój taśmy windy.
 ElevatorServiceMotionPermitValid : BOOL; // Bieżąca ważność zweryfikowanego źródła zgody.
 B301PolarityVerified : BOOL; // Odbiór fizyczny BAT205 X0.
 B301HighWhenOccupied : BOOL := TRUE; // Wartość używana po potwierdzeniu polaryzacji.
    DiagnosticValue : ST_StationIoValues;
    DiagnosticValid : ST_StationIoValues;
 IoCfg : ST_StationIoCfg;
 Inputs : ST_StationIoIn;
 Io : ST_StationIoStatus;
 AlarmCfg : ST_StationAlarmCfg;
 AlarmInputs : ST_StationAlarmIn;
 Alarms : ST_StationAlarmStatus;
 ParameterCfg : ST_StationParameterCfg;
 Material : ST_StationMaterialStatus;
 Transport : ST_StationTransportStatus;
 DrainStatus : ST_StationDrainStatus;
 ManualInterlocks : ST_StationManualIn;
 LocalFaultPolicyVerified : BOOL; // GAP-08: lokalna usterka ST.1-ST.3, bez globalnego Stop.
 LocalFaultPolicy : ARRAY[1..10] OF ST_StationCoil;
 ManualReleaseVerified : BOOL;
 ManualRelease : ARRAY[1..10] OF ST_StationCoil;
 Coils : ARRAY[1..10] OF ST_StationCoil;
 LocalRestartRequired : ARRAY[1..10] OF BOOL; // R: Reset nie nadaje zgody na ponowny ruch.
 V201Out : ST_StationCoil;
 V202Out : ST_StationCoil;
 LowerStopOut : ARRAY[1..2] OF ST_StationCoil;
 ReconcileRequired : BOOL;
END_VAR
