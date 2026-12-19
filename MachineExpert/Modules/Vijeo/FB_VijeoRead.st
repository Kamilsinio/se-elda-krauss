(* Zrzut zadan panelu przed wykonaniem sterownika stacji. *)
FUNCTION_BLOCK FB_VijeoRead
VAR_IN_OUT
    Hmi : ST_RobotHmiV2;
END_VAR
VAR
    i : INT;
    frame : DWORD;
    sequence : UINT;
    lastSequence : UINT;
    advance : UINT;
    lastFrame : DWORD;
    frameChanged : BOOL;
    freshSequence : BOOL;
    validCode : BOOL;
    frameConsistent : BOOL;
    frameWatchdog : TON;
    framePanel : UINT;
    lastPanel : UINT;
    panelCode : UINT;
    buttons : DWORD;
    heldButtons : DWORD;
    newPress : BOOL;
    firstChannel : INT;
    channelCount : INT;
    slot : INT;
    pairCode : DWORD;
    direction : DWORD;
    heartbeatChanged : BOOL;
    lastHeartbeat : UINT;
    heartbeatSeen : BOOL;
    heartbeatWatchdog : TON;
    setupStation : UINT;
END_VAR
Hmi.link.uiHmiHeartbeat := GVL_HMI.hmiV2.link.uiHmiHeartbeat;
Hmi.link.uiActivePanel := GVL_HMI.hmiV2.link.uiActivePanel;
Hmi.link.xArmReq := GVL_HMI.hmiV2.link.xArmReq;
Hmi.cmd := GVL_HMI.hmiV2.cmd;
Hmi.edit := GVL_HMI.hmiV2.edit;

(* Jedna zmienna DINT przenosi jednocześnie ekran, znacznik próbki i bity.
   Działający heartbeat ogólny panelu nie odświeża czasu tej próbki. *)
