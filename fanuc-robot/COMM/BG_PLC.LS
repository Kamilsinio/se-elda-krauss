/PROG BG_PLC
/ATTR
OWNER = MNEDITOR;
COMMENT = "Watchdog PLC";
PROTECT = READ_WRITE;
DEFAULT_GROUP = *,*,*,*,*;
CONTROL_CODE = 00000000 00000000;
/MN
   1:  R[129:CzasTeraz_t]=($FAST_CLOCK) ;
   2:  F[744:ZegarOK]=(R[129:CzasTeraz_t]>=R[130:CzasPoprz_t]) ;
   3:  IF (!F[744:ZegarOK]),F[741:HBPLCswiezy]=(OFF) ;
   4:  IF (!F[744:ZegarOK]),F[742:SVCswiezy]=(OFF) ;
   5:  IF (!F[744:ZegarOK]),R[134:HBczas_t]=(R[129:CzasTeraz_t]) ;
   6:  IF (R[52:RxLaczHB]<>R[133:HBPLCpoprz]),R[131:PLCzmiana_t]=(R[129:CzasTeraz_t]) ;
   7:  IF (R[52:RxLaczHB]<>R[133:HBPLCpoprz]),F[741:HBPLCswiezy]=(ON) ;
   8:  R[133:HBPLCpoprz]=(R[52:RxLaczHB]) ;
   9:  IF (R[127:CyklSerwisu]<>R[128:CyklSVCpop]),R[132:SVCzmiana_t]=(R[129:CzasTeraz_t]) ;
  10:  IF (R[127:CyklSerwisu]<>R[128:CyklSVCpop]),F[742:SVCswiezy]=(ON) ;
  11:  R[128:CyklSVCpop]=(R[127:CyklSerwisu]) ;
  12:  F[758:BGswieze]=((R[129:CzasTeraz_t]>=R[142:CzasStatus_t]) AND (R[142:CzasStatus_t]>0)) ;
  13:  F[758:BGswieze]=(F[758:BGswieze] AND (R[129:CzasTeraz_t]-R[142:CzasStatus_t]<R[138:SVCczasMax_t])) ;
  14:  F[758:BGswieze]=(F[758:BGswieze] AND (R[129:CzasTeraz_t]>=R[146:CzasGuard_t]) AND (R[146:CzasGuard_t]>0)) ;
  15:  F[758:BGswieze]=(F[758:BGswieze] AND (R[129:CzasTeraz_t]-R[146:CzasGuard_t]<R[138:SVCczasMax_t])) ;
  16:  F[743:WatchdogOK]=(F[738:MapaOdebr]) ;
  17:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND F[736:SerwisON]) ;
  18:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND F[744:ZegarOK]) ;
  19:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND F[741:HBPLCswiezy]) ;
  20:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND F[742:SVCswiezy]) ;
  21:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND (R[51:RxLaczWers]=2)) ;
  22:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND (R[129:CzasTeraz_t]-R[131:PLCzmiana_t]<R[137:PLCczasMax_t])) ;
  23:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND (R[129:CzasTeraz_t]-R[132:SVCzmiana_t]<R[138:SVCczasMax_t])) ;
  24:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND (R[136:HBokres_t]>0)) ;
  25:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND (R[137:PLCczasMax_t]>R[136:HBokres_t])) ;
  26:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND (R[138:SVCczasMax_t]>0)) ;
  27:  F[743:WatchdogOK]=(F[743:WatchdogOK] AND (!F[756:MainWymag] OR F[758:BGswieze])) ;
  28:  F[754:HBkrok]=(F[736:SerwisON] AND F[738:MapaOdebr] AND F[742:SVCswiezy] AND (R[129:CzasTeraz_t]-R[132:SVCzmiana_t]<R[138:SVCczasMax_t]) AND (R[129:CzasTeraz_t]-R[134:HBczas_t]>=R[136:HBokres_t])) ;
  29:  IF (F[754:HBkrok]),R[135:HBRobot]=((R[135:HBRobot]+1) MOD 65536) ;
  30:  IF (F[754:HBkrok]),R[134:HBczas_t]=(R[129:CzasTeraz_t]) ;
  31:  R[130:CzasPoprz_t]=(R[129:CzasTeraz_t]) ;
  32:  GO[2:LaczHB]=(R[135:HBRobot]) ;
/POS
/END
