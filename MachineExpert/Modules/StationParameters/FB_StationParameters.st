(* Brak domyslnych nastaw maszyny. Snapshot aktualizowany w calosci albo wcale. *)
FUNCTION_BLOCK FB_StationParameters
VAR_INPUT
 Cfg : ST_StationParameterCfg;
 Inp : ST_StationParametersIn;
 Snapshot : ST_StationParameterSet;
 EditRevision : ARRAY[1..4] OF UINT;
END_VAR
VAR_IN_OUT
 Edit : ARRAY[1..4] OF ST_StationParameterSet;
 Active : ARRAY[1..4] OF ST_StationParameterSet;
 Revision : ARRAY[1..4] OF UINT;
END_VAR
VAR_OUTPUT
 Sts : ST_StationParametersStatus;
END_VAR
VAR
 n : INT;
 candidate : ST_StationParameterSet;
 expected : UINT;
END_VAR
Sts.reason := 0; Sts.applied := FALSE;
IF Inp.reload >= 1 AND Inp.reload <= 4 THEN
 n := TO_INT(Inp.reload); Edit[n] := Active[n];
END_IF;
IF Inp.apply > 4 THEN Sts.reason := 30; END_IF;
FOR n := 1 TO 4 DO
 candidate := Edit[n];
 expected := EditRevision[n];
 IF Inp.apply = TO_UINT(n) THEN
  candidate := Snapshot;
  expected := Inp.expectedRevision;
 END_IF;
 Sts.applyReason[n] := 0;
 IF NOT Inp.idle OR Inp.recovery OR NOT Cfg.limitsVerified OR Inp.reload = TO_UINT(n) THEN
  Sts.applyReason[n] := 30;
 ELSIF NOT (candidate.verified AND Cfg.minTimeMs > 0 AND Cfg.maxTimeMs >= Cfg.minTimeMs AND
    Cfg.maxTimeMs <= 2147483647 AND
    candidate.sensorStableMs >= Cfg.minTimeMs AND candidate.sensorStableMs <= Cfg.maxTimeMs AND
    candidate.stopDelayMs >= Cfg.minTimeMs AND candidate.stopDelayMs <= Cfg.maxTimeMs AND
    candidate.moveTimeoutMs >= Cfg.minTimeMs AND candidate.moveTimeoutMs <= Cfg.maxTimeMs AND
    candidate.actuatorTimeoutMs >= Cfg.minTimeMs AND candidate.actuatorTimeoutMs <= Cfg.maxTimeMs AND
    candidate.moveTimeoutMs > candidate.sensorStableMs AND candidate.actuatorTimeoutMs > candidate.sensorStableMs AND
    (n <> 2 OR (candidate.slowHz > 0.0 AND candidate.fastHz >= candidate.slowHz AND candidate.fastHz <= Cfg.maxHz)) AND
    expected = Revision[n] AND Revision[n] < 65535) THEN
  Sts.applyReason[n] := 50;
 END_IF;
 Sts.canApply[n] := Sts.applyReason[n] = 0;
 IF Inp.apply = TO_UINT(n) THEN
  Sts.reason := Sts.applyReason[n];
  IF Sts.canApply[n] THEN
   Active[n] := candidate; Revision[n] := Revision[n] + 1; Sts.applied := TRUE;
  END_IF;
 END_IF;
END_FOR;
Sts.actual := Active; Sts.revision := Revision;
