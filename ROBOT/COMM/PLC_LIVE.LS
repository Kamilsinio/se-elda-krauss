/PROG PLC_LIVE
/ATTR
OWNER = MNEDITOR;
COMMENT = "Start serwisu";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  ! Start po konfiguracji ;
   2:  IF (!F[738:MapaOdebr]),JMP LBL[90] ;
   3:  F[737:WariantTEST]=(OFF) ;
   4:  F[736:SerwisON]=(ON) ;
   5:  RUN PLC_SVC ;
   6:  LBL[90] ;
/POS
/END
