# Konfiguracja komunikacji FANUC–PLC na stanowisku Krauss

Instrukcja dla celi ROBOGUIDE `krauss-robot-test` i kontrolera R-30iB Mate Plus z HandlingTool V9.40P/80. Nazwy przycisków odpowiadają angielskiemu menu. Gdy numer softkeya różni się między wersjami, wybierz przycisk według etykiety na ekranie.

**POTWIERDZONE W PROJEKCIE** oznacza wartość wynikającą z programu lub kontraktu. **DOMYŚLNE DO PRÓBY** oznacza nastawę początkową w odizolowanej celi. **OTWARTE** oznacza wartość do odczytania i potwierdzenia na stanowisku przed włączeniem danego połączenia lub funkcji.

## 1. Ustal wersję i zrób kopię przed zmianami

1. Otwórz `krauss-robot-test.frw` w ROBOGUIDE i włącz Teach Pendant kontrolera `Robot Controller1`.
2. Na pendancie wejdź w `MENU → STATUS → F1 [TYPE] → Version ID`. Porównaj wersję oprogramowania i opcje z robotem docelowym. Sprawdź model mechaniczny G1 oraz model w scenie ROBOGUIDE. Projekt dotyczy M‑20iD/25, a w metadanych celi występuje `ARC Mate 120iD`. Rozstrzygnij tę różnicę przed uczeniem HOME, TCP i strefy.
3. Zapisz kopię celi i wykonaj backup plikowy kontrolera zgodnie z §10. Zachowaj również projekt PLC z mapą urządzeń i kopię danych retencyjnych. Pierwsze próby prowadź przy odebranej możliwości fizycznego zamknięcia formy i uruchomienia napędów.
4. Użyj jednej rewizji pakietu LIVE z `ROBOT/COMM`, `ROBOT/BG`, `ROBOT/TRAY` i `ROBOT/BOX`. W istniejącej celi sprawdź, czy wgrano poprawione `BG_STATUS`, `BG_GUARD`, `BX_DROP` i `BX_FULL` po błędach importu. Pakiet `ROBOT/TEST/COMM` ma osobną konfigurację i używa tych samych nazw części programów. [Opis programów i migracji](../ROBOT/README.md)

## 2. System i limity kontrolera

1. W ROBOGUIDE Classic zaznacz robota i wybierz `Robot → Restart Controller → Controlled Start`. Na fizycznym kontrolerze przy uzgodnionym restarcie przytrzymaj `PREV + NEXT` podczas włączania zasilania i wybierz `3 Controlled start` w `CONFIGURATION MENU`.
2. Na pendancie wybierz `MENU → 0 NEXT → PROGRAM SETUP`. Na ekranie `Program Limits Setup` sprawdź poniższe pola. Dostarczony zrzut pokazuje już te wartości.

| Pole | Wartość dla tej celi | Kontrola |
|---|---:|---|
| `User Tasks` | 4 | Zostaw 4 przy obecnym układzie. Sprawdź też inne zadania kontrolera. |
| `Numeric Registers` | 400 | Wymagana dostępność R1–400. |
| `Position Registers` | 115 | Wymagana dostępność PR do 115, w tym PR96–115 dla TRAY. |
| `User Alarms` | 10 | Programy używają `UALM[1]`. |
| `Num. Dig. Ports` | 512 | Wystarcza dla numerów logicznych I/O w tej instrukcji. `START PT` do 561 to pozycja w obrazie adaptera. |
| `UTOOLs available` | 10 | Zweryfikuj faktycznie używane numery i TCP. |
| `UFRAMEs available` | 9 | Zweryfikuj faktycznie używane numery i ramy. |

3. Zakończ `FCTN → START (COLD)`, jeżeli pracujesz w Controlled Start.
4. Otwórz `MENU → I/O → F1 [TYPE] → Flag`. Sprawdź dostępność co najmniej `F[759]` i kolizje z istniejącymi programami, makrami i BG. Sprawdź także zakres R/PR i pozycje opisane w manifeście. Wynik potwierdza się później przez `F[404]`. [Zasoby i banki](../ROBOT/COMMON/README.md)
5. `MENU → SYSTEM → F1 [TYPE] → Config`. Dla lokalnej obsługi sprawdź `Remote/Local setup = LOCAL`. Zanotuj `UOP auto assignment` i porównaj z kopią urządzenia. W `MENU → I/O → F1 [TYPE] → UOP` przejrzyj istniejące UI/UO. Operator wybiera `MAIN_TRAY` albo `MAIN_BOX` na ekranie `SELECT` i uruchamia program lokalnie. Fizyczny Start stacji obsługuje PLC. Nie dodawaj z sieci mapowania `UI[6] START`, `UI[18] PROD_START` ani sygnałów PNS/RSR. W `MENU → SETUP → F1 [TYPE] → Prog Select` odczytaj istniejącą konfigurację startu i kontroli gotowości. Opcja `OTHER` w tym menu wybiera metodę opartą o zmienne systemowe dla startu automatycznego.
6. `MENU → SETUP → F1 [TYPE] → User Alarm`. Sprawdź numer 1. Jeśli jest wolny i przeznaczony dla projektu, w wierszu 1 wpisz np. `KRAUSS BLOKADA PROCESU`. Jeżeli wpis ma właściciela, rozstrzygnij konflikt przed próbą. Zachowanie obu main po `UALM[1]` podczas ruchu i WAIT wymaga osobnej próby. [FANUC Basic Function, §3.12, §3.15 i dodatek B](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf)

