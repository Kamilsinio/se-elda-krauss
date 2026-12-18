(* Zrzut zadan panelu przed wykonaniem sterownika stacji. *)
FUNCTION_BLOCK FB_VijeoRead
VAR_IN_OUT
    Hmi : ST_RobotHmiV2;
END_VAR
VAR
    i : INT;
    frame : DWORD;
    sequence : BYTE;
    lastSequence : BYTE;
    lastFrame : DWORD;

    frameChanged : BOOL;
    frameConsistent : BOOL;
    frameWatchdog : TON;
    framePanel : UINT;
    panelCode : UINT;
    buttons : DWORD;
    firstChannel : INT;
    channelCount : INT;
    direction : DWORD;
    heartbeatChanged : BOOL;
    lastHeartbeat : UINT;
    heartbeatSeen : BOOL;
    heartbeatWatchdog : TON;
    actionReleased : BOOL;
    actionPanel : UINT;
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
frame := TO_DWORD(GVL_HMI.diManualFrame);
sequence := TO_BYTE(SHR(frame, 23));
Hmi.manualFrameValid := FALSE;
Hmi.manualSelect := FALSE;
Hmi.manualReset := FALSE;
Hmi.setupApply := 0;
Hmi.setupReload := 0;
frameChanged := sequence <> lastSequence AND sequence <> 0;
IF frameChanged THEN
    lastSequence := sequence;
    lastFrame := frame;
    frameConsistent := TRUE;
ELSIF frame <> lastFrame THEN
    frameConsistent := FALSE;
END_IF;
frameWatchdog(IN := NOT frameChanged, PT := GVL_Robot.Cfg.manualHoldTimeout);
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
    4: framePanel := 114; channelCount := 2;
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
Hmi.manualFrameValid := frameConsistent AND GVL_HMI.diManualFrame > 0 AND
    framePanel <> 0 AND Hmi.link.uiActivePanel = framePanel AND SHR(buttons, channelCount * 2) = 0 AND
    heartbeatSeen AND NOT heartbeatWatchdog.Q AND GVL_Robot.Cfg.hmiTimeout > T#0ms AND
    NOT frameWatchdog.Q AND GVL_Robot.Cfg.manualHoldTimeout > T#0ms;
IF ((panelCode = 1 OR panelCode = 3) AND (buttons AND 2) <> 0) OR
   (panelCode = 7 AND buttons = 3) THEN Hmi.manualFrameValid := FALSE; END_IF;
IF NOT Hmi.manualFrameValid OR panelCode <> 7 OR actionPanel <> framePanel THEN actionReleased := FALSE; END_IF;
actionPanel := framePanel;
IF Hmi.manualFrameValid AND panelCode = 7 THEN
    IF buttons = 0 THEN
        actionReleased := TRUE;
    ELSIF actionReleased THEN
        IF setupStation = 0 THEN
            Hmi.manualSelect := framePanel = 1 AND buttons = 1;
            Hmi.manualReset := buttons = 2;
        ELSIF buttons = 1 THEN
            Hmi.setupApply := setupStation;
        ELSE
            Hmi.setupReload := setupStation;
        END_IF;
        actionReleased := FALSE;
    END_IF;
END_IF;
FOR i := 1 TO 16 DO
    Hmi.stationManual.positive[i] := FALSE;
    Hmi.stationManual.negative[i] := FALSE;
    Hmi.immManual.positive[i] := FALSE;
END_FOR;
FOR i := 1 TO 5 DO
    Hmi.manual.cylHome[i] := FALSE;
    Hmi.manual.cylWork[i] := FALSE;
    Hmi.manual.vacValid[i] := FALSE;
    Hmi.manual.vacHold[i] := FALSE;
    Hmi.manual.blowReq[i] := FALSE;
END_FOR;
IF Hmi.manualFrameValid THEN
    IF panelCode <= 4 THEN
            FOR i := 0 TO channelCount - 1 DO
                direction := SHR(buttons, i * 2) AND 16#3;
                CASE panelCode OF
                    1: firstChannel := 1; IF i > 0 THEN firstChannel := i + 4; END_IF;
                    2: firstChannel := 2; IF i = 1 THEN firstChannel := 4; ELSIF i > 1 THEN firstChannel := i + 8; END_IF;
                    3: firstChannel := 3; IF i > 0 THEN firstChannel := i + 12; END_IF;
                    4: firstChannel := i + 15;
                END_CASE;
                Hmi.stationManual.positive[firstChannel] := (direction AND 1) <> 0;
                Hmi.stationManual.negative[firstChannel] := firstChannel <> 1 AND (direction AND 2) <> 0;
            END_FOR;
    ELSIF panelCode = 5 THEN
            FOR i := 1 TO 5 DO
                direction := SHR(buttons, (i - 1) * 2) AND 16#3;
                Hmi.manual.cylWork[i] := direction = 1;
                Hmi.manual.cylHome[i] := direction = 2;
                direction := SHR(buttons, (i + 4) * 2) AND 16#3;
                Hmi.manual.vacValid[i] := direction <> 0;
                Hmi.manual.vacHold[i] := direction = 1;
                Hmi.manual.blowReq[i] := direction = 3;
            END_FOR;
    ELSIF panelCode = 6 THEN
            FOR i := 1 TO 4 DO
                Hmi.immManual.positive[i] := (SHR(buttons, (i - 1) * 2) AND 16#3) = 1;
            END_FOR;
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
