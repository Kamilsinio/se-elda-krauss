TYPE ST_StationCfg :
STRUCT
    robot_Cfg : ST_RobotCfg;
    robot_stationIoBound : BOOL;
    immCloseVerified : BOOL;
    station_McmStatusCoversGuardLock : BOOL; // Status 07 obejmuje nadzorowany rygiel celi.

    station_IoCfg : ST_StationIoCfg;
    station_AlarmCfg : ST_StationAlarmCfg;
    station_ParameterCfg : ST_StationParameterCfg;
    station_ElevatorCfg : ST_ElevatorPar;
    station_ElevatorCfgVerified : BOOL;

    station_ActuatorReaction : ARRAY[1..10] OF ST_StationActuatorReaction;

END_STRUCT
END_TYPE
