TYPE ST_ElevatorOut :
STRUCT
  xRunUp             : BOOL;
  xRunDown           : BOOL;
    Drive : ST_ElevatorDriveCmd;
    xMaintenanceMode : BOOL;
    xMaintenanceToggleAccepted : BOOL;
END_STRUCT
END_TYPE
