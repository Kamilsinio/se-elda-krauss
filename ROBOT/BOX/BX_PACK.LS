/PROG BX_PACK
/ATTR
OWNER = MNEDITOR;
COMMENT = "Pusty nosnik";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  IF (AR[1]<>1),JMP LBL[990] ;
   2:  IF (R[331:WybranyMain]<>1 OR !F[428:BOXPraca] OR F[429:BOXPauza]),JMP LBL[990] ;
   3:  IF (R[331:WybranyMain]<>1),JMP LBL[1038] ;
   4:  IF (R[284:BKrokWybrany]=200),JMP LBL[1035] ;
   5:  IF (R[284:BKrokWybrany]=210),JMP LBL[1036] ;
   6:  IF (R[331:WybranyMain]<>1),JMP LBL[1039] ;
   7:  IF (R[283:BKrok]<>900),R[304:BKrokPrzerw]=(R[283:BKrok]) ;
   8:  R[97:CmdProdK_Bledu]=(1102) ;
   9:  F[116:BUzgodnijStan]=(ON) ;
  10:  F[759:BlokadaBG]=(ON) ;
  11:  R[283:BKrok]=(900) ;
  12:  LBL[1039] ;
  13:  JMP LBL[1038] ;
  14:  LBL[1035] ;
  15:  ! Przygotuj pusty nosnik ;
  16:  R[102:CmdProdC_kaKod]=(60) ;
  17:  IF ((F[574:RxProdStop] OR F[569:RxProdKo_cZlec]) AND F[562:RxIMMRozlicz] AND (R[63:RxIMMNie_zlicz]=0)),R[283:BKrok]=(700) ;
  18:  IF (R[283:BKrok]=700),JMP LBL[1038] ;
  19:  IF (F[503:RxWindWaz] AND F[502:RxWindGot]),R[283:BKrok]=(210) ;
  20:  JMP LBL[1038] ;
  21:  LBL[1036] ;
  22:  R[293:BNrLadunku]=(R[66:RxProdLad]) ;
  23:  F[119:BNosnikGotow]=(ON) ;
  24:  R[283:BKrok]=(10) ;
  25:  JMP LBL[1038] ;
  26:  IF (R[97:CmdProdK_Bledu]=0),R[97:CmdProdK_Bledu]=(1900) ;
  27:  F[116:BUzgodnijStan]=(ON) ;
  28:  R[283:BKrok]=(900) ;
  29:  LBL[1038] ;
  30:  LBL[990] ;
/POS
/END
