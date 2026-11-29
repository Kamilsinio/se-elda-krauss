/PROG TR_BADSTATE
/ATTR
OWNER = MNEDITOR;
COMMENT = "Blad kroku";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  IF (AR[1]<>2),JMP LBL[990] ;
   2:  IF (R[331:WybranyMain]<>2 OR !F[430:TRAYPraca] OR F[431:TRAYPauza]),JMP LBL[990] ;
   3:  IF (R[331:WybranyMain]<>2),JMP LBL[1011] ;
   4:  IF (R[179:TKrok]<>900),R[200:TKrokPrzerw]=(R[179:TKrok]) ;
   5:  R[97:CmdProdK_Bledu]=(1102) ;
   6:  F[16:TUzgodnijStan]=(ON) ;
   7:  F[759:BlokadaBG]=(ON) ;
   8:  R[179:TKrok]=(900) ;
   9:  LBL[1011] ;
  10:  LBL[990] ;
/POS
/END