heartbeatChanged := Hmi.link.uiHmiHeartbeat <> lastHeartbeat;
lastHeartbeat := Hmi.link.uiHmiHeartbeat;
heartbeatSeen := heartbeatSeen OR heartbeatChanged;
heartbeatWatchdog(IN := NOT heartbeatChanged, PT := GVL_Robot.Cfg.hmiTimeout);
GVL_HMI.diManualFrameAck := GVL_HMI.diManualFrame;
frame := TO_DWORD(GVL_HMI.diManualFrameAck);
sequence := TO_UINT(SHR(frame, 23));
Hmi.manualSequence := sequence;
Hmi.manualFrameValid := FALSE;
Hmi.manualSelect := FALSE;
Hmi.manualReset := FALSE;
Hmi.setupApply := 0;
Hmi.setupReload := 0;
panelCode := TO_UINT(SHR(frame, 20) AND 16#7);
buttons := frame AND 16#FFFFF;
framePanel := 0;
firstChannel := 0;
channelCount := 0;
setupStation := 0;
CASE panelCode OF
    1: framePanel := 111; channelCount := 6;
    2: framePanel := 112; channelCount := 5;
    3: framePanel := 113; channelCount := 3;
    4: framePanel := 114; (* Podgląd, tylko próbka neutralna. *)
    5: framePanel := 115; channelCount := 10;
    6: framePanel := 201; channelCount := 4;
    7:
        IF buttons <= 18 THEN
            setupStation := TO_UINT(SHR(buttons, 2));
            IF setupStation = 0 THEN framePanel := 1; ELSE framePanel := 120 + setupStation; END_IF;
        ELSIF buttons = 20 OR buttons = 22 THEN
            (* Panel alarmów ma własną neutralną próbkę i wyłącznie Reset. *)
            framePanel := 3;
        END_IF;
        buttons := buttons AND 3;
        channelCount := 1;
END_CASE;
(* Dopuszczalny jest jeden kanał. Kod 11 oznacza wyłącznie przedmuch V509–V513.
   Taśmy ST.1, ST.3 i sygnały IMM mają tylko kierunek dodatni. *)
validCode := sequence >= 1 AND sequence <= 255 AND framePanel <> 0 AND
    Hmi.link.uiActivePanel = framePanel AND SHR(buttons, channelCount * 2) = 0;
slot := 0;
direction := 0;
FOR i := 1 TO channelCount DO
    pairCode := SHR(buttons, (i - 1) * 2) AND 16#3;
    IF pairCode <> 0 THEN
        IF slot <> 0 OR (pairCode = 3 AND NOT (panelCode = 5 AND i > 5)) OR
           (pairCode <> 1 AND (panelCode = 6 OR (i = 1 AND (panelCode = 1 OR panelCode = 3)))) THEN
            validCode := FALSE;
        END_IF;
        slot := i;
        direction := pairCode;
    END_IF;
END_FOR;

(* Licznik 1..255. Ruch wymaga kolejnej próbki. Neutralna może pominąć
   utracone numery w przód do połowy cyklu. Po wygaśnięciu nadzoru
   synchronizację rozpoczyna wyłącznie nowa neutralna próbka. *)
frameChanged := frame <> lastFrame;
advance := (sequence + 255 - lastSequence) MOD 255;
freshSequence := frameChanged AND sequence >= 1 AND sequence <= 255 AND
    sequence <> TO_UINT(SHR(lastFrame, 23)) AND
    (lastSequence = 0 OR (advance >= 1 AND advance <= 127));
newPress := FALSE;
IF NOT validCode OR NOT heartbeatSeen OR heartbeatWatchdog.Q OR
   GVL_Robot.Cfg.hmiTimeout <= T#0ms OR GVL_Robot.Cfg.manualHoldTimeout <= T#0ms OR
   (frameChanged AND NOT freshSequence) THEN
    frameConsistent := FALSE;
ELSIF freshSequence THEN
    IF buttons = 0 THEN
        frameConsistent := TRUE;
    ELSE
        frameConsistent := frameConsistent AND advance = 1 AND lastPanel = framePanel AND
            (heldButtons = 0 OR heldButtons = buttons);
        newPress := frameConsistent AND heldButtons = 0;
    END_IF;
    IF frameConsistent THEN
        lastPanel := framePanel;
        heldButtons := buttons;
    END_IF;
END_IF;
(* Także odrzucony nacisk zużywa numer. Spóźniona neutralna próbka nie
   może uzbroić jego kopii. Nadzór odświeża tylko zaakceptowana ramka. *)
IF freshSequence THEN lastSequence := sequence; END_IF;
frameWatchdog(IN := NOT (frameChanged AND frameConsistent), PT := GVL_Robot.Cfg.manualHoldTimeout);
lastFrame := frame;
IF frameWatchdog.Q THEN
    frameConsistent := FALSE;
    lastSequence := 0;
END_IF;
Hmi.manualFrameValid := frameConsistent;
FOR i := 1 TO 16 DO
    Hmi.stationManual.positive[i] := FALSE;
    Hmi.stationManual.negative[i] := FALSE;
    Hmi.immManual.positive[i] := FALSE;
    Hmi.immManual.negative[i] := FALSE;
END_FOR;
FOR i := 1 TO 5 DO
    Hmi.manual.cylHome[i] := FALSE;
    Hmi.manual.cylWork[i] := FALSE;
    Hmi.manual.vacValid[i] := FALSE;
    Hmi.manual.vacHold[i] := FALSE;
    Hmi.manual.blowReq[i] := FALSE;
END_FOR;
IF Hmi.manualFrameValid AND slot > 0 THEN
    CASE panelCode OF
        1: IF slot = 1 THEN firstChannel := 1; ELSE firstChannel := slot + 3; END_IF;
        2: IF slot = 1 THEN firstChannel := 2; ELSIF slot = 2 THEN firstChannel := 4;
           ELSE firstChannel := slot + 7; END_IF;
        3: IF slot = 1 THEN firstChannel := 3; ELSE firstChannel := slot + 11; END_IF;
        5: IF slot <= 5 THEN
               Hmi.manual.cylWork[slot] := direction = 1;
               Hmi.manual.cylHome[slot] := direction = 2;
           ELSE
               Hmi.manual.vacValid[slot - 5] := TRUE;
               Hmi.manual.vacHold[slot - 5] := direction = 1;
               Hmi.manual.blowReq[slot - 5] := direction = 3;
           END_IF;
        6: Hmi.immManual.positive[slot] := TRUE;
        7: IF newPress THEN
               IF setupStation = 0 THEN
                   Hmi.manualSelect := framePanel = 1 AND buttons = 1;
                   Hmi.manualReset := buttons = 2;
               ELSIF buttons = 1 THEN
                   Hmi.setupApply := setupStation;
               ELSE
                   Hmi.setupReload := setupStation;
               END_IF;
           END_IF;
    END_CASE;
    IF firstChannel > 0 THEN
        Hmi.stationManual.positive[firstChannel] := direction = 1;
        Hmi.stationManual.negative[firstChannel] := direction = 2;
    END_IF;
END_IF;
GVL_Station.ManualFrameReady := Hmi.manualFrameValid;

(* Wczytaj ustala flage verified i rewizje. Pozostale nastawy ST.4
   pozostaja w buforze PLC, z ktorego korzysta walidacja Zastosuj. *)
FOR i := 1 TO 3 DO
    Hmi.stationEdit[i].sensorStableMs := GVL_HMI.vijeo.stationEdit[i - 1].sensorStableMs;
    Hmi.stationEdit[i].stopDelayMs := GVL_HMI.vijeo.stationEdit[i - 1].stopDelayMs;
    Hmi.stationEdit[i].moveTimeoutMs := GVL_HMI.vijeo.stationEdit[i - 1].moveTimeoutMs;
    Hmi.stationEdit[i].actuatorTimeoutMs := GVL_HMI.vijeo.stationEdit[i - 1].actuatorTimeoutMs;
END_FOR;
Hmi.stationEdit[4].sensorStableMs := GVL_HMI.vijeo.storageEdit.sensorStableMs;
Hmi.stationEdit[4].actuatorTimeoutMs := GVL_HMI.vijeo.storageEdit.actuatorTimeoutMs;
Hmi.stationEdit[2].slowHz := GVL_HMI.vijeo.elevatorSpeedEdit.slowHz;
Hmi.stationEdit[2].fastHz := GVL_HMI.vijeo.elevatorSpeedEdit.fastHz;
