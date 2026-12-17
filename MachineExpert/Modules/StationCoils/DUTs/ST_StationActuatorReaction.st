TYPE ST_StationActuatorReaction :
STRUCT
    configured : BOOL;
    onLoss : ST_StationCoil;
    onFault : ST_StationCoil;
    onRelease : ST_StationCoil;
END_STRUCT
END_TYPE
