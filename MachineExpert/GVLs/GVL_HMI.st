(* Interfejs panelu Vijeo. Dane robocze sterownika sa obslugiwane w PRG_Main. *)
{attribute 'qualified_only'}
VAR_GLOBAL
    vijeo     : ST_VijeoExchange;
    hmiIo     : ST_VijeoIoStatus;
    hmiV2     : ST_VijeoHmiV2;
    hmiStatus : ST_HmiStationStatus;

    diManualFrame : DINT; // Zapis całej próbki przycisków przez aktywny panel.
    {attribute 'symbol' := 'read'}
    diManualFrameAck : DINT; // Dokładna próbka odebrana przez PLC; HMI czeka na echo przed kolejną próbką.
    diManualReply : DINT; // Numer odpowiedzi, sekwencja próbki i wynik gestu grupy 7.
    sManualReason : STRING[80];
    uiSetupResult : UINT; // 0 = brak polecenia, 1 = wykonano, 30/50 = odmowa.
END_VAR
