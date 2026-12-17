(* Nastawy sprawdzone przy wymianie cyklicznej FANUC na stanowisku Krauss. *)
TYPE ST_RobotLinkCfg :
STRUCT
    configured : BOOL := TRUE;
    heartbeatPeriod : TIME := T#100ms;
    peerTimeout : TIME := T#1s;
    syncTimeout : TIME := T#5s;
END_STRUCT
END_TYPE
