(* PLC v2; brak przypisania sprzetowego. *)
TYPE ST_RobotImmIn :
STRUCT
configured : BOOL;
    valid : BOOL;
    startConfirmed : BOOL;
    startSignalValid : BOOL;
    settled : BOOL;
    cycleKnown : BOOL;
    reject : BOOL;
    rejectResultValid : BOOL; // Wynik biezacego wtrysku wazny po pelnym otwarciu formy.
    mouldClosed : BOOL;
    mouldOpen : BOOL;
    mouldIntermediate : BOOL;
    mouldClosingBlocked : BOOL; // Odebrana blokada procesowa: KF103 i wycofane KF202; bez odrebnego DI.
    spaceConfigured : BOOL; // Odebrana konfiguracja oraz mapowanie Space Function FANUC.
    spaceValid : BOOL; // Aktualne i niewymuszone standardowe wejscie poza obrazem v2.
    spaceClear : BOOL; // ON wylacznie dla wolnej strefy z dedykowanego DO Space Function.
    withRobot : BOOL;
    ejectorBack : BOOL;
    ejectorForward : BOOL;
    processInterlocks : BOOL;
    completionMouldClose : BOOL;
    completionFullOpen : BOOL;
    completionEjectorBack : BOOL;
    completionEjectorForward : BOOL;
    sharedSupplyVerified : BOOL;
    manualMouldClose : BOOL;
    manualFullOpen : BOOL;
    manualEjectorBack : BOOL;
    manualEjectorForward : BOOL;
END_STRUCT
END_TYPE
