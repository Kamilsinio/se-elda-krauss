(* Odczyt diagnostyki CPX-AP-A-EP niezależny od cyklicznych Assembly 100/101. *)
FUNCTION_BLOCK FB_FestoDiagnostics
VAR_INPUT
    LinkHealthy : BOOL;
END_VAR
VAR_OUTPUT
    Valid : BOOL;
    GatewayOk : BOOL;
    ModuleHealthy : ARRAY[1..22] OF BOOL;
END_VAR
VAR
    exchange : EIPSC.EipDataExch;
    target : EIPSC.TCP_ADDR;
    pollTimer : TON;
    requestTimer : TON;
    freshnessTimer : TON;
    request : BOOL;
    pending : BOOL;
    received : BOOL;
    moduleIndex : INT;
    entryIndex : INT;
    offset : INT;
    dataSize : INT;
    seen : ARRAY[1..22] OF BOOL;
END_VAR

target.A := 10;
target.B := 0;
target.C := 1;
target.D := 41;
target.port := 44818;

pollTimer(IN := LinkHealthy AND NOT request, PT := T#250ms);
request := pollTimer.Q AND NOT exchange.q_xBusy AND NOT pending;
requestTimer(IN := pending, PT := T#1s);
IF request THEN pending := TRUE; END_IF;
exchange(i_xExecute := request, i_xAbort := NOT LinkHealthy OR requestTimer.Q,
    i_xMsgType := FALSE, i_adTargetIP := target,
    i_byService := 16#0E, i_dwClass := 4, i_dwInstance := 129, i_dwAttribute := 3,
    i_dwMember := 16#FFFFFFFF, i_wTagSize := 0, i_wDataSize := 0);

received := FALSE;
IF NOT LinkHealthy OR requestTimer.Q OR exchange.q_xError OR exchange.q_xAborted THEN
    pending := FALSE;
    Valid := FALSE;
ELSIF pending AND exchange.q_xDone THEN
    pending := FALSE;
    dataSize := TO_INT(exchange.q_wDataSize);
    Valid := (dataSize >= 24) AND (dataSize <= 1000) AND ((dataSize - 12) MOD 12 = 0);
    GatewayOk := FALSE;
    FOR moduleIndex := 1 TO 22 DO
        seen[moduleIndex] := FALSE;
        ModuleHealthy[moduleIndex] := FALSE;
    END_FOR;
    IF Valid THEN
        // Bit 0 stanu zbiorczego oznacza trwający zapis konfiguracji.
        Valid := (exchange.q_abyResponseData[0] AND 1) = 0;
        FOR entryIndex := 0 TO (dataSize - 12) / 12 - 1 DO
            offset := 12 + entryIndex * 12;
            moduleIndex := TO_INT(exchange.q_abyResponseData[offset]);
            IF (moduleIndex >= 1) AND (moduleIndex <= 22) THEN
                IF seen[moduleIndex] THEN Valid := FALSE; END_IF;
                seen[moduleIndex] := TRUE;
                // Bit 0 stanu = dostępny; pozostałe bity oznaczają diagnostykę.
                ModuleHealthy[moduleIndex] := (exchange.q_abyResponseData[offset + 4] = 1) AND
                    ((exchange.q_abyResponseData[offset + 5] OR exchange.q_abyResponseData[offset + 6] OR
                      exchange.q_abyResponseData[offset + 7]) = 0);
            END_IF;
        END_FOR;
        GatewayOk := ModuleHealthy[1];
    END_IF;
    received := Valid;
END_IF;

freshnessTimer(IN := Valid AND NOT received, PT := T#1s);
IF freshnessTimer.Q THEN Valid := FALSE; END_IF;
IF NOT Valid THEN
    GatewayOk := FALSE;
    FOR moduleIndex := 1 TO 22 DO ModuleHealthy[moduleIndex] := FALSE; END_FOR;
END_IF;
