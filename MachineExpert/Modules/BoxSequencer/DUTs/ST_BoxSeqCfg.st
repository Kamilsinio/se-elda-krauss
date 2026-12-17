TYPE ST_BoxSeqCfg :
STRUCT
    tPositionerTimeout : TIME := T#3s; // LEGACY: nieuzywane w v4.
    tRobotAckTimeout   : TIME := T#180s; // LEGACY: nieuzywane w v4.
    tDischargeTimeout  : TIME := T#15s; // LEGACY: nieuzywane w v4.
    tTransferTimeout   : TIME := T#12s; // LEGACY: nieuzywane w v4.
    tElevReturnTimeout : TIME := T#30s; // LEGACY: nieuzywane w v4.
END_STRUCT
END_TYPE
