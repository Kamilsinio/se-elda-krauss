TYPE ST_StationParametersStatus :
STRUCT
    actual : ARRAY[1..4] OF ST_StationParameterSet;
    revision : ARRAY[1..4] OF UINT;
    reason : UINT;
    applied : BOOL;
    canApply : ARRAY[1..4] OF BOOL;
    applyReason : ARRAY[1..4] OF UINT;
END_STRUCT
END_TYPE
