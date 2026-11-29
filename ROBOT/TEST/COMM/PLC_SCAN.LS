/PROG PLC_SCAN
/ATTR
OWNER = MNEDITOR;
COMMENT = "Cykl komunikacji";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  CALL PLC_RX ;
   2:  CALL PLC_LINK ;
   3:  CALL PLC_CMD ;
   4:  IF (F[751:BladProto] AND (R[126:StanLacza]=40)),CALL PLC_LOST ;
   5:  IF (F[751:BladProto]),CALL PLC_CMD ;
   6:  CALL PLC_TX ;
   7:  R[127:CyklSerwisu]=((R[127:CyklSerwisu]+1) MOD 65536) ;
/POS
/END
