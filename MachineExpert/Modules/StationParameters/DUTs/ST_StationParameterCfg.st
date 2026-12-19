TYPE ST_StationParameterCfg :
STRUCT
    limitsVerified : BOOL := TRUE; // Limity HMI zaakceptowane 19.12.2026.
    minTimeMs : UDINT := 50;
    maxTimeMs : UDINT := 30000;
    maxHz : REAL := 15.0;
END_STRUCT
END_TYPE
