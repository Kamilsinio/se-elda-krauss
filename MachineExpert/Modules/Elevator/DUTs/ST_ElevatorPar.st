TYPE ST_ElevatorPar :
STRUCT
  rMaxSpeed_Hz       : REAL := 15.0; // Nastawy odczytane online na Krauss, 19.12.2026.
  tMoveTimeout       : TIME := T#10s; // Timeout ruchu.
  tClearPos4Timeout  : TIME := T#2s; // Timeout dla POS4_OFF.
  tVfdResetPulse     : TIME := T#100ms; // Impuls resetu falownika.

  // Mapowanie kierunku:
  // TRUE  -> FWD = GÓRA, REV = DÓŁ
  // FALSE -> FWD = DÓŁ, REV = GÓRA
  xFwdIsUp           : BOOL := TRUE;

  // Maski ETA (rejestr 3201) — ATV320 standardowe bity:
  // bit 0 = Ready to Switch On, bit 1 = Switched On, bit 2 = Operation Enabled
  // bit 3 = Fault,  bit 9 = Remote (sterowanie z sieci),  bit 13 = FWD
  wStsMask_Fault     : WORD;   // np. 16#0008 (bit 3)
  wStsMask_Ready     : WORD;   // np. 16#0001 (bit 0)
  wStsMask_Running   : WORD;   // np. 16#0004 (bit 2 = Operation Enabled)
  wStsMask_Remote    : WORD;   // np. 16#0200 (bit 9)

  // Wyhamowanie: próg prędkości i timeout bezpieczny STOPPING
  rStopSpeedThreshold_Hz : REAL := 0.1;  // [Hz] próg zatrzymania.
  tStopTimeout           : TIME := T#2s; // Timeout STOPPING.
    requireDriveFeedback : BOOL;
    tStandstillStable : TIME;
END_STRUCT
END_TYPE
