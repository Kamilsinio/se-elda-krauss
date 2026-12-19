(* PLC v2; brak przypisania sprzetowego. *)
TYPE ST_RobotImmOut :
STRUCT
mouldClose : BOOL;
    mouldAreaFree : BOOL; // KF201, procesowe potwierdzenie wolnej strefy.
    mouldEntryPermit : BOOL; // Standardowe wejscie FANUC Space Function poza obrazem v2.
    mouldFullOpen : BOOL;
    ejectorBack : BOOL;
    ejectorForward : BOOL;
    withRobot : BOOL;
    standaloneAllowed : BOOL; // KF204, zezwolenie pracy bez robota.
    newCyclePermit : BOOL;
    valid : BOOL;
    reason : UINT;
END_STRUCT
END_TYPE
