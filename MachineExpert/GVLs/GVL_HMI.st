(* Interfejs panelu Vijeo. Dane robocze sterownika sa obslugiwane w PRG_Main. *)
{attribute 'qualified_only'}
VAR_GLOBAL
    vijeo     : ST_VijeoExchange;
    hmiIo     : ST_VijeoIoStatus;
    hmiV2     : ST_VijeoHmiV2;
    hmiStatus : ST_HmiStationStatus;
    {attribute 'symbol' := 'readwrite'}
    diManualFrame : DINT; // Zapis całej próbki przycisków przez aktywny panel.
    {attribute 'symbol' := 'read'}
    sManualReason : STRING[80];
    {attribute 'symbol' := 'read'}
    uiSetupResult : UINT; // 0 = brak polecenia, 1 = wykonano, 30/50 = odmowa.
END_VAR
