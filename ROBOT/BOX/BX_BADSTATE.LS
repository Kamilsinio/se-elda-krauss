/PROG BX_BADSTATE
/ATTR
OWNER = MNEDITOR;
COMMENT = "Blad kroku";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  IF (AR[1]<>1),JMP LBL[990] ;
   2:  IF (R[331:WybranyMain]<>1 OR !F[428:BOXPraca] OR F[429:BOXPauza]),JMP LBL[990] ;
   3:  IF (R[331:WybranyMain]<>1),JMP LBL[1011] ;
   4:  IF (R[283:BKrok]<>900),R[304:BKrokPrzerw]=(R[283:BKrok]) ;
   5:  R[97:CmdProdK_Bledu]=(1102) ;
   6:  F[116:BUzgodnijStan]=(ON) ;
   7:  F[759:BlokadaBG]=(ON) ;
   8:  R[283:BKrok]=(900) ;
   9:  LBL[1011] ;
  10:  LBL[990] ;
/POS
/END