## 3. Adres IP FANUC

1. Na pendancie wybierz `MENU → SETUP → F1 [TYPE] → Host Comm → TCP/IP → F3 [DETAIL]`.
2. Użyj `F3 [PORT]`, aby wybrać port zgodny z faktycznym przyłączem robota. Odczytaj adresy obu portów, zanim wpiszesz nowy adres. Kontroler wirtualny podłączaj do fizycznej sieci testowej tylko na wolnym adresie.
3. Ustaw poniższe pola po porównaniu z projektem PLC i siecią stanowiska. Wpisz wartość klawiszami numerycznymi i zatwierdź `ENTER`.

| Pole | Wartość z planu adresacji | Status |
|---|---|---|
| `Port#n IP addr` | `192.168.0.40` | OTWARTE. Adres robota według schematu P0001. |
| `Subnet Mask` dla tego portu | `255.255.255.0` | OTWARTE. Maska według P0001. |
| `Router IP addr` | W sieci lokalnej bez routingu pozostaw brak bramy. `0.0.0.0`, jeśli ekran pokazuje adres pusty w tym formacie. | OTWARTE. Przy routingu użyj zatwierdzonej bramy. |
| Adres PLC do próby `PING` | `192.168.0.1` według P0001 | OTWARTE. Potwierdź adres portu skanera. |

4. Wykonaj restart, jeżeli ekran tego wymaga. W ROBOGUIDE Classic służy do tego `Robot → Restart Controller → Cycle Power`. Na ekranie TCP/IP użyj `PING`, aby sprawdzić osiągalność PLC. Połączenie cykliczne potwierdza się osobno w EtherNet/IP. [Plan adresacji P0001](interfaces.md) · [FANUC Basic Function, §9.17.1.1](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf)

## 4. EtherNet/IP na FANUC i w Machine Expert

### 4.1. FANUC jako adapter

1. Otwórz `MENU → I/O → F1 [TYPE] → EtherNet/IP`. Wybierz wiersz połączenia 1, zwykle `Connection1`. Sprawdź, czy w kolumnie `TYP` jest `ADP`. Na wolnym wierszu zmień typ przyciskiem `[ADP]`. Zajęty wiersz 1 wymaga sprawdzenia istniejącego połączenia przed zmianą.
2. W kolumnie `Enable` wybierz `F5 [FALSE]`. Przejdź do `Description` i wybierz `F4 [CONFIG]`.
3. Wpisz `Input Size (words) = 40` i `Output Size (words) = 40`, za każdym razem zatwierdź `ENTER`. `Alarm Severity` odczytaj i zachowaj zgodnie z uzgodnioną reakcją stanowiska. Dobór tej nastawy oraz próba zaniku sieci pozostają OTWARTE.
4. Wybierz `F3 [PREV]`. W kolumnie `Enable` ustaw `F4 [TRUE]`. Jeżeli pojawi się `PENDING`, wykonaj kontrolowany restart. Oczekuj `ONLINE`, gdy adapter czeka na skaner, oraz `RUNNING`, gdy PLC wymienia dane.
5. `MENU → SYSTEM → F1 [TYPE] → Variables`. Otwórz `$EIP_CFG` i sprawdź pole `$KEEP_IO_ADP = FALSE`. Taka wartość każe adapterowi wyzerować przypisane wejścia EtherNet/IP robota po utracie połączenia. W tym samym menu odczytaj `$IO_AUTO_CFG` i `$IO_AUTO_UOP`. Zapisz ich stan i sprawdź po restarcie, że mechanizm autoprzydziału nie nadpisał mapy projektu. Zmiany globalnych ustawień uzgodnij po sprawdzeniu pozostałych urządzeń i UOP. [FANUC EtherNet/IP, §3.2 i §6.2](../../Robot%20M20iD/manuals/R-30iB_Plus_EIP_operator_manual_%5BB-82854EN_03%5D.pdf)

### 4.2. PLC M241 jako skaner

1. Otwórz aktualny [projekt Machine Expert](../../../plc_project/plc_soft.project). W drzewie `Devices` otwórz port Ethernet używany przez skaner, następnie jego `Industrial Ethernet Manager` i istniejący obiekt FANUC. W projekcie występuje `FANUC_Robot_R30iB_Plus`. Otwórz jego kartę `Connections`. Sprawdź adres docelowy na ekranie urządzenia.
2. Otwórz istniejące połączenie przez `Edit Connection` albo przy odtwarzaniu konfiguracji wybierz `Add Connection`. Jeżeli korzystasz z EDS, zainstaluj [dostarczony EDS FANUC](../../Robot%20M20iD/eds/fanucrobot_eip_v900.eds) z poziomu `Tools → Device Repository → Install`. Porównaj z urządzeniem identyfikację z pliku (Vendor 356, Product Type 12, Product Code 4, Revision 3.1). Sprawdź, czy wybrane połączenie umożliwia ustawienie 80 B w obie strony. Dostarczony EDS ma domyślnie 8 B na kierunek. Ustaw parametry połączenia według tej tabeli.

