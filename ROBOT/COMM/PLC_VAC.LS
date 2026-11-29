/PROG PLC_VAC
/ATTR
OWNER = MNEDITOR;
COMMENT = "Podcisnienie";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  F[721:TxVac1WazCmd]=(F[657:CmdVac1WazCmd] AND F[752:KomendyDozw]) ;
   2:  F[722:TxVac1Trzymaj]=(F[658:CmdVac1Trzymaj] AND F[752:KomendyDozw]) ;
   3:  F[724:TxVac2WazCmd]=(F[660:CmdVac2WazCmd] AND F[752:KomendyDozw]) ;
   4:  F[725:TxVac2Trzymaj]=(F[661:CmdVac2Trzymaj] AND F[752:KomendyDozw]) ;
   5:  F[727:TxVac3WazCmd]=(F[663:CmdVac3WazCmd] AND F[752:KomendyDozw]) ;
   6:  F[728:TxVac3Trzymaj]=(F[664:CmdVac3Trzymaj] AND F[752:KomendyDozw]) ;
   7:  F[730:TxVac4WazCmd]=(F[666:CmdVac4WazCmd] AND F[752:KomendyDozw]) ;
   8:  F[731:TxVac4Trzymaj]=(F[667:CmdVac4Trzymaj] AND F[752:KomendyDozw]) ;
   9:  F[733:TxVac5WazCmd]=(F[669:CmdVac5WazCmd] AND F[752:KomendyDozw]) ;
  10:  F[734:TxVac5Trzymaj]=(F[670:CmdVac5Trzymaj] AND F[752:KomendyDozw]) ;
/POS
/END
