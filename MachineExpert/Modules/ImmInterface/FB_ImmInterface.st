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
    PickupPending : BOOL;
    Unsettled : UINT;
    ReqClose : BOOL;
    ReqOpen : BOOL;
    ReqBack : BOOL;
    ReqForward : BOOL;
    UseEjector : BOOL := TRUE; // Potwierdzono BOX; konfiguracja TRAY do odbioru.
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
    fullyOpen : BOOL;
    ejectorReady : BOOL;
    closeLatched : BOOL;
    standaloneReady : BOOL;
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
Outp.standaloneAllowed := FALSE;
Outp.newCyclePermit := FALSE;
Outp.reason := 0;
allowed := Outp.valid AND NOT Critical;
startEdge(CLK := PhysicalStart);
entryRequested := WithRobot AND Session AND NOT Manual AND ReqOpen AND (NewPermit OR FinishPermit);
fullyOpen := Inp.mouldOpen AND NOT Inp.mouldClosed AND NOT Inp.mouldIntermediate;
mouldOpenAndBlocked := fullyOpen AND Inp.mouldClosingBlocked;
ejectorReady := NOT UseEjector OR (Inp.ejectorBack AND NOT Inp.ejectorForward);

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

standaloneReady := allowed AND Session AND spaceArmed AND Inp.spaceClear AND HomeValid AND NOT WithRobot;
Outp.standaloneAllowed := standaloneReady AND NOT PhysicalStop;
IF NOT Manual OR NOT standaloneReady OR PhysicalStop THEN
    manualArmed := FALSE;
ELSIF NOT Inp.manualMouldClose AND NOT Inp.manualFullOpen AND
   NOT Inp.manualEjectorBack AND NOT Inp.manualEjectorForward THEN manualArmed := TRUE; END_IF;
(* Po przyjetym zamykaniu utrzymujemy KF202 do KF102, takze przy Stop procesowym.
   Alarm, utrata strefy i rezerwacja wjazdu zawsze odbieraja zgode. *)
IF NOT allowed OR NOT Session OR NOT spaceArmed OR NOT Inp.spaceClear OR NOT WithRobot OR
   Manual OR ReqOpen OR entryReserved OR Inp.mouldClosed OR NOT ejectorReady THEN
    closeLatched := FALSE;
ELSIF NewPermit AND NOT PhysicalStop AND FreeSlot AND Inp.withRobot AND Inp.cycleKnown AND
    Inp.startSignalValid AND fullyOpen AND ReqClose AND NOT PickupPending AND NOT Inp.completionFullOpen THEN
    closeLatched := TRUE;
END_IF;
IF allowed AND Session AND spaceArmed THEN
    IF Manual THEN
        IF standaloneReady AND Unsettled = 0 AND manualArmed AND NOT PhysicalStop THEN
            Outp.mouldClose := Inp.manualMouldClose AND NOT Inp.manualFullOpen AND
                NOT Inp.manualEjectorBack AND NOT Inp.manualEjectorForward AND ejectorReady;
            Outp.mouldFullOpen := Inp.manualFullOpen AND NOT Inp.manualMouldClose;
            Outp.ejectorBack := fullyOpen AND Inp.manualEjectorBack AND NOT Inp.manualEjectorForward;
            Outp.ejectorForward := fullyOpen AND Inp.manualEjectorForward AND NOT Inp.manualEjectorBack;
        ELSE Outp.reason := 20;
        END_IF;
    ELSIF NOT WithRobot THEN
        Outp.mouldClose := standaloneReady AND NOT PhysicalStop;
        Outp.mouldFullOpen := standaloneReady AND NOT PhysicalStop;
        (* W trybie samodzielnym Krauss wybiera kierunek wyrzutnika. *)
        Outp.ejectorBack := standaloneReady AND fullyOpen AND NOT PhysicalStop;
        Outp.ejectorForward := Outp.ejectorBack;
    ELSE
        Outp.newCyclePermit := NewPermit AND NOT PhysicalStop AND FreeSlot AND Inp.startSignalValid AND
            Inp.cycleKnown AND Inp.withRobot AND ejectorReady AND fullyOpen AND NOT PickupPending AND NOT Inp.completionFullOpen;
        Outp.mouldClose := closeLatched AND NOT Inp.mouldClosed AND ejectorReady;
        (* Wtrysk rozpoczety po KF102 wymaga KF203 przed KF103, niezaleznie od
           tego, czy FANUC otrzymal juz przydzial partii. *)
        Outp.mouldFullOpen := NOT fullyOpen AND (NewPermit OR FinishPermit) AND
            ((Inp.completionFullOpen AND Unsettled > 0) OR ReqOpen);
        IF UseEjector AND fullyOpen AND entryGranted AND entryVisited AND (NewPermit OR FinishPermit) THEN
            Outp.ejectorBack := ReqBack AND NOT ReqForward;
            Outp.ejectorForward := ReqForward AND NOT ReqBack;
            IF ReqBack AND ReqForward THEN Outp.reason := 40; END_IF;
        END_IF;
    END_IF;
ELSE Outp.reason := 50;
END_IF;
(* Blokada wspolna dla Auto, Manual, trybu bez robota i dokanczania. *)
Outp.mouldAreaFree := allowed AND Session AND spaceArmed AND Inp.spaceClear;
Outp.mouldEntryPermit := allowed AND spaceArmed AND entryReserved AND entryGranted AND mouldOpenAndBlocked;
IF NOT Outp.mouldAreaFree OR ReqOpen OR entryReserved THEN
    Outp.mouldClose := FALSE;
    Outp.newCyclePermit := FALSE;
    closeLatched := FALSE;
END_IF;
IF Outp.reason = 0 AND NOT spaceArmed THEN Outp.reason := 60; END_IF;
