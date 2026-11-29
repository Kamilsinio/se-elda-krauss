/PROG BX_EXIT
/ATTR
OWNER = MNEDITOR;
COMMENT = "Zwolnij wybor";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  IF (AR[1]<>1),JMP LBL[990] ;
   2:  IF (R[331:WybranyMain]<>1 OR !F[428:BOXPraca] OR F[429:BOXPauza]),JMP LBL[990] ;
   3:  IF (R[331:WybranyMain]<>1),JMP LBL[1006] ;
   4:  IF (R[331:WybranyMain]<>1),JMP LBL[1006] ;
   5:  IF ((R[283:BKrok]<>710) AND (R[283:BKrok]<>720) AND (R[283:BKrok]<>900)),JMP LBL[1006] ;
   6:  IF (F[117:BPartiaPrzyp]),JMP LBL[1006] ;
   7:  IF (R[289:BPozostalo]<>0),JMP LBL[1006] ;
   8:  F[414:ZwolnijBOX]=(ON) ;
   9:  LBL[1006] ;
  10:  LBL[990] ;
/POS
/END
