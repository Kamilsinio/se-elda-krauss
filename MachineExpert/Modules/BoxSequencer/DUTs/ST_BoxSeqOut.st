TYPE ST_BoxSeqOut :
STRUCT
    TopFlow_Enable : BOOL;
    TopFlow_Elev_RequestFeed : BOOL;
    TopFlow_Elev_CanAccept : BOOL;
    TopFlow_StackConsumed : BOOL; // LEGACY: nieuzywane w v4.
    Elev_AutoGo : BOOL;
    Elev_AutoTarget : E_ElevatorTarget;
    Elev_Stop : BOOL;
    Bottom_Enable : BOOL;
    Bottom_DischargeReq : BOOL;
    M7_Extend : BOOL;
    SourceReady : BOOL; // LEGACY: nieuzywane w v4.
    ElevatorReady : BOOL;
    ConsumePicked : BOOL; // LEGACY: nieuzywane w v4.
    ConsumePlaced : BOOL; // LEGACY: nieuzywane w v4.
    ConsumeFinished : BOOL; // LEGACY: nieuzywane w v4.
    ConsumeStack : BOOL;
    NewStackReady : BOOL;
    AutoRunning : BOOL;
END_STRUCT
END_TYPE