| Pole w Machine Expert | Wartość | Kierunek |
|---|---|---|
| `Scanner to Target (Output)` / `Consuming Assembly` | `Instance 151`, `80 bytes` albo `40 WORD` | PLC → robot |
| `Target to Scanner (Input)` / `Producing Assembly` | `Instance 101`, `80 bytes` albo `40 WORD` | Robot → PLC |
| `Configuration Assembly` | `Instance 100`, rozmiar danych `0 bytes` | Parametr otwarcia połączenia |
| `Trigger Type` | `Cyclic` w obu kierunkach | Dane I/O |
| `RPI O → T` i `RPI T → O` | `32 ms` w obu kierunkach jako punkt wyjścia do próby w odizolowanej celi, zgodnie z domyślną wartością EDS. | OTWARTE dla stanowiska. Odczytaj istniejącą konfigurację i zatwierdź pomiarem. |

3. Otwórz kartę `I/O Mapping` urządzenia. Przypisz jego wejścia (101) do `GVL_Robot.EipInWords[0..39]`, a wyjścia (151) do `GVL_Robot.EipOutWords[0..39]`. Jeżeli edytor pokazuje osobne kanały WORD, przypisz indeks 0 do kanału 0 i postępuj kolejno do 39. `PRG_IO_Read` i `PRG_IO_Write` wykonują konwersję między tablicami WORD i BYTE.
4. W karcie `Connections` zapisz numer połączenia **FANUC**. W trybie online sprawdź diagnostykę tego połączenia oraz aktualizację jego obrazu. Powiąż `GVL_Robot.ScannerHealthy` z kondycją tego połączenia, a `GVL_Robot.ImageFresh` z rzeczywistą aktualnością danych. Numer 257 widoczny w logice napędu dotyczy ATV320. Aktualny eksport ST odczytuje statusy FANUC, a ich źródła trzeba potwierdzić w projekcie natywnym. [Schneider – połączenia cykliczne EtherNet/IP](https://product-help.schneider-electric.com/Machine%20Expert/V2.0/en/ESMEEtherNetIP/ESMEEtherNetIP/D-SE-0056942.html) · [Implementacja PLC–robot](plc-robot-implementation.md)

## 5. DI/DO oraz GI/GO na FANUC

### 5.1. Przypisz zakresy cyfrowe

Mapę DI/DO oraz GI/GO można wprowadzić zbiorczo przez [KRAUSSIO i instrukcję jego importu](../ROBOT/SETUP/README.md). Najpierw skonfiguruj adapter zgodnie z §4.1 i wykonaj audyt na kopii `krauss-robot-test`.

1. `MENU → I/O → F1 [TYPE] → Digital → F3 [IN/OUT]`. Wybierz stronę DI i naciśnij `F2 [CONFIG]`. Wprowadź wiersz DI według tabeli.
2. Wróć do listy przez `F2 [MONITOR]` lub `PREV` zależnie od wersji, wybierz stronę DO przez `F3 [IN/OUT]` i ponownie `F2 [CONFIG]`. Ustaw wiersz DO.
3. Historyczny backup ma DI121–184 i DO121–184 na rack 89, slot 1. Rozszerz przypisanie DI do 248, edytując właściwy wiersz. Jeżeli potrzebujesz dwóch wierszy, drugi zakres ma `DI185–248` i `START = 65`. Zachowaj zatwierdzone przypisania przewodowe, w tym rack 48. Operacja `CLR_ASG` usuwa przypisania globalnie.

| Ekran | `RANGE` | `RACK` | `SLOT` | `START` |
|---|---|---:|---:|---:|
| DI | 121–248 | 89 | 1 | 1 |
| DO | 121–184 | 89 | 1 | 1 |

W DI bieżący kontrakt używa pozycji 121–227. DI228–248 należą do zarezerwowanej części tego bloku. Pełną identyfikację sygnałów według numeru, słowa i bitu podaje [mapping.csv](../ROBOT/COMM/mapping.csv).

### 5.2. Przypisz słowa grupowe

`MENU → I/O → F1 [TYPE] → Group → F3 [IN/OUT] → F2 [CONFIG]`. Na stronie GI, a następnie GO ustaw po jednym wierszu dla każdego numeru z tabeli. Każdy wiersz ma `RACK = 89`, `SLOT = 1` i `NUM PTS = 16`. Z kolumny `START PT` przepisz początek właściwy dla GI albo GO. Kolumna PLC pokazuje indeks w odpowiedniej tablicy od zera.

| Nr GI/GO | GI `START PT` | PLC `EipOutWords` | Sygnał GI (`p2r.`) | GO `START PT` | PLC `EipInWords` | Sygnał GO (`r2p.`) |
|---:|---:|---:|---|---:|---:|---|
| 1 | 129 | 8 | `link.version` | 65 | 4 | `link.version` |
| 2 | 145 | 9 | `link.heartbeat` | 81 | 5 | `link.heartbeat` |
| 3 | 161 | 10 | `area.elevator.reason` | 97 | 6 | `event.blisterFinished.index` |
| 4 | 177 | 11 | `area.source.reason` | 113 | 7 | `event.blisterFinished.stackId` |
| 5 | 193 | 12 | `area.storage.reason` | 129 | 8 | `event.blisterPicked.stackId` |
| 6 | 209 | 13 | `cyl.V501.reason` | 145 | 9 | `event.blisterPlaced.stackId` |
| 7 | 225 | 14 | `cyl.V502.reason` | 161 | 10 | `event.immPickupCompleted.cycleId` |
| 8 | 241 | 15 | `cyl.V503.reason` | 177 | 11 | `event.immPickupCompleted.stackId` |
| 9 | 257 | 16 | `cyl.V504.reason` | 193 | 12 | `event.layerFinished.index` |
| 10 | 273 | 17 | `cyl.V505.reason` | 209 | 13 | `event.layerFinished.stackId` |
| 11 | 289 | 18 | `imm.cycleId` | 225 | 14 | `event.productsPlaced.count` |
| 12 | 305 | 19 | `imm.reason` | 241 | 15 | `event.productsPlaced.cycleId` |
| 13 | 321 | 20 | `imm.unsettledCount` | 257 | 16 | `event.productsPlaced.stackId` |
| 14 | 337 | 21 | `production.blockCode` | 273 | 17 | `event.samplesPlaced.count` |
| 15 | 353 | 22 | `production.expectedProgram` | 289 | 18 | `event.samplesPlaced.cycleId` |
| 16 | 369 | 23 | `production.stackId` | 305 | 19 | `event.samplesPlaced.stackId` |
| 17 | 385 | 24 | `vac.1.blowResult` | 321 | 20 | `event.spacerPlaced.stackId` |
| 18 | 401 | 25 | `vac.1.reason` | 337 | 21 | `event.stackFinished.stackId` |
| 19 | 417 | 26 | `vac.2.blowResult` | 353 | 22 | `production.faultCode` |
| 20 | 433 | 27 | `vac.2.reason` | 369 | 23 | `production.loadMask` |
| 21 | 449 | 28 | `vac.3.blowResult` | 385 | 24 | `production.phase` |
| 22 | 465 | 29 | `vac.3.reason` | 401 | 25 | `production.program` |
| 23 | 481 | 30 | `vac.4.blowResult` | 417 | 26 | `production.step` |
| 24 | 497 | 31 | `vac.4.reason` | 433 | 27 | `production.waitCode` |
| 25 | 513 | 32 | `vac.5.blowResult` | 449 | 28 | `samples.result` |
| 26 | 529 | 33 | `vac.5.reason` | 465 | 29 | `event.rejectsPlaced.count` |
| 27 | 545 | 34 | `imm.batchCount` | 481 | 30 | `event.rejectsPlaced.cycleId` |
| 28 | 561 | 35 | `production.startToken` | 497 | 31 | `event.rejectsPlaced.stackId` |

Porty adaptera 577–640 w kierunku do robota i 513–640 w kierunku do PLC są rezerwą v2. `START` jest liczony od 1 oddzielnie dla wejść i wyjść. Pierwsze użycie `DI[121]` i `DO[121]` zaczyna się od portu 1 odpowiedniego kierunku. Nie mapuj zakresów DI/DO na bity zajęte przez GI/GO.

Po edycji wykonaj restart. Wróć do `CONFIG` i sprawdź status `ACTIV` oraz właściwe zakresy. `PEND` wymaga zastosowania konfiguracji, a `INVAL` sprawdzenia zakresu, opcji i przypisania. Na monitorze Digital i Group sprawdź brak symulacji. [FANUC EtherNet/IP, §6.2](../../Robot%20M20iD/manuals/R-30iB_Plus_EIP_operator_manual_%5BB-82854EN_03%5D.pdf) · [Mapa transportu v2](../ROBOT/COMM/README.md)

## 6. Reference Position 1 i HOME

1. Po zweryfikowaniu modelu G1 ustaw robota w odebranym HOME. Porównaj J1–J6 z `P[1:HOME]` w obu programach. Punkt `P[1:HOME]` jest lokalnym punktem osiowym każdego main. Przy zatwierdzonej korekcie przenieś wartości do źródeł `home.pos` obu trybów i odtwórz LS.
2. Wybierz `MENU → SETUP → F1 [TYPE] → Ref Position`. W grupie `G1` wybierz wiersz **1** i `F3 [DETAIL]`. Wpisz `Comment = HOME`.
3. Ustaw kursor na polu osi i naciśnij `SHIFT + F5 [RECORD]`. Sprawdź odczyt J1–J6. W kolumnie tolerancji `+/−` wpisz odebrane tolerancje każdej osi w stopniach. Ich wartości są OTWARTE do pomiaru rzeczywistego HOME oraz pozycji sąsiednich.
4. W wierszu `Signal definition` wybierz typ `DO` i wpisz `10` **tylko jeśli potrzebujesz osobnego wyjścia HOME i potwierdzisz, że DO[10] jest wolne oraz bez innego źródła zapisu**. Dla próby w ROBOGUIDE możesz użyć wolnego `DO[10]`. Jeżeli HOME ma być przenoszone tylko ramką v2, pozostaw ten dodatkowy sygnał nieprzypisany (`DO[0]`). `DO[156]` zapisuje już `PLC_TX`.
5. Wróć przez `PREV` i ustaw status pozycji na `ENABLE`. Pole `Is a valid HOME`, jeżeli występuje, pozostaw zgodne z konfiguracją urządzenia. Włączenie go może uruchamiać procedurę `HOME_IO`.
6. Obserwuj `@Pos` na ekranie Reference Position i `MENU → I/O → F1 [TYPE] → UOP → UO[7] ATPERCH`. Sprawdź ON w tolerancji i OFF po wyjściu poza tolerancję. Jeżeli użyto dodatkowego DO, sprawdź je w `I/O → Digital → DO`. Po odebraniu powiązania BG sprawdź również `F[425]`, `DO[156]` oraz status HOME w PLC. [FANUC Basic Function, §3.4 i §3.10](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf) · [Uczenie wspólnego HOME](../ROBOT/COMMON/README.md)

## 7. Space Function dla strefy formy

Space Function jest jedynym źródłem informacji o wolnej strefie formy dla blokady procesu. PLC używa tej informacji razem z ważnością wejścia oraz stanem procesu do sterowania pozwoleniem Krauss. Funkcje bezpieczeństwa stanowiska pozostają w dedykowanym układzie.

1. Otwórz `MENU → SETUP → F1 [TYPE] → Space fnct`. Jeśli pozycja jest niedostępna, sprawdź opcje w `STATUS → Version ID`. Fizyczny backup wymienia `Space Check J609`. Na ekranie `Space fnct` wybierz `G1`, wolny wiersz i `[DETAIL]`. Wiersz nr 1 jest przykładem dla celi, w której nie jest zajęty. Ustaw `Enable/Disable = DISABLE` na czas edycji przy zablokowanym zamykaniu formy.
2. Wpisz wartości z tabeli.

| Pole w `Rectangular Space / DETAILED` | Wartość |
|---|---|
| `Comment` | `IMM` |
| `Output Signal` | Typ `DO`, numer odebranego sygnału **SPACE_CLEAR**. Przykład w odizolowanym VRC `DO[250]`, jeżeli wolne. |
| `Input Signal` | Typ `DI`, numer odebranego sygnału **SPACE_ENTRY**. Przykład w odizolowanym VRC `DI[250]`, jeżeli wolne. |
| `Priority` | `High` |
| `Inside/Outside` | `Inside` |
| `Common Space Num` | `0`, jeżeli pole występuje i wpis jest samodzielny. |
| `Alarm Occurs` / `Destination Check` | Jeżeli pola są dostępne, dobierz nastawy na próbie w VRC i zatwierdź reakcję na robocie. OTWARTE. |

3. W `MENU → I/O → F1 [TYPE] → Digital → F3 [IN/OUT] → F2 [CONFIG]` przypisz każdy dedykowany sygnał do jego rzeczywistego `RACK / SLOT / START`. Numery `DI[250]` i `DO[250]` są przykładami logicznymi, a numery kanałów sprzętowych wynikają ze schematu i próby przewodów. Zachowaj polaryzację ON dla zezwolenia lub potwierdzenia stanu. Zgoda SPACE_ENTRY musi być poza DI121–248. SPACE_CLEAR musi mieć jeden zapis z funkcji Space i osobny kanał poza obrazem v2.
4. Sprawdź ramę i TCP w `MENU → SETUP → F1 [TYPE] → Frames → F3 [OTHER] → User Frame` albo `Tool Frame`. Wróć do szczegółów Space i otwórz `[SPACE]` / `SPACE SETUP`. Użyj właściwych UFRAME oraz UTOOL i sprawdź ich numery na ekranie Space. Wpisz `BASIS VERTEX` i `SIDE LENGTH` (X/Y/Z w mm) z pomiaru w zatwierdzonej ramie albo wybierz drugi wierzchołek i naucz narożniki za pomocą `SHIFT + F5 [RECORD]`. Zapisz numer ramy, narzędzia i sześć wartości w protokole. Uwzględnij obrys ramienia, chwytak w skrajnych położeniach, niesione detale i drogę hamowania, ponieważ Space ocenia położenie TCP. Po zmianie ramy ponownie sprawdź strefę.
5. Wróć przez `PREV` i wybierz `ENABLE`. Na ekranie `MENU → SETUP → F1 [TYPE] → General` sprawdź wpływ `Brake on hold`, jeśli pozycja występuje. Zarejestruj reakcję na granicy strefy i na zanik wejścia. Sam natywny HOLD od Space może zwolnić się po powrocie zgody, dlatego w odbiorze sprawdź cały przebieg przy przerwaniu i ponownym dopuszczeniu. [FANUC Basic Function, §3.14 i §3.16](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf)

### Powiązania elektryczne do sprawdzenia w projekcie PLC

W Machine Expert otwórz `Devices → właściwy moduł I/O → I/O Mapping`. Porównaj kanał, adres i zmienną ze schematem P0001 oraz sprawdź je pomiarem na zacisku. W razie rozbieżności najpierw popraw mapę urządzeń i udokumentuj pomiar.

| Sygnał | Powiązanie i stan wymagany |
|---|---|
| Standardowe DO **SPACE_CLEAR** | Do `GVL_IO_RAW.di.ind_robot_mould_space_clear`. ON na zewnątrz, OFF wewnątrz. Przy braku wiarygodnego sygnału PLC odbiera pozwolenie zamknięcia. |
| Standardowe DI **SPACE_ENTRY** | Z `GVL_IO_RAW.dout.ctrl_robot_mould_entry_permit`. ON dopiero po odebraniu KF202, potwierdzeniu blokady zamykania i pełnego otwarcia. Ten sam numer DI wpisz później w `space_entry_di`. |
| Potwierdzenie blokady Krauss | `GVL_IO_RAW.di.ind_imm_mould_closing_blocked`. Powiąż sygnał zwrotny Krauss lub jego odebrane potwierdzenie elektryczne. `DI[171]` jest statusem polecenia PLC w ramce, więc użyj go osobno do śledzenia sekwencji. |
| Ważność wyniku wtrysku | `GVL_IO_RAW.di.ind_imm_reject_result_valid`. Powiąż odebraną informację o ważności wyniku z Krauss. |
| `KF201` / `KF202` | `KEC11/Q0 %QX4.0` i `KEC11/Q1 %QX4.1` według mapy; potwierdź na przewodach i w konfiguracji. KF201 oznacza wolny obszar formy, KF202 pozwolenie zamknięcia. Przy zajęciu lub utracie ważności strefy oba mają być OFF. |
| `spaceConfigured`, `spaceValid`, `immOutputsVerified` | Potwierdź konfigurację i rzeczywistą ważność z diagnostyki. `immOutputsVerified` oraz lokalna kondycja I/O warunkują zapis fizycznych wyjść. Pozostaw blokadę do odbioru. |

W bieżących źródłach `KF203–KF210` pozostają bez zapisu PLC. Przy próbie sprawdź właściciela KF203 i wspólne zasilanie zależnych przekaźników według GAP‑05. [Mapa EUROMAP Krauss](io-mapping-krauss.csv) · [Sekwencja i sygnały strefy](station-integration.md) · [EUROMAP 67](https://www.euromap.org/media/recommendations/67/2015/EU%2067_Ver_1.11_May2015.pdf)

## 8. BG Logic, powiązania kontrolera i start serwisu

1. `MENU → SETUP → F1 [TYPE] → BG Logic`. W trzech wolnych wierszach w kolumnie `PROGRAM` wybierz kolejno `BG_PLC`, `BG_STATUS`, `BG_GUARD`. Ustaw każdemu `MODE = Normal`. `BG_BIND` wykonuje się jawnie, a `PLC_SVC` jest zadaniem TP uruchamianym przez `PLC_LIVE`.
2. Z oboma main zakończonymi, serwisem i BG zatrzymanymi, przy pustym rozliczonym stanowisku wykonaj lokalnie `PLC_INIT`. Po INIT `F[736]` i `F[738]` mają być OFF. Do recovery używa się wspólnego uzgodnienia i `PLC_REC`.
3. Zweryfikuj źródła natywne wg [instrukcji BG](../ROBOT/BG/README.md). Kandydaci do prób w `I/O → UOP` to `UO[2] SYSRDY`, `UO[6] FAULT`, `UO[7] ATPERCH` i `UO[8] TPENBL`. W `MENU → STATUS → F1 [TYPE] → Program` sprawdź pola `Task name`, `Program` i `Status`. Użyj `[NEXT]` do przełączania zadań. Dla obu main potwierdź osobne stany running i paused w programie głównym, podczas CALL/WAIT, po HOLD i ABORT. `PLC_SVC` może pracować, gdy żaden main nie jest aktywny.
4. W [bindings.json](../ROBOT/BG/bindings.json) wpisz potwierdzone odczyty i numer SPACE_ENTRY jako liczbę w `space_entry_di`. Plik obecnie ma wartości `null`. Generator dodatkowo wymaga opisów dla nowych referencji w LS. Obecny słownik nie obejmuje m.in. `UO[7]`, więc taki wybór wymaga uzupełnienia generatora opisów przed zbudowaniem pakietu. Po uzupełnieniu źródeł i słownika wygeneruj LS przez `python -B tools/build_fanuc_tray.py`, sprawdź wynik z `--check`, zaimportuj właściwy pakiet w V9.40 i wykonaj `BG_BIND`. [Generator BG](../tools/fanuc_common.py) · [Generator opisów](../tools/fanuc_descriptions.py)
5. Sprawdź `F[401]` (komplet źródeł). Dopiero po próbach potwierdź `F[402]` (odebrane powiązania) i `F[404]` (sprawdzone zasoby). W `BG Logic` uruchom trzy wiersze przyciskiem `[RUN]` i sprawdź `Running`. Przy sprawdzonej mapie oraz wygaszonych sygnałach procesu ustaw `F[738]` i wykonaj lokalnie `PLC_LIVE`. Potwierdź `F[736]` oraz działanie `PLC_SVC`.
6. Porównaj cykl skanera, RPI i pomiar `$FAST_CLOCK` z nastawami `R[136]=64`, `R[137]=512`, `R[138]=256`, `R[139]=2048` z `PLC_INIT`. Są to wartości próbne w surowych tickach, więc ustal rzeczywiste czasy przed odbiorem. Dokończ dwukierunkową synchronizację, uzgodnij stan i wykonaj `PLC_REC`. Pozwolenie procesu wymaga jawnego dopuszczenia i świeżego fizycznego Start po spełnieniu warunków. [Uruchomienie komunikacji](../ROBOT/COMM/README.md) · [Uruchomienie programów głównych](../ROBOT/COMMON/README.md)

## 9. ROBOGUIDE, web i próba komunikacji

| Narzędzie | Ścieżka | Zastosowanie |
|---|---|---|
| Wirtualny Teach Pendant | Otwórz pendant `Robot Controller1` w `krauss-robot-test` i użyj ścieżek z §2–8. | Host Comm, EtherNet/IP, sprzętowa mapa I/O, Ref Position, Space Function, BG. |
| Robot Web Browser w ROBOGUIDE Classic | `Robot → Robot Web Browser`. | `Current IO Values`, `Current Program States`, alarmy i informacje o kontrolerze. |
| Serwer web fizycznego FANUC | Otwórz stronę pod zatwierdzonym IP robota i użyj istniejącego mechanizmu logowania. | Odczyt diagnostyki. `Robot Tools → Comment Tool`, jeśli dostępne, służy do edycji komentarzy I/O. |
| Import komentarzy w ROBOGUIDE Classic | Prawy przycisk na robocie → `Import I/O Comments`, jeśli dostępne. | Import oczekuje np. `DI,121,Opis`. Projektowe `mapping.csv` i `descriptions.csv` mają inny układ kolumn. |
| VRC z fizycznym PLC | Jeżeli opcja jest zainstalowana, `Cell → Advanced External Device Connection`. Ustaw właściwy NIC, `User Defined Static IP` z wolnym adresem testowym i `Enable IO`, zapisz oraz otwórz celę ponownie. | Zależnie od wersji wymaga opcji adaptera VRC i ustawienia `Options → Robot → Run virtual robots with loopback address`. Użyj odizolowanej sieci, standardowego EtherNet/IP unicast i sprawdź dostępność TCP 44818 oraz UDP 2222. |

Obsługa Remote iPendant i iRProgrammer zależy od opcji kontrolera. Adresację, przypisania i wiązania opisane w instrukcji wykonaj na pendancie oraz w projekcie PLC. [FANUC Browser Robot Tools](https://techtransfer.fanucamerica.com/tech-transfer/browser-robot-tools) · [FANUC iRProgrammer](https://techtransfer.fanucamerica.com/tech-transfer/irprogrammer-introduction-and-first-time-setup) · Pomoc zainstalowanego ROBOGUIDE `SimPRO-Virtual-Robot` i `Advanced-External-Device-Connection`.

| Próba | Oczekiwany wynik |
|---|---|
| Link i obraz | EtherNet/IP `RUNNING`. Po wystartowaniu usług na obu urządzeniach `GI[1]` i `GO[1]` pokazują wersję 2, a `GI[2]` i `GO[2]` zmieniają się. Równolegle sprawdź zdrowie i świeżość po stronie PLC. |
| Kolejność bitów i słów w odizolowanej próbie | W obrazie testowym sprawdź słowo o wartości 1, 32768 i 65535 oraz zgodność LSB/MSB po obu stronach. Przykładowo bity słowa 0 do robota odpowiadają DI121–136, a na powrocie DO121–136. Test na symulatorze bez aktywnych writerów i fizycznych wyjść. |
| HOME | `@Pos`, `UO[7]`, opcjonalny DO HOME i odebrany status w PLC przełączają się przy wejściu i wyjściu z tolerancji. |
| Pełne otwarcie i wjazd | Śledź `DO[149]` (żądanie pełnego otwarcia), KF202, odpowiedź Krauss i `F[444]` (zgoda wejścia). KF202 jest zdjęte przed zgodą wjazdu. `SPACE_CLEAR` przechodzi ON → OFF → ON. Rezerwacja pozostaje do potwierdzonego wyjazdu i zdjęcia żądania. |
| Zajęta lub nieważna strefa | Próba zamknięcia w Auto, Manual, Teach/JOG i w pracy bez robota odbiera zgodę przy zajęciu lub nieważnym sygnale. Zmierz wejścia Krauss i potwierdź reakcję sterownika wtryskarki. |
| Utrata połączenia i odzyskanie | Zanik sieci, restart, zatrzymanie BG/serwisu i utrata ważności wejścia zrywają dopuszczenie. Sprawdź wymuszenia, HOLD/ABORT, sygnał wolnej strefy zatrzymany na ON i błędne potwierdzenie blokady zamknięcia. Powrót łączności lub sygnału nie daje zgody na samoczynny restart produkcji. |

## 10. Backup i przeniesienie na docelowy kontroler

1. Po normalnym uruchomieniu wybierz `MENU → FILE → F5 [UTIL] → Set Device`. Na fizycznym sterowniku wybierz użyty nośnik, np. `USB Disk (UD1:)` lub pendrive pendanta `UT1:`. W ROBOGUIDE Classic wybierz `MC:`. Dla `Robot Controller1` katalog odpowiada `Robot_1/MC` w folderze celi. Wybierz `F5 [UTIL] → Make DIR`, otwórz nowy katalog i dopiero wtedy `F4 [BACKUP] → All of above`. Sprawdź etykietę F4. W Controlled Start może to być `[RESTORE]`. Kopię plikową i kopię celi trzymaj w osobnych katalogach, poza automatycznie aktualizowanym `SavePoints`.
2. Zapisz osobno mapę przez `MENU → I/O → TYPE → Digital → FCTN → Save` (`DIOCFGSV.IO`) oraz konfigurację adaptera przez `I/O → TYPE → EtherNet/IP → FCTN → Save` (`SYSEIP.SV`). Sprawdź obecność `.TP` obu main, programów zależnych i kolekcji oraz zachowanych ustawień systemowych i ramek. Do kopii dołącz aktualne LS, wersję projektu PLC i protokół z wartościami HOME, Space, IP, RPI i przypisań sprzętowych.
3. Przed transferem wykonaj własny backup fizycznej jednostki. Porównaj wersję, opcje, model G1, mastering, narzędzia, ramy i mapę I/O. Z VRC przenoś oddzielnie zweryfikowane programy. Dla konfiguracji stosuj zasady z §11.
4. Po przeniesieniu powtórz odczyt konfiguracji i próby z §9 na docelowej jednostce. Do odbioru wpisz datę, rewizje PLC/robota, wyniki pomiarów i osobę zatwierdzającą. [FANUC Basic Function, rozdział 8](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf) · [FANUC EtherNet/IP, §6.3](../../Robot%20M20iD/manuals/R-30iB_Plus_EIP_operator_manual_%5BB-82854EN_03%5D.pdf)

## 11. Pliki do przygotowania zmian offline

Punktem wyjścia jest aktualny backup **fizycznego kontrolera** wykonany przez `MENU → FILE → F5 [UTIL] → Set Device → UD1:` lub `UT1:`, a potem `F4 [BACKUP] → All of above`. W projekcie jest kopia z 20.10.2026, w której występują wszystkie poniższe pliki binarne. Można z niej skorzystać, jeśli od tej daty konfiguracja fizycznej jednostki się nie zmieniła.

| Plik | Do czego służy |
|---|---|
| `DIOCFGSV.IO` | Binarna kopia **całej** mapy I/O, w tym DI/DO, GI/GO, UOP i komentarzy. Wczytanie obejmuje również przypisania spoza projektu Krauss. Po wczytaniu kopii z fizycznego robota potrzebny jest restart lub Cold Start. |
| `SYSEIP.SV` | Binarna kopia wszystkich ustawień połączeń EtherNet/IP adaptera i skanera. |
| `SYSVARS.SV`, `SYSHOST.SV` | Binarne ustawienia systemowe i współdzielonych hostów. IP i maskę docelowego portu sprawdź w `SETUP → Host Comm → TCP/IP → DETAIL`. |
| `SYSFRAME.SV` | Binarna kopia układów współrzędnych. Potrzebna do porównania, gdy zakres obejmuje ramy lub TCP. |
| `SUMMARY.DG`, `ETHERNET.DG`, opcjonalny `IOCONFIG.DG` | Raporty wersji, opcji, ustawień sieci i przypisań. Służą do analizy. |
| `DIOCFGSV.VA`, `SYSVARS.VA` | Czytelne zrzuty z urządzenia `MD:`. Służą do porównania wartości. Edycja `.VA` nie jest metodą importu ustawień. |

Jeżeli potrzebujesz zrzutów `.VA`, otwórz `MENU → FILE → F5 [UTIL] → Set Device → MD:`. Wybierz plik na liście. Jeżeli kontroler udostępnia `[COPY]` w kolejnym pasku softkeyów, wybierz `[COPY]`, ustaw `To = UD1:` lub `UT1:` i wykonaj `[DO_COPY]`. Drugą drogą jest pobranie z `MD:` przez już dostępne, autoryzowane połączenie FTP. Jeżeli zrzutów nie widać, przydadzą się `SUMMARY.DG`, `ETHERNET.DG` oraz zrzuty ekranów `Digital → CONFIG`, `Group → CONFIG`, `EtherNet/IP`, `Host Comm`, `Ref Position` i `Space fnct`. [FANUC KAREL Reference, tabela 9‑4](https://www.mroelectric.com/static/app/product/pdfs/A05B-2518-C204-EMH.pdf) · [FANUC Basic Function, rozdział 8](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf)

**Do przygotowania pakietu** wystarczą aktualne `DIOCFGSV.IO`, `SYSEIP.SV`, `SUMMARY.DG`, `ETHERNET.DG` oraz dostępny `DIOCFGSV.VA`. Do weryfikacji wszystkich pól systemowych dołącz `SYSVARS.VA` albo zrzuty odpowiednich ekranów. Zachowaj pełny backup do odtworzenia. Kopia fizycznego robota może również posłużyć do odtworzenia kontrolera w odizolowanej kopii celi przez `Robot Creation Method → Create a robot from a file backup`.

**Przeniesienie na fizyczny robot**. Edycję i porównanie mapy można wykonać offline, a konkretne zmiany zatwierdzić na zgodnej wersji VRC. Pliki `.IO` i `.SV` mają format binarny FANUC. `DIOCFGSV.IO` z VRC traktuj jako plik testowy do czasu potwierdzenia zgodności transferu dla danej wersji i opcji. FANUC wskazuje też, że po takim transferze przypisania mogą wymagać ponownej konfiguracji. EtherNet/IP, Host Comm, HOME i Space Function ustaw na fizycznym kontrolerze według zweryfikowanych wartości z §3–7. Zachowaj ustawienia systemowe i mastering fizycznego robota. [FANUC ROBOGUIDE, §2.3 i §8.2](https://my.fanuc.eu/-/media/MyFanuc/Private/Software/ROBOGUIDE/ROBOGUIDE_OPERATORs_MANUAL_B-83234EN_03.ashx)

**Zbiorcze wprowadzanie mapy I/O**. Pakiet KRAUSSIO zawiera skompilowany program `.PC`, osobne wywołania audytu i zapisu oraz instrukcję ponownego odczytu po restarcie. Odbiór wykonaj na zgodnym VRC przed użyciem na fizycznej jednostce. [Pakiet i instrukcja KRAUSSIO](../ROBOT/SETUP/README.md)
