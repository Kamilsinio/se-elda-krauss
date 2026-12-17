(* TYLKO TEST: odpowiedź CIP wprowadzona do modelu bez komunikacji sieciowej. *)
FUNCTION_BLOCK NativeEip
VAR_INPUT
    i_xExecute : BOOL;
    i_xAbort : BOOL;
    i_xMsgType : BOOL;
    i_adTargetIP : EIPSC.TCP_ADDR;
    i_byService : BYTE;
    i_dwClass : DWORD;
    i_dwInstance : DWORD;
    i_dwAttribute : DWORD;
    i_dwMember : DWORD;
    i_wTagSize : WORD;
    i_wDataSize : WORD;
END_VAR
VAR_OUTPUT
    q_xBusy : BOOL;
    q_xDone : BOOL;
    q_xError : BOOL;
    q_xAborted : BOOL;
    q_wDataSize : WORD;
    q_abyResponseData : ARRAY[0..999] OF BYTE;
END_VAR
VAR
    replyAvailable : BOOL;
    replyError : BOOL;
END_VAR
q_xDone := i_xExecute AND replyAvailable AND NOT replyError AND NOT i_xAbort;
q_xError := i_xExecute AND replyError AND NOT i_xAbort;
q_xAborted := q_xBusy AND i_xAbort;
q_xBusy := (q_xBusy OR i_xExecute) AND NOT (q_xDone OR q_xError OR i_xAbort);
