/PROG PLC_TEST
/ATTR
OWNER = MNEDITOR;
COMMENT = "Test izolowany";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  ! Zatrzymaj SVC i BG ;
   2:  CALL PLC_INIT ;
   3:  F[738:MapaOdebr]=(ON) ;
   4:  F[736:SerwisON]=(ON) ;
   5:  R[146:CzasGuard_t]=(0) ;
   6:  R[1:MLaczWers]=(2) ;
   7:  F[826:MLaczSyncReq]=(ON) ;
   8:  R[2:MLaczHB]=(1) ;
   9:  R[142:CzasStatus_t]=(1) ;
  10:  CALL PLC_RX ;
  11:  CALL BG_PLC ;
  12:  CALL PLC_SCAN ;
  13:  R[2:MLaczHB]=(2) ;
  14:  R[142:CzasStatus_t]=(2) ;
  15:  CALL PLC_RX ;
  16:  CALL BG_PLC ;
  17:  CALL PLC_SCAN ;
  18:  F[825:MLaczSyncACK]=(ON) ;
  19:  CALL PLC_SCAN ;
  20:  F[826:MLaczSyncReq]=(OFF) ;
  21:  F[825:MLaczSyncACK]=(OFF) ;
  22:  CALL PLC_SCAN ;
  23:  CALL PLC_REC ;
  24:  CALL PLC_SCAN ;
  25:  F[824:MLaczGot]=(ON) ;
  26:  F[830:MProdNoweZez]=(ON) ;
  27:  F[739:ProcesUzbr]=(ON) ;
  28:  R[89:CmdDobreSzt]=(7) ;
  29:  R[90:CmdDobreCykl]=(32768) ;
  30:  R[91:CmdDobreLad]=(65535) ;
  31:  F[629:CmdDobreReq]=(ON) ;
  32:  CALL PLC_SCAN ;
  33:  IF (R[155:DobreStan]<>10),F[753:TestBlad]=(ON) ;
  34:  R[89:CmdDobreSzt]=(99) ;
  35:  CALL PLC_SCAN ;
  36:  IF (R[115:ACKDobreSzt]<>7),F[753:TestBlad]=(ON) ;
  37:  F[804:MDobreACK]=(ON) ;
  38:  CALL PLC_SCAN ;
  39:  IF (R[156:DobreWynik]<>20),F[753:TestBlad]=(ON) ;
  40:  F[804:MDobreACK]=(OFF) ;
  41:  CALL PLC_SCAN ;
  42:  IF (R[155:DobreStan]<>0),F[753:TestBlad]=(ON) ;
  43:  R[146:CzasGuard_t]=(1) ;
  44:  IF (F[753:TestBlad]),R[146:CzasGuard_t]=(900) ;
  45:  F[736:SerwisON]=(OFF) ;
  46:  F[738:MapaOdebr]=(OFF) ;
/POS
/END
