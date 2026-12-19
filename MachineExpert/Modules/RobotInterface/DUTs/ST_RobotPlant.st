(* PLC v2; brak przypisania sprzetowego. *)
TYPE ST_RobotPlant :
STRUCT
(* Wszystkie TRUE wymagaja rzeczywistego zrodla lub jawnej proby offline. *)
    safetyValid : BOOL;
    safetyOK : BOOL;
    processOK : BOOL;
    mappingVerified : BOOL;
    retentionVerified : BOOL := TRUE; // Uruchamiający potwierdził zachowanie Context po restarcie M241, 19.12.2026.
    contextRestored : BOOL;
    stationCommandComplete : BOOL;
    stationCommandReason : UINT;
    stationCommandText : STRING[80];
    stationRecoveryRequired : BOOL;
    physicalStart : BOOL;
    physicalStop : BOOL;
    physicalStopSignal : BOOL;
    sampleButton : BOOL;
    transferBusy : BOOL;
    transfersConfirmedIdle : BOOL;
    manualGripperHandover : BOOL;
    stationEmptyConfirmed : BOOL;
    robotContextConfirmed : BOOL;
    loadsConfirmed : BOOL;
    cyclesConfirmed : BOOL;
    sourceEmptyConfirmed : BOOL;
    critical : BOOL;
    warning : BOOL;
    taskDone : ARRAY[1..10] OF BOOL;
    areas : ARRAY[1..3] OF ST_RobotAreaIn;
    cylinders : ARRAY[1..5] OF ST_RobotCylinderIn;
    vacuum : ARRAY[1..5] OF ST_RobotVacuumIn;
    imm : ST_RobotImmIn;
    physicalIdle : BOOL;
    stationIdleConfirmed : BOOL; // Controller: postoj stacji i brak aktualnych zadan Manual.
    stationRecoveryBlocked : BOOL;
    stationInterlockReason : STRING[80];
END_STRUCT
END_TYPE
