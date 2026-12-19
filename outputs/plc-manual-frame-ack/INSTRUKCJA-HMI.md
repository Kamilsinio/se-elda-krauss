# Krauss — stabilizacja Manual (19.12.2026)

Podczas diagnostyki online odczytano próbkę 7 po próbce 12 (`advance=250`), przy `validCode=TRUE` i obu watchdogach FALSE. PLC prawidłowo odrzuca spóźnioną próbkę. Nowa akcja HMI czeka na echo ramki z PLC przed wysłaniem następnego numeru. Nadzór 500 ms obowiązuje nadal.

## Aktualizacja

1. Na postoju zachowaj kopię projektu, HMI i retencji. Otwórz [plc_krauss_manual_ack.project](plc_krauss_manual_ack.project). To kopia zapisanego projektu v2, z zachowanym osadzonym HMI. Kompilacja Machine Expert zakończyła się z 0 błędami i 1 istniejącym ostrzeżeniem Industrial Ethernet Manager. Aktualizację PLC wykonaj zgodnie z procedurą stanowiska.
2. W Vijeo-Designer uruchom **Variables → Import Variables From SoMachine…** z nowego projektu. Jeżeli edytor wymaga wskazania pliku, użyj [eksportu XML](plc_krauss_manual_ack.KEB1.Application.xml). Dodaj `_SoM.KEB1.Application.GVL_HMI.diManualFrameAck` (DINT, External, odczyt). Eksport różni się od v2 wyłącznie tym jednym polem. Zachowaj aktualne powiązania istniejących zmiennych.
3. Utwórz dwie zmienne **Internal DINT**, `ManualPendingFrame` i `ManualPendingTicks`. Wartość początkowa 0, bez retencji.
4. W globalnych akcjach HMI otwórz istniejącą `Manual_100ms` (Periodic 0.1 s) i zastąp całą treść [tym skryptem](Manual_100ms.txt). Wykonaj Validate, Build Target i uruchom aktualny Runtime.

## Czas komunikacji

W używanej symulacji Vijeo grupa odczytu miała okres 250 ms i 1797 zmiennych. Dla wymiany Manual ustaw w IO Manager pod istniejącym urządzeniem PLC osobną szybką Scan Group (jeśli driver oferuje tę opcję). W jej właściwościach wybierz `ScanRate = Fast` (50 ms). W edytorze Variables przypisz tę grupę w kolumnie `Scan Group` do `GVL_HMI.diManualFrame`, `diManualFrameAck`, `diManualReply`, `GVL_Station.ManualFrameReady` oraz pól `GVL_HMI.hmiV2.link.uiActivePanel`, `uiContractVersion`, `uiPlcHeartbeat`, `uiHmiHeartbeat`, `xArmed`, `xDataValid`, `udiSessionId`, `xArmReq`, `xElevatorServiceArmed`. W używanym edytorze parametr User Defined ma format mm:ss. Jeśli przypisanie osobnej grupy jest niedostępne, użyj Medium (250 ms) i [ograniczonego eksportu symboli](../plc-hmi-compact/INSTRUKCJA.md). Skontroluj rzeczywistą częstotliwość odświeżania w Runtime. Odstęp między odebranymi poprawnymi próbkami musi być krótszy niż 500 ms. [Instrukcja Vijeo-Designer, właściwości zmiennych i Scan Group](https://download.se.com/doc/VD-userguide-V6.2/Vijeo-Designer-Starting-guide-English.pdf#page=33)

## Próba bez ruchu

Na HOME, bez naciskania przycisków, obserwuj przez 30 s wymienione zmienne w Machine Expert.

| Zmienna | Oczekiwanie |
|---|---|
| `GVL_HMI.diManualFrame` i `GVL_HMI.diManualFrameAck` | Echo kolejnych próbek, dopuszczalna krótka różnica przy zapisie |
| `PRG_Main.vijeoRead.advance` | 0 lub 1 podczas stabilnej wymiany |
| `PRG_Main.vijeoRead.validCode` | TRUE |
| `PRG_Main.vijeoRead.frameWatchdog.Q`, `heartbeatWatchdog.Q` | FALSE |
| `PRG_Main.vijeoRead.frameConsistent`, `GVL_Station.ManualFrameReady` | stabilnie TRUE |

Po stabilnym odbiorze spróbuj wybrać Manual i ARM przy spełnionych warunkach stanowiska. Sprawdź `GVL_HMI.sManualReason`, `GVL_Robot.Sts.manualStandstill` i `GVL_HMI.hmiV2.link.sDiag`. Dopiero po odbiorze postoju, blokad i ważnych danych przejdź do prób urządzeń zgodnie z [instrukcją v2](../plc-commissioning-confirmed-v2/INSTRUKCJA-TESTOW.md).

[Log kompilacji](generate-code.txt)
