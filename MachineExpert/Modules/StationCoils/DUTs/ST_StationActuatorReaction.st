TYPE ST_StationActuatorReaction :
STRUCT
    configured : BOOL := TRUE; // Wszystkie grupy: przy utracie zgody, usterce i zwolnieniu gestu obie cewki wyłączone.
    onLoss : ST_StationCoil;
    onFault : ST_StationCoil;
    onRelease : ST_StationCoil;
END_STRUCT
END_TYPE
