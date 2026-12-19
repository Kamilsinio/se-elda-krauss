# Symbole Vijeo do sprawdzenia przed importem

**KEB1 · Application · 18.12.2026**  
Porównałem [wykaz HMI](../../docs/hmi-vijeo-symbols.md) z `plc_soft.KEB1.Application.xml` z godz. 13.11. Po rozwinięciu struktur i indeksów tablic są 1769 z 1806 oczekiwanych pól. Kompilacja kopii projektu odtworzyła ten XML z jedyną różnicą w nazwie projektu. Poniżej są wszystkie 37 brakujących pól. Wykaz definiuje je jako **odczyt**. Typy pochodzą z [drugiego eksportu](../robot-plc/plc-commissioning-single.KEB1.Application.xml), który zawiera komplet oraz dodatkowe `GVL_Robot.Sts.diag.fault`.

## 18 pól wskazanych przez istniejące obiekty ekranów

Numery paneli wynikają z odniesień w wygenerowanych klasach HMI z 17.12 oraz sprawdzenia zapisanych wiązań Vijeo. Przed aktualizacją importu dodaj wymagane elementy w Symbol Configuration albo przepnij odpowiednie obiekty na zweryfikowane pola zastępcze. Zachowaj prefiks `_SoM.KEB1.Application.`. Nie publikuj całych `GVL_Robot` i `GVL_Station`.

| Panel | Ścieżka w PLC | Typ |
|---|---|---|
| 115 | `GVL_Robot.Plant.manualGripperHandover` | `BOOL` |
| 201 | `GVL_Robot.Rx.imm_req_ejectorBack` | `BOOL` |
| 201 | `GVL_Robot.Rx.imm_req_ejectorForward` | `BOOL` |
| 201 | `GVL_Robot.Rx.imm_req_mouldClose` | `BOOL` |
| 201 | `GVL_Robot.Rx.imm_req_mouldFullOpen` | `BOOL` |
| 105 | `GVL_Robot.Rx.production_program` | `UINT` |
| 105 | `GVL_Robot.Sts.diagnosticValid` | `BOOL` |
| 201 | `GVL_Robot.Sts.imm.ejectorBack` | `BOOL` |
| 201 | `GVL_Robot.Sts.imm.ejectorForward` | `BOOL` |
| 201 | `GVL_Robot.Sts.imm.mouldClose` | `BOOL` |
| 201 | `GVL_Robot.Sts.imm.mouldFullOpen` | `BOOL` |
| 201 | `GVL_Robot.Sts.imm.newCyclePermit` | `BOOL` |
| 105 | `GVL_Robot.Sts.order.stopping` | `BOOL` |
| 201 | `GVL_Robot.Tx.imm_cycleId` | `UINT` |
| 201 | `GVL_Robot.Tx.imm_cycleKnown` | `BOOL` |
| 201 | `GVL_Robot.Tx.imm_settled` | `BOOL` |
| 1 | `GVL_Station.Inputs.gatewayHealthy` | `BOOL` |
| 2, 103 | `GVL_Station.Transport.busy` | `BOOL` |

## 19 dalszych pól z pełnego wykazu

Przy odbiorze pełnego HMI rozlicz również te pozycje. Ich brak nie blokuje samego dekodowania DINT. Przykładowo ekran 201 będzie potrzebował `imm.valid` i `imm.reason`, jeżeli ma pokazywać przyczynę odmowy.

| Ścieżka w PLC | Typ |
|---|---|
| `GVL_Robot.Rx.link_version` | `UINT` |
| `GVL_Robot.Sts.diag.code` | `UINT` |
| `GVL_Robot.Sts.diag.text` | `STRING(80)` |
| `GVL_Robot.Sts.imm.reason` | `UINT` |
| `GVL_Robot.Sts.imm.valid` | `BOOL` |
| `GVL_Robot.Sts.imm.withRobot` | `BOOL` |
| `GVL_Robot.Sts.session` | `BOOL` |
| `GVL_Robot.storageOut.Q_V401Home` | `BOOL` |
| `GVL_Robot.storageOut.Q_V401Work` | `BOOL` |
| `GVL_Robot.storageOut.Q_V402Home` | `BOOL` |
| `GVL_Robot.storageOut.Q_V402Work` | `BOOL` |
| `GVL_Station.Inputs.imageFresh` | `BOOL` |
| `GVL_Station.Io.reason` | `UINT` |
| `GVL_Station.ParameterCfg.limitsVerified` | `BOOL` |
| `GVL_Station.ParameterCfg.maxHz` | `REAL` |
| `GVL_Station.ParameterCfg.maxTimeMs` | `UDINT` |
| `GVL_Station.ParameterCfg.minTimeMs` | `UDINT` |
| `GVL_Station.Transport.operationId` | `UDINT` |
| `GVL_Station.Transport.reason` | `UINT` |

## Dostęp i kontrola po zmianie

- Wszystkie 36 odrębnych ścieżek z bloków Java w [commissioning-vijeo.md](../../docs/commissioning-vijeo.md) występuje w bieżącym XML. Liczba ta nie obejmuje wiązań graficznych ani osobnej akcji heartbeat.
- [Instrukcja, w. 19](../../docs/commissioning-vijeo.md#L19) wymaga odczytu dla `GVL_HMI.sManualReason`, `GVL_HMI.uiSetupResult` i `GVL_Station.ManualFrameReady`. Aktualny eksport daje tym trzem symbolom `ReadWrite`. Ogranicz do `Read`. Zachowaj `ReadWrite` dla `GVL_HMI.diManualFrame` typu DINT. Oddzielnie przejrzyj dostęp do statusów, w tym `ImageFresh` i `DriveFrequencyValid`. W strukturach mieszanych nie odbieraj zapisu komendom i buforom edycji.
- W zapisanej grafice zidentyfikowano też 83 unikalne historyczne ścieżki Manual spoza bieżącego XML. Zastąp stare akcje i blokady, w tym wyłącz kierunek IN na 113. Nie przywracaj historycznych interfejsów tylko po to, aby usunąć błędy importu.
- W kopii odtwórz Generate Code i eksport z właściwego projektu, zaktualizuj symbole i sprawdź odwołania wszystkich ekranów oraz akcji. Wymagaj braku nierozwiązanych powiązań. Sprawdź sygnały z `value` i `valid` indywidualnie, łącznie z utratą jakości danych. Osobno sprawdź, że każda kontrolka wskazuje właściwą wielkość.

[Wróć do przeglądu](README.md)
