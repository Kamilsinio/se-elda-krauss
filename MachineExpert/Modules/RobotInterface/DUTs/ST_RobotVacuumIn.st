(* PLC v2; brak przypisania sprzetowego. *)
TYPE ST_RobotVacuumIn :
STRUCT
    configured : BOOL := TRUE; // V509–V513 odpowiadają AP18–AP22.
    valid : BOOL;
    ok : BOOL;
    onAllowed : BOOL;
    offAllowed : BOOL;
    blowAllowed : BOOL;
    releaseConfirmed : BOOL;
    blowConfigured : BOOL := TRUE; // Potwierdzono ssanie i przedmuch każdego obwodu.
    lossPolicyVerified : BOOL := TRUE; // Uzgodniona polityka PLC wszystkich pięciu obwodów, 19.12.2026.
    holdOnLoss : BOOL := TRUE; // Stop procesowy lub utrata danych FANUC, uzgodnienie 19.12.2026.
END_STRUCT
END_TYPE
