(* PLC v2; brak przypisania sprzetowego. *)
TYPE ST_RobotCylinderIn :
STRUCT
    configured : BOOL := TRUE; // Odbiór przypisań siłowników ST.4 i ST.5, 19.12.2026.
    valid : BOOL;
    atHome : BOOL;
    atWork : BOOL;
    homeAllowed : BOOL;
    workAllowed : BOOL;
    lossPolicyVerified : BOOL := TRUE; // Po utracie zgody obie cewki wyłączone.
    lossHome : BOOL;
    lossWork : BOOL;
END_STRUCT
END_TYPE
