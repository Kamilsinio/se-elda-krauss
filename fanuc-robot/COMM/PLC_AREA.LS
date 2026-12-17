/PROG PLC_AREA
/ATTR
OWNER = MNEDITOR;
COMMENT = "Dostep obszarow";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  F[672:TxWindWejReq]=(F[608:CmdWindWejReq] AND F[745:SesjaWazna]) ;
   2:  F[673:TxWindPoza]=(F[609:CmdWindPoza] AND F[745:SesjaWazna]) ;
   3:  F[674:TxZrodWejReq]=(F[610:CmdZrodWejReq] AND F[745:SesjaWazna]) ;
   4:  F[675:TxZrodPoza]=(F[611:CmdZrodPoza] AND F[745:SesjaWazna]) ;
   5:  F[676:TxMagWejReq]=(F[612:CmdMagWejReq] AND F[745:SesjaWazna]) ;
   6:  F[677:TxMagPoza]=(F[613:CmdMagPoza] AND F[745:SesjaWazna]) ;
/POS
/END
