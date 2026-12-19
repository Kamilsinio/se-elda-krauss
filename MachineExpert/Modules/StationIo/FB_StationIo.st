(* Dane z adaptera sprzetowego; brak adresow i domyslnych potwierdzen. *)
FUNCTION_BLOCK FB_StationIo
VAR_INPUT
 Cfg : ST_StationIoCfg;
 Inp : ST_StationIoIn;
END_VAR
VAR_OUTPUT
 Sts : ST_StationIoStatus;
END_VAR
VAR
 onTimer : ARRAY[1..7] OF TON;
 offTimer : ARRAY[1..7] OF TON;
 i : INT;
END_VAR
Sts.valid := Cfg.configured AND Inp.mappingVerified AND Inp.gatewayHealthy AND Inp.imageFresh AND Cfg.stable > T#0ms;
FOR i := 1 TO 12 DO
 Sts.moduleValid[i] := Inp.gatewayHealthy AND Inp.imageFresh AND Inp.moduleHealthy[i];
 IF Cfg.required[i] AND NOT Sts.moduleValid[i] THEN Sts.valid := FALSE; END_IF;
END_FOR;
FOR i := 1 TO 7 DO
 IF NOT Inp.positionValid[i] THEN Sts.valid := FALSE; END_IF;
END_FOR;
FOR i := 1 TO 7 DO
 Sts.positionValid[i] := Sts.valid AND Inp.positionValid[i];
 onTimer[i](IN := Sts.positionValid[i] AND Inp.occupied[i], PT := Cfg.stable);
 offTimer[i](IN := Sts.positionValid[i] AND NOT Inp.occupied[i], PT := Cfg.stable);
 IF onTimer[i].Q THEN Sts.occupied[i] := TRUE; END_IF;
 IF offTimer[i].Q THEN Sts.occupied[i] := FALSE; END_IF;
END_FOR;
// GAP-01: osobna bariera ST.1 fizycznie nie występuje. Zachowane pola są nieaktywne.
Sts.barrierValid := FALSE;
Sts.barrierBlocked := FALSE;
Sts.reason := 0;
IF NOT Sts.valid THEN Sts.reason := 10; END_IF;
