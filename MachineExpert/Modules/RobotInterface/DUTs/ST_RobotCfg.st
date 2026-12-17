TYPE ST_RobotCfg :
STRUCT
    link : ST_RobotLinkCfg;
    gripper : ST_RobotGripperCfg;
    hmiTimeout : TIME := T#3s;
    manualHoldTimeout : TIME := T#500ms;
END_STRUCT
END_TYPE
