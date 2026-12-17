/PROG PLC_SMPL
/ATTR
OWNER = MNEDITOR;
COMMENT = "Obsluga probek";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  IF (!F[745:SesjaWazna]),R[143:StanProbek]=(0) ;
   2:  IF ((R[143:StanProbek]=0) AND F[745:SesjaWazna] AND F[576:RxProbkiReq]),R[144:WynikProbek]=(10) ;
   3:  IF ((R[143:StanProbek]=0) AND F[745:SesjaWazna] AND F[576:RxProbkiReq]),R[143:StanProbek]=(10) ;
   4:  IF ((R[143:StanProbek]=10) AND !F[576:RxProbkiReq]),R[143:StanProbek]=(0) ;
   5:  IF ((R[143:StanProbek]=10) AND F[655:CmdProbkiACK] AND (R[103:CmdProbkiWynik]<>1) AND (R[103:CmdProbkiWynik]<>2)),R[144:WynikProbek]=(904) ;
   6:  IF ((R[143:StanProbek]=10) AND F[655:CmdProbkiACK] AND (R[103:CmdProbkiWynik]=1)),R[145:DecyzjaProb]=(1) ;
   7:  IF ((R[143:StanProbek]=10) AND F[655:CmdProbkiACK] AND (R[103:CmdProbkiWynik]=1)),R[144:WynikProbek]=(20) ;
   8:  IF ((R[143:StanProbek]=10) AND F[655:CmdProbkiACK] AND (R[103:CmdProbkiWynik]=1)),R[143:StanProbek]=(20) ;
   9:  IF ((R[143:StanProbek]=10) AND F[655:CmdProbkiACK] AND (R[103:CmdProbkiWynik]=2)),R[145:DecyzjaProb]=(2) ;
  10:  IF ((R[143:StanProbek]=10) AND F[655:CmdProbkiACK] AND (R[103:CmdProbkiWynik]=2)),R[144:WynikProbek]=(30) ;
  11:  IF ((R[143:StanProbek]=10) AND F[655:CmdProbkiACK] AND (R[103:CmdProbkiWynik]=2)),R[143:StanProbek]=(20) ;
  12:  F[655:CmdProbkiACK]=(OFF) ;
  13:  IF ((R[143:StanProbek]=20) AND !F[576:RxProbkiReq]),R[143:StanProbek]=(0) ;
  14:  F[719:TxProbkiACK]=((R[143:StanProbek]=20) AND F[745:SesjaWazna]) ;
/POS
/END
