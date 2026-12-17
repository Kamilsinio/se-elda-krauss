/PROG PLC_CYL
/ATTR
OWNER = MNEDITOR;
COMMENT = "Cele silownikow";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  IF (F[614:CmdV501Home] AND F[615:CmdV501Work]),R[141:BladLacza]=(907) ;
   2:  F[678:TxV501Home]=(F[614:CmdV501Home] AND !F[615:CmdV501Work] AND F[752:KomendyDozw]) ;
   3:  F[679:TxV501Work]=(F[615:CmdV501Work] AND !F[614:CmdV501Home] AND F[752:KomendyDozw]) ;
   4:  IF (F[616:CmdV502Home] AND F[617:CmdV502Work]),R[141:BladLacza]=(907) ;
   5:  F[680:TxV502Home]=(F[616:CmdV502Home] AND !F[617:CmdV502Work] AND F[752:KomendyDozw]) ;
   6:  F[681:TxV502Work]=(F[617:CmdV502Work] AND !F[616:CmdV502Home] AND F[752:KomendyDozw]) ;
   7:  IF (F[618:CmdV503Home] AND F[619:CmdV503Work]),R[141:BladLacza]=(907) ;
   8:  F[682:TxV503Home]=(F[618:CmdV503Home] AND !F[619:CmdV503Work] AND F[752:KomendyDozw]) ;
   9:  F[683:TxV503Work]=(F[619:CmdV503Work] AND !F[618:CmdV503Home] AND F[752:KomendyDozw]) ;
  10:  IF (F[620:CmdV504Home] AND F[621:CmdV504Work]),R[141:BladLacza]=(907) ;
  11:  F[684:TxV504Home]=(F[620:CmdV504Home] AND !F[621:CmdV504Work] AND F[752:KomendyDozw]) ;
  12:  F[685:TxV504Work]=(F[621:CmdV504Work] AND !F[620:CmdV504Home] AND F[752:KomendyDozw]) ;
  13:  IF (F[622:CmdV505Home] AND F[623:CmdV505Work]),R[141:BladLacza]=(907) ;
  14:  F[686:TxV505Home]=(F[622:CmdV505Home] AND !F[623:CmdV505Work] AND F[752:KomendyDozw]) ;
  15:  F[687:TxV505Work]=(F[623:CmdV505Work] AND !F[622:CmdV505Home] AND F[752:KomendyDozw]) ;
/POS
/END
