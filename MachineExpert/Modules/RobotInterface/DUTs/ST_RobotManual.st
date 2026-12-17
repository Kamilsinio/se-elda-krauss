TYPE ST_RobotManual :
STRUCT

    cylHome : ARRAY[1..5] OF BOOL;
    cylWork : ARRAY[1..5] OF BOOL;
    vacValid : ARRAY[1..5] OF BOOL;
    vacHold : ARRAY[1..5] OF BOOL;
    blowReq : ARRAY[1..5] OF BOOL;

END_STRUCT
END_TYPE
