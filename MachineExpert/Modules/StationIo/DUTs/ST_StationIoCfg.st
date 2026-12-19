TYPE ST_StationIoCfg :
STRUCT
    configured : BOOL := TRUE; // Odbiór mapy I/O Festo oraz lokalnych KEC1/KEC2, 19.12.2026.
    stable : TIME := T#50ms; // Uzgodniona filtracja obecności, 19.12.2026.
    required : ARRAY[1..12] OF BOOL;
END_STRUCT
END_TYPE
