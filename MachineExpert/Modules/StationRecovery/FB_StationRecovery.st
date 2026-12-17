FUNCTION_BLOCK FB_StationRecovery
VAR_INPUT
 Invalidate : BOOL;
 Committed : BOOL; (* Obie strony zweryfikowane przed pojedynczym zapisem kontekstu. *)
END_VAR
VAR_OUTPUT
 Required : BOOL := TRUE;
END_VAR
IF Invalidate THEN Required := TRUE; END_IF;
IF Committed THEN Required := FALSE; END_IF;
