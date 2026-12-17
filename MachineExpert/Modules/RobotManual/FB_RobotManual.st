(* Sterowanie chwytaka z aktualnego obrazu przyciskow HMI. *)
FUNCTION_BLOCK FB_RobotManual
VAR_INPUT
    Cmd : ST_RobotManual;

    ActivePanel : UINT;
    Permit : BOOL;

    FrameValid : BOOL;
    BlowAck : ARRAY[1..5] OF BOOL;
    CylIn : ARRAY[1..5] OF ST_RobotCylinderIn;
    VacIn : ARRAY[1..5] OF ST_RobotVacuumIn;
END_VAR
VAR_OUTPUT
    CylHome : ARRAY[1..5] OF BOOL;
    CylWork : ARRAY[1..5] OF BOOL;
    VacValid : ARRAY[1..5] OF BOOL;
    VacHold : ARRAY[1..5] OF BOOL;
    BlowReq : ARRAY[1..5] OF BOOL;
END_VAR
VAR

    neutralSeen : ARRAY[1..10] OF BOOL;
    authorized : ARRAY[1..10] OF BOOL;
    request : ARRAY[1..10] OF BOOL;
    channelAllowed : ARRAY[1..10] OF BOOL;

    valid : BOOL;
    i : INT;
    blowLatched : ARRAY[1..5] OF BOOL;
    blowHold : ARRAY[1..5] OF BOOL;
    blowValid : ARRAY[1..5] OF BOOL;
END_VAR

valid := FrameValid AND Permit AND ActivePanel = 115;
FOR i := 1 TO 5 DO
    request[i] := Cmd.cylHome[i] OR Cmd.cylWork[i];
    request[i + 5] := Cmd.vacValid[i] OR Cmd.blowReq[i];
    channelAllowed[i] := CylIn[i].configured AND CylIn[i].valid AND CylIn[i].lossPolicyVerified AND
        (NOT Cmd.cylHome[i] OR CylIn[i].homeAllowed) AND (NOT Cmd.cylWork[i] OR CylIn[i].workAllowed);
    channelAllowed[i + 5] := VacIn[i].configured AND VacIn[i].valid AND VacIn[i].lossPolicyVerified AND
        (NOT request[i + 5] OR ((Cmd.vacHold[i] AND VacIn[i].onAllowed) OR (NOT Cmd.vacHold[i] AND VacIn[i].offAllowed))) AND
        (NOT Cmd.blowReq[i] OR (VacIn[i].blowConfigured AND VacIn[i].blowAllowed));
END_FOR;
FOR i := 1 TO 10 DO

    IF NOT valid OR NOT channelAllowed[i] THEN
        authorized[i] := FALSE;
        neutralSeen[i] := FALSE;
    ELSIF NOT request[i] THEN
        neutralSeen[i] := TRUE;
        authorized[i] := FALSE;
    ELSIF neutralSeen[i] THEN
        authorized[i] := TRUE;
    END_IF;
END_FOR;
FOR i := 1 TO 5 DO
    IF NOT valid OR NOT channelAllowed[i + 5] OR
       NOT VacIn[i].offAllowed OR NOT VacIn[i].blowAllowed THEN blowLatched[i] := FALSE;
    ELSIF NOT blowLatched[i] AND Cmd.blowReq[i] AND authorized[i + 5] THEN
        blowLatched[i] := TRUE;
        blowHold[i] := Cmd.vacHold[i];
        blowValid[i] := Cmd.vacValid[i];
    ELSIF blowLatched[i] AND BlowAck[i] AND NOT Cmd.blowReq[i] THEN blowLatched[i] := FALSE;
    END_IF;
    CylHome[i] := valid AND authorized[i] AND Cmd.cylHome[i];
    CylWork[i] := valid AND authorized[i] AND Cmd.cylWork[i];
    VacValid[i] := valid AND authorized[i + 5] AND Cmd.vacValid[i];
    VacHold[i] := Cmd.vacHold[i];
    BlowReq[i] := valid AND blowLatched[i];
    IF BlowReq[i] THEN VacValid[i] := blowValid[i]; VacHold[i] := blowHold[i]; END_IF;
END_FOR;
