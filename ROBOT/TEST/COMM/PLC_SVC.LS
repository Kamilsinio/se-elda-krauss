/PROG PLC_SVC
/ATTR
OWNER = MNEDITOR;
COMMENT = "Serwis PLC";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  ! Jedyna petla obslugi zadan ;
   2:  LBL[1] ;
   3:  CALL PLC_SCAN ;
   4:  WAIT   .02(sec) ;
   5:  IF (F[736:SerwisON]),JMP LBL[1] ;
   6:  CALL PLC_LOST ;
   7:  CALL PLC_CMD ;
   8:  CALL PLC_TX ;
/POS
/END
