(* Potwierdzenie dotyczy uzgodnionego snapshotu, nie domyslnego pustego stanu. *)
FUNCTION_BLOCK FB_RobotRecovery
VAR_INPUT
    Invalidate : BOOL;
    AtRecovery : BOOL;
    Neutral : BOOL;
    Cmd : ST_RobotCommands;
    Plant : ST_RobotPlant;
    Rx : ST_RobotRxV2;
    Proposal : ST_RobotContext;
END_VAR
VAR_IN_OUT
    Context : ST_RobotContext;
END_VAR
VAR_OUTPUT
    Required : BOOL := TRUE;
    Approved : BOOL;
    Reason : UINT;
    RecoverAllowed : BOOL;
    EmptyAllowed : BOOL;
    RecoverReason : STRING[80];
    EmptyReason : STRING[80];
END_VAR
VAR
    empty : ST_RobotContext;
    generation : UDINT;
    stationBefore : ST_StationContext;
    parametersBefore : ARRAY[1..4] OF ST_StationParameterSet;
    revisionBefore : ARRAY[1..4] OF UINT;
    i : INT;
    validProposal : BOOL;
    outstandingCycles : BOOL;
END_VAR
Approved := FALSE;
Reason := 80;
IF Invalidate THEN Required := TRUE; END_IF;
validProposal := Proposal.valid AND Proposal.schema = 4 AND Proposal.occupancyKnown AND
    Plant.contextRestored AND Plant.retentionVerified AND Proposal.occupied[4] = Proposal.elevatorLoadPresent;
IF Proposal.orderActive AND ((Proposal.program_ <> 1 AND Proposal.program_ <> 2) OR Proposal.batchCount = 0) THEN
    validProposal := FALSE;
END_IF;
outstandingCycles := Context.assigned;
FOR i := 1 TO 2 DO
    IF Context.cycles[i].occupied AND
       (Context.cycles[i].quantity = 0 OR Context.cycles[i].good + Context.cycles[i].samples +
        Context.cycles[i].rejects <> TO_UDINT(Context.cycles[i].quantity)) THEN outstandingCycles := TRUE; END_IF;
    IF Proposal.cycles[i].occupied AND (Proposal.cycles[i].quantity = 0 OR
       Proposal.cycles[i].good > TO_UDINT(Proposal.cycles[i].quantity) OR
       Proposal.cycles[i].samples > TO_UDINT(Proposal.cycles[i].quantity) OR
       Proposal.cycles[i].rejects > TO_UDINT(Proposal.cycles[i].quantity) OR
       Proposal.cycles[i].good + Proposal.cycles[i].samples + Proposal.cycles[i].rejects >
       TO_UDINT(Proposal.cycles[i].quantity)) THEN validProposal := FALSE; END_IF;
END_FOR;
IF Proposal.cycles[1].occupied AND Proposal.cycles[2].occupied AND
   Proposal.cycles[1].id = Proposal.cycles[2].id THEN validProposal := FALSE; END_IF;
IF Proposal.assigned AND ((Proposal.assignedSlot < 1) OR (Proposal.assignedSlot > 2)) THEN validProposal := FALSE; END_IF;
RecoverReason := '';
IF Plant.stationInterlockReason <> '' THEN
    RecoverReason := Plant.stationInterlockReason;
ELSIF Invalidate OR NOT Plant.safetyValid OR NOT Plant.safetyOK OR Plant.critical THEN
    RecoverReason := 'Sprawdz warunki bezpieczenstwa stacji.';
ELSIF NOT (Required OR Plant.stationRecoveryRequired) OR NOT AtRecovery THEN
    RecoverReason := 'Czekaj na synchronizacje albo wymagane uzgodnienie.';
ELSIF Plant.stationRecoveryBlocked OR NOT Plant.physicalIdle OR NOT Plant.transfersConfirmedIdle OR NOT Neutral THEN
    RecoverReason := 'Wymagany potwierdzony postoj stacji i neutralne zadania robota.';
ELSIF NOT Plant.retentionVerified OR NOT Plant.robotContextConfirmed THEN
    RecoverReason := 'Potwierdz retencje i kontekst robota.';
ELSIF NOT Rx.production_home OR NOT Rx.production_loadKnown OR NOT Plant.loadsConfirmed THEN
    RecoverReason := 'Potwierdz HOME oraz rzeczywisty stan ladunkow.';
ELSIF NOT Plant.imm.valid OR NOT Plant.imm.cycleKnown OR NOT Plant.cyclesConfirmed THEN
    RecoverReason := 'Uzgodnij wtryski z wtryskarka.';
END_IF;
EmptyReason := RecoverReason;
IF RecoverReason = '' AND NOT validProposal THEN RecoverReason := 'Zweryfikuj proponowany kontekst i identyfikatory.'; END_IF;
IF EmptyReason = '' THEN
    IF NOT Plant.stationEmptyConfirmed OR Rx.production_loadMask <> 0 THEN
        EmptyReason := 'Potwierdz fizycznie pusta stacje i pusty chwytak.';
    ELSIF NOT Plant.imm.settled OR outstandingCycles THEN
        EmptyReason := 'Najpierw rozlicz wszystkie wtryski.';
    END_IF;
END_IF;
RecoverAllowed := RecoverReason = '';
EmptyAllowed := EmptyReason = '';
IF Cmd.newEmptyContext AND EmptyAllowed THEN
        generation := Context.hmiGeneration;
        empty.schema := 4; empty.valid := TRUE;
        empty.occupancyKnown := TRUE;
        empty.batchCount := Context.batchCount;
        empty.nextCycleId := Context.nextCycleId;
        empty.stackId := Context.stackId;
        empty.station := Context.station;
        FOR i := 1 TO 6 DO empty.station.operations[i].accepted := FALSE; empty.station.operations[i].done := TRUE; END_FOR;
        empty.stationParameters := Context.stationParameters;
        empty.stationParamRevision := Context.stationParamRevision;
        empty.hmiGeneration := generation;
        Context := empty;
        Context.drainResumeRequired := Context.ending;
        Required := FALSE; Approved := TRUE; Reason := 0;
ELSIF Cmd.recover AND RecoverAllowed THEN
        generation := Context.hmiGeneration;
        stationBefore := Context.station;
        (* Uzgodnienie materiału nie wycofuje zatwierdzonych nastaw i rewizji. *)
        parametersBefore := Context.stationParameters;
        revisionBefore := Context.stationParamRevision;
        Context := Proposal;
        Context.stationParameters := parametersBefore;
        Context.stationParamRevision := revisionBefore;
        Context.station := stationBefore;
        Context.hmiGeneration := generation;
        FOR i := 1 TO 3 DO
            IF Plant.areas[i].recoveryClearConfirmed THEN Context.areaReserved[i] := FALSE; END_IF;
        END_FOR;
        Context.drainResumeRequired := Context.ending;
        Required := FALSE; Approved := TRUE; Reason := 0;
END_IF;
IF Approved THEN
    Context.station.lastMaterialEventId := Context.station.nextMaterialEventId;
    FOR i := 1 TO 6 DO Context.station.operations[i].done := TRUE; Context.station.operations[i].accepted := FALSE; END_FOR;
END_IF;
