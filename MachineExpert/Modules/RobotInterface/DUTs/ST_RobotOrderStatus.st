(* PLC v2; brak przypisania sprzetowego. *)
TYPE ST_RobotOrderStatus :
STRUCT
manual : BOOL;
    running : BOOL;
    productionConfirmed : BOOL;
    starting : BOOL;
    startupInterrupted : BOOL;
    physicalStopRequested : BOOL;
    physicalStartAccepted : BOOL;
    stopping : BOOL;
    stopped : BOOL;
    newPermit : BOOL;
    finishPermit : BOOL;
    canStart : BOOL;
    startToken : UINT;
    startAccepted : BOOL;
    settled : BOOL;
    reason : UINT;
    canPause : BOOL;
    canResume : BOOL;
    pausePending : BOOL;
    paused : BOOL;
END_STRUCT
END_TYPE
