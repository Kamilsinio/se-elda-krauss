TYPE ST_BoxSeqIn :
STRUCT
    TopFlow_OccP3 : BOOL; // LEGACY: nieuzywane w v4.
    TopFlow_StackReadyAtP3 : BOOL; // LEGACY: nieuzywane w v4.
    TopFlow_Busy : BOOL;
    TopFlow_Fault : BOOL; // LEGACY: nieuzywane w v4.
    TopFlow_ElevDeliveredAtP4 : BOOL;
    Elev_AtTop : BOOL;
    Elev_AtBottom : BOOL;
    Elev_AtTarget : BOOL; // LEGACY: nieuzywane w v4.
    Elev_Busy : BOOL;
    Elev_CommandReady : BOOL;
    LoadAtFillPosition : BOOL; // Znany pojemnik na P4, potwierdzona krawedz i postoj osi
    Elev_Fault : BOOL;
    Bottom_CanAccept : BOOL;
    Bottom_Busy : BOOL;
    Bottom_Fault : BOOL;
    Bottom_DischargeDonePulse : BOOL;
    ind_container_in_pos_4 : BOOL;
    PositionerHome : BOOL;
    PositionerWork : BOOL;
    Session : BOOL;
    RobotReserved : BOOL;
    RobotClear : BOOL;
    TaskPicked : BOOL; // LEGACY: nieuzywane w v4.
    TaskPlaced : BOOL;
    TaskFinished : BOOL; // LEGACY: nieuzywane w v4.
    TaskStack : BOOL;
    SourceEmptyConfirmed : BOOL; // LEGACY: nieuzywane w v4.
    Warning : BOOL;
END_STRUCT
END_TYPE
