TYPE ST_TraySeqCfg :
STRUCT
    uiTraysInStack     : UINT := 8; // LEGACY: nieuzywane w v4.
    tPositionerTimeout : TIME := T#3s; // LEGACY: nieuzywane w v4.
    tRobotAckTimeout   : TIME := T#120s; // LEGACY: nieuzywane w v4.
    tP4ConfirmTimeout  : TIME := T#2s;   // timeout potwierdzenia P4 po sygnale robota
    tDischargeTimeout  : TIME := T#15s; // LEGACY: nieuzywane w v4.
    tElevReturnTimeout : TIME := T#30s; // LEGACY: nieuzywane w v4.
END_STRUCT
END_TYPE
