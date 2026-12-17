/PROG TR_EXIT
/ATTR
OWNER = MNEDITOR;
COMMENT = "Zwolnij wybor";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  IF (AR[1]<>2),JMP LBL[990] ;
   2:  IF (R[331:WybranyMain]<>2 OR !F[430:TRAYPraca] OR F[431:TRAYPauza]),JMP LBL[990] ;
   3:  IF (R[331:WybranyMain]<>2),JMP LBL[1005] ;
   4:  IF (R[331:WybranyMain]<>2),JMP LBL[1005] ;
   5:  IF ((R[179:TKrok]<>710) AND (R[179:TKrok]<>720) AND (R[179:TKrok]<>900)),JMP LBL[1005] ;
   6:  IF (F[17:TPartiaPrzyp]),JMP LBL[1005] ;
   7:  IF (R[185:TPozostalo]<>0),JMP LBL[1005] ;
   8:  F[415:ZwolnijTRAY]=(ON) ;
   9:  LBL[1005] ;
  10:  LBL[990] ;
/POS
/END
