(* FANUC v2: skaner i Festo wymagaja jawnego powiazania GAP-03/04/06/08/09.
   Brak AT/adresow historycznych; RawIn/RawOut to wylacznie obraz 80 bajtow.
   Plant to znormalizowane wejscia, Sts.* jedyny wlasciciel komend robot/IMM. *)
{attribute 'qualified_only'}
VAR_GLOBAL
    // Obraz skanera EtherNet/IP: mapowanie calych tablic WORD w I/O Mapping.
    EipInWords : ARRAY[0..39] OF WORD; // Robot -> PLC, 80 bajtow.
    EipOutWords : ARRAY[0..39] OF WORD; // PLC -> robot, 80 bajtow.
    // Konwersja do/z obrazu BYTE w PRG_IO_Read i PRG_IO_Write.

    RawIn : ARRAY[0..79] OF BYTE;
    RawOut : ARRAY[0..79] OF BYTE;
    Rx : ST_RobotRxV2;
    Tx : ST_RobotTxV2;
    Cfg : ST_RobotCfg;
    Plant : ST_RobotPlant;
    Sts : ST_RobotStatus;
    Proposal : ST_RobotContext;
    Drain : ST_RobotDrain;
    FanucConnectionId : UINT := 258; // FANUC 10.0.1.21, numer z zakładki Connections.
    ScannerHealthy : BOOL;
    ImageFresh : BOOL;
    stationIoBound : BOOL := TRUE; // Odbiór lokalnych I/O KEC1/KEC2 przez uruchamiającego, 19.12.2026.
    immOutputsVerified : BOOL := TRUE; // Odbior KF201-KF206 i Space Function potwierdzony przez uruchamiajacego.
    immTraySequenceVerified : BOOL; // FALSE do odbioru sekwencji EUROMAP dla blistrow.

    vfdCommHealthy : BOOL;
    elevatorFast_Hz : REAL; // Zatwierdzone nastawy; bez edycji starym hmiCmd.
    elevatorSlow_Hz : REAL;
    sourceEmptyStable : TIME;
    elevatorTransferStable : TIME; // Stabilne P4 potwierdzajace przekazanie przez TopFlow.
    storageIn : ST_StorageIn;
    storageOut : ST_StorageOut;
    singleUnloadReady : BOOL; // Gotowość rzeczywistego wykonawcy ST.3.
    singleUnloadRequest : BOOL; // Jeden impuls; nigdy nie rozpoczyna Drain.
END_VAR
