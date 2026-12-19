TYPE ST_FestoVacuumFeedbackCfg :
STRUCT
    verified : BOOL := TRUE; // Potwierdzono typ, firmware, format kPa i nastawy OUT B AP18–22, 19.12.2026.
    highByteFirst : BOOL := FALSE; // AP18–22, FW 1.6.13, format EtherNet/IP.
    vacuumBelowThreshold : BOOL := TRUE; // PressureUnit = kPa, pomiar INT16 / 100.
    holdThreshold : INT := -5000; // Próg porównania analogowego oraz próg nominalny OUT B.
    releaseThreshold : INT := -500; // -5 kPa.
    statusMask : BYTE := 16#08; // Bit 3: aktywny teach-in unieważnia odczyt.
    statusExpected : BYTE;
    qualityMask : BYTE; // Jakość procesu (%) zmienia się w cyklu; domyślnie bez maski.
    qualityExpected : BYTE;
    useOutB : BOOL := TRUE; // Bit 1 statusu: komparator B z histerezą modułu Festo.
END_STRUCT
END_TYPE
