/PROG MC_AXIS7 Macro
/ATTR
OWNER = MNEDITOR;
COMMENT = "Os 7 chwytaka";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  IF (!F[745:SesjaWazna] OR (R[64:RxProdKodBlok]<>610) OR (R[359:MakroChwyt]<>0)),JMP LBL[90] ;
   2:  R[360:MakroCzas]=($FAST_CLOCK) ;
   3:  R[359:MakroChwyt]=(601) ;
   4:  LBL[10] ;
   5:  IF (R[359:MakroChwyt]<>601),JMP LBL[90] ;
   6:  IF ((R[64:RxProdKodBlok]=611) AND F[745:SesjaWazna]),JMP LBL[20] ;
   7:  IF ((R[64:RxProdKodBlok]=619) OR !F[745:SesjaWazna] OR (($FAST_CLOCK<R[360:MakroCzas]) OR ($FAST_CLOCK-R[360:MakroCzas]>=R[139:SYNCmax_t]))),JMP LBL[80] ;
   8:  WAIT   .02(sec) ;
   9:  JMP LBL[10] ;
  10:  LBL[20] ;
  11:  IF (R[359:MakroChwyt]=601),R[359:MakroChwyt]=(0) ;
  12:  JMP LBL[99] ;
  13:  LBL[80] ;
  14:  IF (R[359:MakroChwyt]=601),R[359:MakroChwyt]=(0) ;
  15:  LBL[90] ;
  16:  MESSAGE[Chwytak: brak potwierdzenia] ;
  17:  LBL[99] ;
/POS
/END
