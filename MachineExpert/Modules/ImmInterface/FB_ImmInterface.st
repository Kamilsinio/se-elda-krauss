(* Procesowe wyjscia; zwykly PLC nie realizuje funkcji safety EUROMAP. *)
FUNCTION_BLOCK FB_ImmInterface
VAR_INPUT
    Inp : ST_RobotImmIn;
    Session : BOOL;
    HomeValid : BOOL;
    WithRobot : BOOL;
    Manual : BOOL;
    NewPermit : BOOL;
    FinishPermit : BOOL;
    Critical : BOOL;
    PhysicalStart : BOOL;
    PhysicalStop : BOOL;
    FreeSlot : BOOL;
    Unsettled : UINT;
    ReqClose : BOOL;
    ReqOpen : BOOL;
    ReqBack : BOOL;
    ReqForward : BOOL;
END_VAR
VAR_OUTPUT
    Outp : ST_RobotImmOut;
END_VAR
VAR
    allowed : BOOL;
    manualArmed : BOOL;
    spaceArmed : BOOL;
    entryReserved : BOOL;
    entryGranted : BOOL;
    entryVisited : BOOL;
    entryRequested : BOOL;
    mouldOpenAndBlocked : BOOL;
    startEdge : R_TRIG;
END_VAR
Outp.valid := Inp.configured AND Inp.valid AND Inp.sharedSupplyVerified AND Inp.processInterlocks AND
    Inp.spaceConfigured AND Inp.spaceValid;
Outp.mouldClose := FALSE;
Outp.mouldAreaFree := FALSE;
Outp.mouldEntryPermit := FALSE;
Outp.mouldFullOpen := FALSE;
Outp.ejectorBack := FALSE;
Outp.ejectorForward := FALSE;
Outp.withRobot := WithRobot;
Outp.newCyclePermit := FALSE;
Outp.reason := 0;
allowed := Outp.valid AND NOT Critical;
startEdge(CLK := PhysicalStart);
entryRequested := WithRobot AND Session AND NOT Manual AND ReqOpen AND (NewPermit OR FinishPermit);
mouldOpenAndBlocked := Inp.mouldOpen AND NOT Inp.mouldClosed AND NOT Inp.mouldIntermediate AND
    Inp.mouldClosingBlocked;

(* Kazde zaklocenie wymaga ponownego, swiadomego Startu z wolnej strefy. *)
IF NOT allowed OR NOT Session OR (NOT Inp.spaceClear AND NOT entryGranted) OR
   (entryGranted AND NOT mouldOpenAndBlocked) THEN
    spaceArmed := FALSE;
END_IF;
IF entryReserved AND NOT entryRequested THEN
    IF NOT entryVisited OR NOT Inp.spaceClear THEN spaceArmed := FALSE; END_IF;
    entryReserved := FALSE;
    entryGranted := FALSE;
    entryVisited := FALSE;
END_IF;
IF NOT spaceArmed THEN
    entryReserved := FALSE;
    entryGranted := FALSE;
    entryVisited := FALSE;
    IF startEdge.Q AND NOT PhysicalStop AND allowed AND Session AND HomeValid AND Inp.spaceClear AND
       NOT ReqOpen AND NOT Inp.manualMouldClose AND NOT Inp.manualFullOpen AND
       NOT Inp.manualEjectorBack AND NOT Inp.manualEjectorForward THEN
        spaceArmed := TRUE;
    END_IF;
END_IF;
IF spaceArmed AND entryRequested THEN
    (* Najpierw odbierz KF202; dopiero kolejny skan zezwala na wjazd. *)
    IF entryReserved AND mouldOpenAndBlocked AND Inp.spaceClear THEN entryGranted := TRUE; END_IF;
    entryReserved := TRUE;
    IF entryGranted AND NOT Inp.spaceClear THEN entryVisited := TRUE; END_IF;
END_IF;

IF NOT Manual OR NOT HomeValid OR WithRobot OR NOT spaceArmed OR NOT Inp.spaceClear THEN
    manualArmed := FALSE;
ELSIF NOT Inp.manualMouldClose AND NOT Inp.manualFullOpen AND
   NOT Inp.manualEjectorBack AND NOT Inp.manualEjectorForward THEN manualArmed := TRUE; END_IF;
IF allowed THEN
    IF Manual THEN
        IF HomeValid AND NOT WithRobot AND Unsettled = 0 AND manualArmed THEN
            Outp.mouldClose := Inp.manualMouldClose;
            Outp.mouldFullOpen := Inp.manualFullOpen;
            Outp.ejectorBack := Inp.manualEjectorBack AND NOT Inp.manualEjectorForward;
            Outp.ejectorForward := Inp.manualEjectorForward AND NOT Inp.manualEjectorBack;
        ELSE Outp.reason := 20;
        END_IF;
    ELSIF NOT WithRobot THEN
        Outp.mouldClose := HomeValid;
        Outp.mouldFullOpen := HomeValid;
        Outp.ejectorBack := HomeValid;
        Outp.ejectorForward := HomeValid;
    ELSIF Session THEN
        Outp.newCyclePermit := NewPermit AND FreeSlot AND Inp.startSignalValid AND Inp.cycleKnown;
        Outp.mouldClose := (ReqClose AND Outp.newCyclePermit) OR
            (FinishPermit AND Unsettled > 0 AND Inp.completionMouldClose);
        Outp.mouldFullOpen := (ReqOpen AND (NewPermit OR FinishPermit)) OR
            (FinishPermit AND Unsettled > 0 AND Inp.completionFullOpen);
        Outp.ejectorBack := (ReqBack AND (NewPermit OR FinishPermit)) OR
            (FinishPermit AND Unsettled > 0 AND Inp.completionEjectorBack);
        Outp.ejectorForward := (ReqForward AND (NewPermit OR FinishPermit)) OR
            (FinishPermit AND Unsettled > 0 AND Inp.completionEjectorForward);
        IF Outp.ejectorBack AND Outp.ejectorForward THEN
            Outp.ejectorBack := FALSE; Outp.ejectorForward := FALSE; Outp.reason := 40;
        END_IF;
    ELSE Outp.reason := 10;
    END_IF;
ELSE Outp.reason := 50;
END_IF;
(* Blokada wspolna dla Auto, Manual, trybu bez robota i dokanczania. *)
Outp.mouldAreaFree := allowed AND Session AND spaceArmed AND Inp.spaceClear;
Outp.mouldEntryPermit := allowed AND spaceArmed AND entryReserved AND entryGranted AND mouldOpenAndBlocked;
IF NOT Outp.mouldAreaFree OR ReqOpen OR entryReserved THEN
    Outp.mouldClose := FALSE;
    Outp.newCyclePermit := FALSE;
END_IF;
IF Outp.reason = 0 AND NOT spaceArmed THEN Outp.reason := 60; END_IF;
(* applied uwzglednia wspolne zasilanie KF204-210 przez KF203. *)
IF NOT Outp.mouldFullOpen THEN Outp.ejectorBack := FALSE; Outp.ejectorForward := FALSE; END_IF;
