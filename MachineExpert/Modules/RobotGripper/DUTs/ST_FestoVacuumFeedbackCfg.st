TYPE ST_FestoVacuumFeedbackCfg :
STRUCT
    verified : BOOL;
    highByteFirst : BOOL;
    vacuumBelowThreshold : BOOL;
    holdThreshold : INT;
    releaseThreshold : INT;
    statusMask : BYTE;
    statusExpected : BYTE;
    qualityMask : BYTE;
    qualityExpected : BYTE;
END_STRUCT
END_TYPE
