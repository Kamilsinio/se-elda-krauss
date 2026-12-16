/PROG MC_HOME Macro
/ATTR
OWNER = MNEDITOR;
COMMENT = "Przejazd HOME";
PROTECT = READ_WRITE;
DEFAULT_GROUP = 1,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  //OVERRIDE=1% ;
   2:  UTOOL_NUM=1 ;
   3:  J P[1:HOME] 100% FINE ;
/POS
P[1:"HOME"]{
   GP1:
    UF : 0, UT : 1,
    J1=     0.000 deg, J2=   -38.977 deg, J3=     20.720 deg,
    J4=     0.000 deg, J5=   -110.720 deg, J6=     0.000 deg
};
/END
