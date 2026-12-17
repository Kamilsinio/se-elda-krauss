TYPE ST_StationManualIn :
STRUCT

    panel : UINT;
    manual : BOOL;
    idle : BOOL;
    safe : BOOL;

    allowPositive : ARRAY[1..16] OF BOOL;
    allowNegative : ARRAY[1..16] OF BOOL;
    panelOverride : UINT;
    elevatorService : BOOL;
    elevatorServiceAllowed : BOOL;

    frameValid : BOOL;
END_STRUCT
END_TYPE
