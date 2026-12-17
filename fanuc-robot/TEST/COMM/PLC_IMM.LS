/PROG PLC_IMM
/ATTR
OWNER = MNEDITOR;
COMMENT = "Zadania IMM";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  F[697:TxIMMZWyrzTyl]=(F[633:CmdIMMZWyrzTyl] AND F[752:KomendyDozw]) ;
   2:  F[698:TxIMMZWyrzPrz]=(F[634:CmdIMMZWyrzPrz] AND F[752:KomendyDozw]) ;
   3:  F[699:TxIMMZZamForme]=(F[635:CmdIMMZZ_Forme] AND F[752:KomendyDozw]) ;
   4:  F[700:TxIMMZOtwForme]=(F[636:CmdIMMZO_Forme] AND F[752:KomendyDozw]) ;
/POS
/END
