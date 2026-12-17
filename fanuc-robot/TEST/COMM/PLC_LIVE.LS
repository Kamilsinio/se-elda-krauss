/PROG PLC_LIVE
/ATTR
OWNER = MNEDITOR;
COMMENT = "Start serwisu";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  JMP LBL[90] ;
   2:  ! Start po konfiguracji ;
   3:  IF (!F[738:MapaOdebr]),JMP LBL[90] ;
   4:  F[737:WariantTEST]=(OFF) ;
   5:  F[736:SerwisON]=(ON) ;
   6:  RUN PLC_SVC ;
   7:  LBL[90] ;
/POS
/END
