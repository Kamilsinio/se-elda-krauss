(* Jedyny zapis grup cewek M1-M5, V201, V203, V202 i dwóch par stoperów. *)
FUNCTION_BLOCK FB_StationCoils
VAR_INPUT
    NewPermit : BOOL;
    CommandValid : ARRAY[1..10] OF BOOL;
    ChangeAllowed : ARRAY[1..10] OF BOOL;
    LocalFault : ARRAY[1..10] OF BOOL;
    RestartPulse : BOOL;
    Manual : BOOL;
    ManualActive : ARRAY[1..10] OF BOOL;
    Critical : BOOL;
    Cmd : ARRAY[1..10] OF ST_StationCoil;
    ReactionReady : ARRAY[1..10] OF BOOL;
    Reaction : ARRAY[1..10] OF ST_StationActuatorReaction;
END_VAR
VAR_OUTPUT
    Applied : ARRAY[1..10] OF ST_StationCoil;
    Fault : BOOL;
    RestartRequired : ARRAY[1..10] OF BOOL;
END_VAR
VAR
    i : INT;
    conflict : BOOL;
    canApply : BOOL;
    wasActive : ARRAY[1..10] OF BOOL;
    releasePending : ARRAY[1..10] OF BOOL;
    acceptedReaction : ARRAY[1..10] OF ST_StationActuatorReaction;
END_VAR
Fault := FALSE;
FOR i := 1 TO 10 DO
    IF ReactionReady[i] THEN acceptedReaction[i] := Reaction[i]; END_IF;
    conflict := Cmd[i].home AND Cmd[i].work;
    Fault := Fault OR conflict;
    canApply := NewPermit AND ChangeAllowed[i] AND CommandValid[i] AND (NOT Manual OR ManualActive[i]);
    IF wasActive[i] AND NOT ManualActive[i] THEN releasePending[i] := TRUE; END_IF;
    IF LocalFault[i] OR conflict THEN
        RestartRequired[i] := TRUE;
    ELSIF canApply AND NOT Critical AND ReactionReady[i] AND
        ((Manual AND NOT wasActive[i]) OR (NOT Manual AND RestartPulse)) THEN
        RestartRequired[i] := FALSE;
    END_IF;

    IF Critical OR NOT ReactionReady[i] OR (Manual AND (wasActive[i] OR ManualActive[i]) AND
        (NOT ChangeAllowed[i] OR (NOT CommandValid[i] AND NOT LocalFault[i]))) THEN
        Applied[i] := acceptedReaction[i].onLoss;
        releasePending[i] := FALSE;
        IF ManualActive[i] THEN RestartRequired[i] := TRUE; END_IF;
    ELSIF LocalFault[i] OR conflict OR RestartRequired[i] THEN
        IF ChangeAllowed[i] THEN Applied[i] := acceptedReaction[i].onFault; END_IF;
        releasePending[i] := FALSE;
    ELSIF releasePending[i] AND ChangeAllowed[i] THEN
        Applied[i] := acceptedReaction[i].onRelease;
        releasePending[i] := FALSE;
    ELSIF canApply THEN
        Applied[i] := Cmd[i];
    END_IF;
END_FOR;
wasActive := ManualActive;
