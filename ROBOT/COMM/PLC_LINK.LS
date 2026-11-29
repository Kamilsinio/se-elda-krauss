/PROG PLC_LINK
/ATTR
OWNER = MNEDITOR;
COMMENT = "Sesja i SYNC";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  IF (!F[736:SerwisON] OR !F[743:WatchdogOK] OR ((F[751:BladProto] OR F[759:BlokadaBG]) AND (R[126:StanLacza]=40))),CALL PLC_LOST ;
   2:  IF (!F[736:SerwisON] OR !F[743:WatchdogOK]),JMP LBL[90] ;
   3:  IF ((R[126:StanLacza]=40) AND (F[567:RxLaczSyncReq] OR (F[750:SesjaByla] AND !F[565:RxLaczGot]))),CALL PLC_LOST ;
   4:  F[748:ACK_SYNC]=(F[567:RxLaczSyncReq]) ;
   5:  IF (F[567:RxLaczSyncReq]),F[749:SYNCPLCbyl]=(ON) ;
   6:  IF ((R[126:StanLacza]=0) AND !F[566:RxLaczSyncACK]),R[140:SYNCod_t]=(R[129:CzasTeraz_t]) ;
   7:  IF ((R[126:StanLacza]=0) AND !F[566:RxLaczSyncACK]),R[126:StanLacza]=(10) ;
   8:  F[747:ZadSYNC]=(R[126:StanLacza]=10) ;
   9:  IF ((R[126:StanLacza]=10) AND F[566:RxLaczSyncACK]),R[126:StanLacza]=(20) ;
  10:  F[747:ZadSYNC]=(R[126:StanLacza]=10) ;
  11:  IF ((R[126:StanLacza]=20) AND F[749:SYNCPLCbyl] AND !F[567:RxLaczSyncReq] AND !F[566:RxLaczSyncACK]),R[126:StanLacza]=(30) ;
  12:  F[755:ACK_wszyst0]=(ON) ;
  13:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[541:RxPobrTaACK]) ;
  14:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[542:RxOdlTacACK]) ;
  15:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[540:RxPelTacACK]) ;
  16:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[547:RxPrzeklACK]) ;
  17:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[545:RxDobreACK]) ;
  18:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[546:RxProbkiACK]) ;
  19:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[544:RxWarstwACK]) ;
  20:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[548:RxPelLadACK]) ;
  21:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[543:RxPobrIMACK]) ;
  22:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[607:RxOdrzutACK]) ;
  23:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[578:RxVac1DmACK]) ;
  24:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[584:RxVac2DmACK]) ;
  25:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[590:RxVac3DmACK]) ;
  26:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[596:RxVac4DmACK]) ;
  27:  F[755:ACK_wszyst0]=(F[755:ACK_wszyst0] AND !F[602:RxVac5DmACK]) ;
  28:  IF ((R[126:StanLacza]=30) AND F[740:ZadRecLacza] AND !F[573:RxProdRecovery] AND !F[568:RxProdKrytBlok] AND F[755:ACK_wszyst0] AND !F[576:RxProbkiReq]),R[126:StanLacza]=(40) ;
  29:  F[740:ZadRecLacza]=(OFF) ;
  30:  IF (((R[126:StanLacza]=10) OR (R[126:StanLacza]=20)) AND (R[129:CzasTeraz_t]-R[140:SYNCod_t]>R[139:SYNCmax_t])),R[141:BladLacza]=(902) ;
  31:  IF (((R[126:StanLacza]=10) OR (R[126:StanLacza]=20)) AND (R[129:CzasTeraz_t]-R[140:SYNCod_t]>R[139:SYNCmax_t])),CALL PLC_LOST ;
  32:  F[746:RobotGotow]=((R[126:StanLacza]=40) AND F[743:WatchdogOK] AND !F[751:BladProto] AND !F[759:BlokadaBG]) ;
  33:  F[745:SesjaWazna]=(F[746:RobotGotow] AND F[565:RxLaczGot] AND !F[567:RxLaczSyncReq] AND !F[566:RxLaczSyncACK]) ;
  34:  IF (F[745:SesjaWazna]),F[750:SesjaByla]=(ON) ;
  35:  LBL[90] ;
  36:  IF (!F[745:SesjaWazna] OR F[568:RxProdKrytBlok] OR F[573:RxProdRecovery] OR F[759:BlokadaBG]),F[739:ProcesUzbr]=(OFF) ;
/POS
/END
