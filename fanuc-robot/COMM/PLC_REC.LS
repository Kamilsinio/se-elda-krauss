/PROG PLC_REC
/ATTR
OWNER = MNEDITOR;
COMMENT = "Recovery lacza";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  IF (R[126:StanLacza]<>30),JMP LBL[90] ;
   2:  F[751:BladProto]=(OFF) ;
   3:  F[740:ZadRecLacza]=(ON) ;
   4:  LBL[90] ;
/POS
/END
