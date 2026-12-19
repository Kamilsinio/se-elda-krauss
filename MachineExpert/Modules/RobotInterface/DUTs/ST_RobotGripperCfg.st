(* PLC v2; brak przypisania sprzetowego. *)
TYPE ST_RobotGripperCfg :
STRUCT
    stable : TIME := T#50ms;
    motionTimeout : TIME := T#3s;
    vacuumTimeout : TIME := T#2s;
    blowTime : TIME := T#200ms;
    releaseTimeout : TIME := T#2s;
END_STRUCT
END_TYPE
