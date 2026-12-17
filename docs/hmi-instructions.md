# HMI Krauss w Vijeo Designer

Instrukcja 20 paneli dla kontraktu `uiContractVersion=4`. Do symboli w tabelach dodaj prefiks `_SoM.MyController.Application.` i podstaw wskazane indeksy. Dostęp R/RW określa [wykaz symboli](hmi-vijeo-symbols.txt). Próby przy docelowym PLC i panelu są otwarte.

## Panele i nawigacja

| Obszar | Panel główny lub Status | Manual | Parametry |
|---|---|---|---|
| Stanowisko | [1 HOME](#panel-1), [2 Zlecenie](#panel-2), [3 Alarmy aktywne](#panel-3), [301 Diagnostyka](#panel-301) | | |
| ST.1 Załadunek | [101](#panel-101) | [111](#panel-111) | [121](#panel-121) |
| ST.2 Winda | [102](#panel-102) | [112](#panel-112) | [122](#panel-122) |
| ST.3 Rozładunek | [103](#panel-103) | [113](#panel-113) | [123](#panel-123) |
| ST.4 Magazyn przekładek | [104](#panel-104) | [114](#panel-114) | [124](#panel-124) |
| ST.5 Robot i chwytak | [105](#panel-105), [201 Wtryskarka](#panel-201) | [115](#panel-115) | [125](#panel-125) |

Na każdym panelu umieść tytuł i odnośniki do 1, 2, 3 i 301. Z HOME otwieraj Status wybranej stacji. Na kartach stacji utrzymuj tę samą kolejność zakładek Status, Manual, Parametry. Wstecz prowadzi z 201 do 105, z Manual i Parametrów do Statusu tej samej stacji, z 2, 3, 101–105 i 301 do HOME. Przy wejściu zapisz numer w `GVL_HMI.hmiV2.link.uiActivePanel`. Zakładki lokalne i okna potwierdzeń dzielą numer panelu.

<a id="szablon"></a>

## Wspólny szablon i obiekty

| Element | Ustawienie |
|---|---|
| Nawigacja | Switch, When Touch → Panel → Change Panel. Dla filtrów, lokalnych zakładek i okien użyj akcji lokalnej. |
| Text Display | Do kodu przypisz [zasób tekstowy](#zasoby-tekstowe). |
| String Display | Odczyt tekstu z PLC lub tekstu lokalnego. Dla diagnostyki PLC użyj STRING[80] i pola wielowierszowego dla dłuższych treści. |
| Lamp | BOOL lub warunek logiczny. Dla `GVL_HMI.vijeo.value.N` przypisz także `GVL_HMI.vijeo.valid.N`. Przy nieważnym odczycie pokaż „Brak danych”. Komendę i fizyczne potwierdzenie pokazuj osobno. |
| Numeric Display | Typ i jednostka według symbolu. Włącz Input Mode tylko dla buforów edycji i pokaż wartość aktywną obok. |
| Switch transakcyjny | Jedna akcja When Touch według protokołu poniżej. Wyłącz Toggle. Obok pokaż powód blokady oraz tekst i kod odpowiedzi. |
| Switch ręczny | Momentary ON z licznikiem przytrzymania lub skrypt nacisk–trzymanie–zwolnienie dla żądania z kilku bitów. |
| Tryb / łącze / dane / sesja | Pokaż `GVL_HMI.hmiV2.state.uiMode`. Osobne lampki dla jakości drivera i świeżości `GVL_HMI.hmiV2.link.uiPlcHeartbeat`, ważności `xDataValid` i uzbrojenia `xArmed`. Tekst z `GVL_HMI.hmiV2.link.sDiag`. |
| Niebieski pasek alarmu | Pokaż `GVL_HMI.vijeo.alarms.activeRows[0]`. Numeric Display dla `code` i `station`, String Display dla `level` i `text`. Widoczność wymaga `valid` i świeżego łącza. Dotknięcie otwiera 3. Przy utracie łącza pokaż „Brak danych”. |
| Potwierdź / Anuluj | Otwórz okno z nazwą czynności dla resetów stanów i uzgodnienia. Potwierdzenie wysyła żądanie, anulowanie zamyka okno. |

Twórz osobny obiekt dla każdej wskazanej wartości i każdego indeksu. Przy numerach logicznych używaj indeksu o jeden mniejszego. [Vijeo Designer 6.2](https://download.se.com/doc/VD-userguide-V6.2/Vijeo-Designer-Starting-guide-English.pdf) · [Momentary ON](https://www.se.com/us/en/faqs/FA232961/).

## Sesja i polecenia

**Sesja.** Przy dobrej jakości łącza i zgodnej wersji zwiększaj `GVL_HMI.hmiV2.link.uiHmiHeartbeat` co 1 s (UINT, 65535 → 0). W akcji globalnej Vijeo `Word → Add` ustaw źródło `1` i cel `uiHmiHeartbeat`. Akcja działa również przed uzbrojeniem. PLC nadzoruje sesję przez 3 s i publikuje ten czas w `GVL_HMI.vijeo.hmiTimeoutMs`. Po uruchomieniu lub utracie sesji wyzeruj `xArmReq`, wszystkie `GVL_HMI.hmiV2.cmd.*.xReq` i bity żądań w `GVL_HMI.vijeo.manual`, `stationManual` oraz `immManual`. Przy neutralnych przyciskach, zerowych `GVL_HMI.hmiV2.rsp.*.xAck` oraz świeżym heartbeat, na świadomy gest operatora ustaw zbocze `GVL_HMI.hmiV2.link.xArmReq`. Poczekaj na `xArmed` i nowe `udiSessionId`, po czym wyzeruj `xArmReq`. Po odtworzeniu łączności wymagaj świeżego gestu. [Osobna sesja serwisowa windy](#panel-112).

**Transakcja.** Obsługuj jedną naraz. W tabelach `K` to klucz ze ścieżki `GVL_HMI.hmiV2.cmd.K.xReq`.

| Etap | Czynność |
|---|---|
| Dostępność | Wymagaj aktualnego łącza, uzbrojonej sesji, ważnych danych i `GVL_HMI.hmiV2.permit.K.xAllowed`. Do komunikatu użyj `permit.K.sReason`. Wyjątek sesji dla windy opisuje ekran 112. |
| When Touch | W `GVL_HMI.hmiV2.cmd.K` zapisz `udiSessionId` i rosnący niezerowy `udiRequestId` (UDINT). Po zapisaniu danych i ID ustaw `xReq=1` i utrzymuj je do ACK. |
| ACK | Przy `GVL_HMI.hmiV2.rsp.K.xAck=1` sprawdź oba ID. Pokaż `uiResult` (1 Przyjęto, 2 Odmowa), `uiReason` i `sReason`. Czynność potwierdza właściwy stan procesu. |
| Koniec | Wyzeruj `xReq` i poczekaj na `xAck=0`. Przy utracie połączenia pokaż brak potwierdzenia. Po uzbrojeniu nowej sesji sprawdź aktualny stan procesu. |

**Przytrzymanie.** Przed żądaniem wpisz `udiSessionId` z łącza do `GVL_HMI.vijeo.stationManual.sessionId` (111–113), `GVL_HMI.vijeo.manual.udiSessionId` (115) lub `GVL_HMI.vijeo.immManual.sessionId` (201). Zacznij od stanu neutralnego. Zwiększaj UINT `holdCounter` danego kanału co 100 ms tylko podczas przytrzymania. PLC nadzoruje każdy licznik osobno przez 500 ms. Zwolnienie, zmiana ekranu lub utrata sesji kończą żądanie i licznik. Po utracie zgody lub konflikcie wymagaj zwolnienia i nowego naciśnięcia. W Auto wyszarz przyciski. Położenie po zwolnieniu wynika z logiki PLC.

Dla kanału PLC `n` na panelach 111–113 użyj `GVL_HMI.vijeo.allowManualPositive[n-1]` lub `allowManualNegative[n-1]`. W `GVL_HMI.vijeo.stationManual` dodatni kierunek to `positive[n-1]`, ujemny `negativeFrom2[n-2]`, a licznik obu kierunków to `holdCounter[n-1]`. Szczególne dopuszczenia serwisowe osi podano na 112.

<a id="parametry-stacji"></a>

## Parametry i reset stacji

Dla każdego pola nastawy pokaż edytowalną wartość obok aktywnego odczytu. Czasy wpisuj jako UDINT w ms, częstotliwości jako REAL w Hz z jedną cyfrą po przecinku. Zakresy podają `GVL_Station.ParameterCfg.minTimeMs`, `maxTimeMs`, `maxHz` i `limitsVerified`. Czasy ruchu i siłownika muszą przekraczać stabilizację. PLC zapisuje `verified` i rewizje. Przy braku zatwierdzenia pokaż „Wymagane zatwierdzenie nastaw w PLC”.

Na 121–124 użyj poniższych elementów, gdzie `n=1…4` to numer stacji. ST.1–ST.4 wymagają postoju, braku recovery i zgodnej rewizji przy Apply. Zablokuj edycję na czas transakcji i odśwież zestaw po przyjęciu. Ilość ST.5 ma osobny bufor i wymaga zamkniętego zlecenia.

| Element | Wiązanie i działanie |
|---|---|
| Rewizja edycji / aktywna | 2 × Numeric Display, `GVL_HMI.vijeo.stationEditRevision[n-1]` i `GVL_HMI.vijeo.stationRevision[n-1]`. Przy różnicy wczytaj ponownie. |
| Zestaw zatwierdzony | 2 × Lamp, `GVL_HMI.vijeo.stationEdit[n-1].verified` i `stationActual[n-1].verified`. Dla 124 użyj `storageEdit.verified` i `storageActual.verified` w tej samej gałęzi. |
| Wczytaj / Anuluj | Transakcja `GVL_HMI.hmiV2.cmd.station{n}ParamReload.xReq`. Wczytuje aktywny zestaw wraz z rewizją i porzuca edycję. |
| Zastosuj | Transakcja `GVL_HMI.hmiV2.cmd.station{n}ParamApply.xReq`. PLC sprawdza cały zestaw i rewizję z chwili wczytania. |
| Reset stanu | Transakcja `GVL_HMI.hmiV2.cmd.station{n}ResetState.xReq` także dla `n=5`. Wymaga potwierdzenia, trybu Manual i postoju. PLC zgłasza potrzebę uzgodnienia i zachowuje ładunki, liczniki i zobowiązania. |

## Zawartość paneli

<a id="panel-1"></a>

### Panel 1 — HOME

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| ST.1 Załadunek / ST.2 Winda / ST.3 Rozładunek / ST.4 Magazyn przekładek / ST.5 Robot | 5 × Switch / Change Panel | Otwórz odpowiednio 101 / 102 / 103 / 104 / 105. Kolor według skonfigurowanych, zatrzaśniętych alarmów tej stacji. Krytyczny czerwony, ostrzeżenie pomarańczowe, nieważne dane szare. | `GVL_HMI.vijeo.alarms.entries[i-1].station`<br>`GVL_HMI.vijeo.alarms.entries[i-1].configured`<br>`GVL_HMI.vijeo.alarms.entries[i-1].latched`<br>`GVL_HMI.vijeo.alarms.entries[i-1].critical`<br>`GVL_HMI.hmiIo.dataValid`<br>`GVL_HMI.hmiV2.state.xRobotDataValid` |
| Auto | Switch / transakcja | Poproś o tryb automatyczny po rozliczeniu operacji. | `GVL_HMI.hmiV2.cmd.modeAuto.xReq` |
| Manual | Switch / transakcja | Poproś o tryb ręczny po zatrzymaniu. | `GVL_HMI.hmiV2.cmd.modeManual.xReq` |
| Praca z robotem — Włącz | Switch / transakcja | Włącz współpracę przy potwierdzonym HOME i rozliczonych operacjach. | `GVL_HMI.hmiV2.cmd.robotEnable.xReq` |
| Praca z robotem — Wyłącz | Switch / transakcja | Wyłącz współpracę po zatrzymaniu, przy potwierdzonym HOME. | `GVL_HMI.hmiV2.cmd.robotDisable.xReq` |
| Praca z robotem / HOME | 2 × Lamp | Pokaż przyjętą opcję oraz HOME potwierdzone w sesji z rozpoznanym ładunkiem. | `GVL_HMI.hmiV2.state.xWorkWithRobot`<br>`GVL_HMI.hmiV2.state.xRobotHomeValid` |
| Reset alarmów | Switch / transakcja | Zażądaj skasowania po usunięciu przyczyny. Wznowienie wymaga odrębnej czynności. | `GVL_HMI.hmiV2.cmd.resetFaults.xReq` |
| Zlecenie / produkcja / wykonanie | 3 × Text Display | Opisy kodów jak na panelu 2. | `GVL_HMI.hmiV2.state.uiOrderState`<br>`GVL_HMI.hmiV2.state.uiProduction`<br>`GVL_HMI.hmiV2.state.uiExecutionState` |
| Pauza / Wznów / stan pauzy | 2 × Switch + 2 × Lamp | Użyj [zestawu z panelu 2](#panel-2). | Jak na panelu 2 |
| Gotowość na fizyczny START · lampka i tekst | Lamp + String Display | Wyświetl pozwolenie na Start oraz powód blokady. | `GVL_HMI.hmiV2.state.xCanPhysicalStart`<br>`GVL_HMI.hmiV2.state.sStartBlockReason` |
| PLC/HMI / FANUC / Festo / ATV320 | 4 × Lamp | HMI według jakości drivera i zmiany heartbeat. FANUC według aktualności ramki i heartbeat, również podczas uzgodnienia. Bramka Festo według świeżości i diagnostyki BAT100, napęd według komunikacji. | `GVL_HMI.hmiV2.link.uiPlcHeartbeat`<br>`GVL_HMI.hmiV2.state.xRobotDataValid`<br>`GVL_Station.Inputs.gatewayHealthy`<br>`GVL_Station.Inputs.imageFresh`<br>`GVL_HMI.vijeo.modules[0]`<br>`GVL_HMI.hmiStatus.xVfdCommOk` |
| Krytyczne / ostrzeżenia | 2 × Numeric Display + Switch / Change Panel | Oblicz lokalnie liczbę skonfigurowanych zatrzaśniętych rekordów odpowiedniej klasy. Dotknięcie otwiera panel 3. | `GVL_HMI.vijeo.alarms.entries[i-1].configured`<br>`GVL_HMI.vijeo.alarms.entries[i-1].latched`<br>`GVL_HMI.vijeo.alarms.entries[i-1].critical` |
| Komunikat procesu | String Display (lokalny) | Gdy PLC oczekuje na odbiór, pokaż „Odbierz stos lub pojemnik”. Przy wymaganym uzgodnieniu pokaż komunikat i numer ekranu 301. | `GVL_HMI.hmiV2.station.waitingPickup`<br>`GVL_HMI.hmiV2.state.xRecoveryRequired` |

<a id="panel-2"></a>

### Panel 2 — ZLECENIE

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Pojemniki / Blistry | 2 × Switch / akcja zapisu wartości | Przy zamkniętym zleceniu i uzbrojonej sesji zapisz 1 dla Pojemników albo 2 dla Blistrów. Podświetl wybór z odczytu bufora. Zezwolenie orderOpen steruje przyciskiem Start zlecenia. | RW `GVL_HMI.hmiV2.edit.uiProgram` |
| Start zlecenia | Switch / transakcja | Zatwierdź wybraną produkcję i otwórz zlecenie. Ruch rozpoczyna fizyczny Start, FANUC uruchamia operator na robocie. | `GVL_HMI.hmiV2.cmd.orderOpen.xReq` |
| Koniec zlecenia | Switch / transakcja | PLC rozlicza rozpoczęte operacje, opróżnia stację i czeka na odbiór przy B304. Przy żądaniu z postoju opróżnianie wymaga fizycznego Start. | `GVL_HMI.hmiV2.cmd.orderEnd.xReq` |
| Pauza | Switch / transakcja | Zatrzymaj automat lub opróżnianie po rozliczeniu rozpoczętych operacji. PLC blokuje nowe operacje i zachowuje zlecenie. | `GVL_HMI.hmiV2.cmd.pause.xReq` |
| Wznów | Switch / transakcja | Wznów pracę po pauzie zadanej z HMI i po spełnieniu warunków Startu. | `GVL_HMI.hmiV2.cmd.resume.xReq` |
| Pauza z HMI | 2 × Lamp | Pokaż „Kończenie operacji” podczas przechodzenia do pauzy i „Pauza” po rozliczeniu operacji. | `GVL_HMI.hmiV2.state.xHmiPausePending`<br>`GVL_HMI.hmiV2.state.xHmiPaused` |
| Zatwierdzona produkcja | 2 × Text Display | Pokaż oba kody według słownika i oddziel zatwierdzoną produkcję od edycji. | `GVL_HMI.hmiV2.state.uiProduction`<br>`GVL_HMI.hmiV2.actual.uiProgram` |
| Stan zlecenia | Text Display | Według słownika. | `GVL_HMI.hmiV2.state.uiOrderState` |
| Stan wykonania | Text Display + Lamp | Stan według słownika i osobna lampka pauzy. | `GVL_HMI.hmiV2.state.uiExecutionState`<br>`GVL_HMI.hmiV2.station.paused` |
| Operacje rozliczone / nierozliczone wtryski / transfer / krok opróżniania / odbiór | Lamp + Numeric Display + Lamp + Text Display + Lamp | Pokaż operacje rozliczone, liczbę nierozliczonych wtrysków, transfer w toku, etap opróżniania i oczekiwanie na odbiór. Stop i Pauza wstrzymują opróżnianie po bieżącej operacji. Zakończenie zlecenia potwierdza powrót stanu zlecenia do 0. | `GVL_HMI.hmiV2.state.xOpsSettled`<br>`GVL_HMI.hmiV2.state.uiUnsettled`<br>`GVL_Station.Transport.busy`<br>`GVL_HMI.hmiV2.station.drainStep`<br>`GVL_HMI.hmiV2.station.waitingPickup` |
| Stacja pusta | Lamp trójstanowa | Wymagaj aktualnych danych i uzgodnionego modelu. Pokaż „Pusta”, „Zajęta” lub „Stan nieznany”. | `GVL_HMI.hmiV2.station.emptyConfirmed`<br>`GVL_HMI.hmiV2.station.materialKnown`<br>`GVL_HMI.hmiV2.station.dataValid` |
| Detale na wtrysk | Numeric Display + Switch / Change Panel | Pokaż aktualną ilość w sztukach. Przycisk „Zmień ilość” otwiera 125. | `GVL_HMI.hmiV2.actual.uiBatchCount`<br>Przycisk → 125 |
| Fizyczny START / gotowość | Lamp + String Display | Pokaż gotowość do uruchomienia i wznowienia fizycznym przyciskiem Start. | `GVL_HMI.hmiV2.state.xCanPhysicalStart`<br>`GVL_HMI.hmiV2.state.sStartBlockReason` |

Potwierdzenie transakcji Pauza oznacza przyjęcie polecenia. Osiągnięcie pauzy potwierdza `xHmiPaused`. Fizyczny Stop i zdarzenia wymagające uzgodnienia odbierają możliwość użycia przycisku Wznów. Po utracie sesji panel wymaga nowej transakcji po ponownym uzbrojeniu.

<a id="panel-3"></a>

### Panel 3 — ALARMY

Ustaw tytuł „Alarmy aktywne”. PLC przekazuje maksymalnie 12 zgłoszeń z aktywną przyczyną, od najnowszego na górze. Gdy kilka przyczyn pojawi się w tym samym skanie, pierwszy jest większy kod. Po ustąpieniu przyczyny lista od razu przesuwa kolejne wpisy w górę. Jeśli ta sama przyczyna wróci, wpis jest ponownie traktowany jako nowy.

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Wiersz 1–12 · Kod / Stacja / Treść | 2 × Numeric Display + String Display | Wiersz 1 czyta indeks `[0]`, wiersz 12 indeks `[11]`. We wszystkich trzech polach danego wiersza ustaw ten sam indeks. Pole `valid` steruje widocznością wszystkich pól tego wiersza. | `GVL_HMI.vijeo.alarms.activeRows[i-1].code`<br>`GVL_HMI.vijeo.alarms.activeRows[i-1].station`<br>`GVL_HMI.vijeo.alarms.activeRows[i-1].text`<br>`GVL_HMI.vijeo.alarms.activeRows[i-1].valid` |
| Liczba aktywnych | Numeric Display | Pokaż łączną liczbę aktywnych zgłoszeń. Wynik powyżej 12 oznacza, że lista pokazuje 12 najnowszych. | `GVL_HMI.vijeo.alarms.activeCount` |
| Potwierdź alarmy | Switch / transakcja | Zarejestruj potwierdzenie w PLC. Aktywny wpis zachowuje pozycję. | `GVL_HMI.hmiV2.cmd.alarmAckAll.xReq` |
| Reset alarmów | Switch / transakcja | Kasuj zatrzaśnięcia zgodnie z polityką PLC po ustąpieniu przyczyny. Reset przy utrzymanej przyczynie pozostawia wpis na liście. | `GVL_HMI.hmiV2.cmd.resetFaults.xReq` |

W polach widoczności połącz `valid` z dobrą jakością komunikacji i świeżym `GVL_HMI.hmiV2.link.uiPlcHeartbeat`. Przy utracie łącza ukryj wiersze i licznik oraz pokaż „Brak danych”. Przy aktualnych danych i `activeCount=0` pokaż „Brak aktywnych alarmów”.

Poziom na pasku pochodzi z pola `level`. PLC wysyła `Warning` dla skonfigurowanego ostrzeżenia, `Alarm` dla skonfigurowanego alarmu krytycznego, a dla źródła bez zatwierdzonej klasy wysyła „Klasa niezatwierdzona”. Stacja `0` oznacza brak przypisanej stacji. Stacje i klasy ID 1–11 wynikają z kodu. Pozostałe klasy podaje konfiguracja PLC. [Katalog alarmów](station-alarm-catalog.csv).

<a id="panel-101"></a>

### Panel 101 — ST.1 — STATUS · Załadunek

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Schemat P1 / P2 / P3 | 3 × Lamp | Pokaż zajętość po filtracji i ważność danej pozycji. B101=P1, B102=P2, B103=P3. | P1 `GVL_HMI.vijeo.occupied[0]`<br>`GVL_HMI.vijeo.positionsValid[0]`<br>P2 `GVL_HMI.vijeo.occupied[1]`<br>`GVL_HMI.vijeo.positionsValid[1]`<br>P3 `GVL_HMI.vijeo.occupied[2]`<br>`GVL_HMI.vijeo.positionsValid[2]` |
| Bariera załadunku · lampka i tekst | Lamp + Text Display | Przerwana / wolna przy ważnym odczycie. Osobna bariera wymaga potwierdzenia mapy GAP-01. Dla zatwierdzenia przejazdu całego stosu brak osobnego publicznego bitu. | `GVL_HMI.hmiIo.barrierBlocked`<br>`GVL_HMI.hmiIo.barrierValid` |
| Krańcówki V101–V110 | 2 × Lamp na siłownik | HOME i WORK dla każdej strony. | `GVL_HMI.vijeo.value.ind_V{nr}_HP`, `GVL_HMI.vijeo.value.ind_V{nr}_WP`, nr 101–110 |
| Ruch i ostrzeżenie grup | 2 × Lamp + String Display na parę | Mapowanie grup, indeksów i ostrzeżeń podaje tabela poniżej. | `GVL_HMI.hmiStatus.xM{m}_Busy`, `GVL_HMI.vijeo.alarms.entries[a].active`, `GVL_HMI.hmiStatus.sM{m}DiagText` |
| Taśma · lampka komendy, kierunek, diagnostyka | Lamp + Text Display + String Display | Lampka wskazuje końcową komendę PLC. Kierunek (INT) wyświetl jako 1 naprzód, −1 wstecz, 0 postój. Przy wyłączonej komendzie pokaż brak komendy ruchu. Tekst obok grafiki. | `GVL_HMI.hmiStatus.xConvTopRunning`<br>`GVL_HMI.hmiStatus.iConvTopDirection`<br>`GVL_HMI.hmiStatus.sConvTopDiagText` |
| Krok przepływu / opis · liczba i tekst | Numeric Display + String Display | Pokaż kod kroku i opis diagnostyczny PLC. Zajętość P1 i stan sekwencji służą do oceny miejsca na nowy stos. | `GVL_HMI.hmiStatus.uiTopFlowState`<br>`GVL_HMI.hmiStatus.sTopFlowDiagText` |
| Przekazanie P3 / aktualny transfer · lampki i tekst | 2 × Lamp + 2 × Text Display | Pokaż gotowość i rezerwację pobrania P3 przy ważnym obszarze. Wyświetl właściciela i operację transportu według słownika panelu 301. | `GVL_HMI.vijeo.sourceArea.valid`<br>`GVL_HMI.vijeo.sourceArea.ready`<br>`GVL_HMI.vijeo.sourceArea.reserved`<br>`GVL_HMI.hmiV2.station.owner`<br>`GVL_HMI.hmiV2.station.action_` |

| Para | Grupa PLC `m` | Indeks alarmu `a` |
|---|---:|---:|
| V101/V102 | 2 | 1 |
| V103/V104 | 3 | 2 |
| V105/V106 | 4 | 3 |
| V107/V108 | 1 | 0 |
| V109/V110 | 5 | 4 |

<a id="panel-111"></a>

### Panel 111 — ST.1 — MANUAL · Załadunek

Powtórz lampki krańcówek, ruchu i ostrzeżeń oraz komendę, kierunek i diagnostykę taśmy z [101](#panel-101).

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Transporter naprzód | Switch / Momentary ON | Trzymaj, aby żądać ruchu taśmy w dostępnym kierunku naprzód. | `GVL_HMI.vijeo.stationManual.positive[0]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[0]` |
| V101/V102 WORK / HOME | 2 × Switch / Momentary ON | Wspólny kierunek dla pary M2. Postój górnej taśmy i wolny obszar wymagane. | `GVL_HMI.vijeo.stationManual.positive[5]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[4]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[5]` |
| V103/V104 WORK / HOME | 2 × Switch / Momentary ON | Wspólny kierunek dla pary M3. Postój górnej taśmy i wolny obszar wymagane. | `GVL_HMI.vijeo.stationManual.positive[6]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[5]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[6]` |
| V105/V106 WORK / HOME | 2 × Switch / Momentary ON | Wspólny kierunek dla pary M4. Postój górnej taśmy i wolny obszar wymagane. | `GVL_HMI.vijeo.stationManual.positive[7]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[6]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[7]` |
| V107/V108 WORK / HOME | 2 × Switch / Momentary ON | Wspólny kierunek dla pary M1. Postój górnej taśmy i wolny obszar wymagane. | `GVL_HMI.vijeo.stationManual.positive[4]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[3]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[4]` |
| V109/V110 WORK / HOME | 2 × Switch / Momentary ON | Wspólny kierunek dla pary M5. Postój górnej taśmy i wolny obszar wymagane. | `GVL_HMI.vijeo.stationManual.positive[8]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[7]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[8]` |
| Wymagane wznowienie | 5 × Lamp | W kolejności par V101/V102, V103/V104, V105/V106, V107/V108 i V109/V110 pokaż wymóg usunięcia przyczyny, resetu i świeżego polecenia. | `GVL_HMI.vijeo.localRestartRequired[1]`<br>`GVL_HMI.vijeo.localRestartRequired[2]`<br>`GVL_HMI.vijeo.localRestartRequired[3]`<br>`GVL_HMI.vijeo.localRestartRequired[0]`<br>`GVL_HMI.vijeo.localRestartRequired[4]` |
| Postój / rezerwacja / właściciel | 2 × Lamp + Text Display | Pokaż warunki blokujące żądanie. | `GVL_HMI.vijeo.beltsStopped[0]`<br>`GVL_HMI.vijeo.sourceArea.reserved`<br>`GVL_HMI.hmiV2.station.owner` |

<a id="panel-121"></a>

### Panel 121 — ST.1 — PARAMETRY · Załadunek

Dodaj [wspólne kontrolki parametrów i resetu](#parametry-stacji).

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Stabilizacja | Numeric Display / Input Mode + Numeric Display / odczyt | ms, filtr przepływu i potwierdzeń grup. | Edycja `GVL_HMI.vijeo.stationEdit[0].sensorStableMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[0].sensorStableMs` |
| Zwłoka zatrzymania taśmy | Numeric Display / Input Mode + Numeric Display / odczyt | ms, oczekiwanie po wyłączeniu. | Edycja `GVL_HMI.vijeo.stationEdit[0].stopDelayMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[0].stopDelayMs` |
| Timeout transferu | Numeric Display / Input Mode + Numeric Display / odczyt | ms, nadzór ruchu. | Edycja `GVL_HMI.vijeo.stationEdit[0].moveTimeoutMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[0].moveTimeoutMs` |
| Timeout siłowników | Numeric Display / Input Mode + Numeric Display / odczyt | ms, wspólny próg pięciu grup. | Edycja `GVL_HMI.vijeo.stationEdit[0].actuatorTimeoutMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[0].actuatorTimeoutMs` |

PLC stosuje jeden zestaw czasów ST.1. Indywidualne progi 5 par i osobny timeout oczekiwania na stopery pozostają poza edycją v4.

<a id="panel-102"></a>

### Panel 102 — ST.2 — STATUS · Winda

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Poziomy windy B201–B204 | 4 × Lamp | Górny, pośredni górny, pośredni dolny, dolny. | `GVL_HMI.vijeo.value.ind_B{nr}`, nr 201–204 |
| B205 · obecność na wysokości czujnika | Lamp | Użyj osobnej ważności lokalnego wejścia. | `GVL_HMI.vijeo.value.ind_B205`<br>`GVL_HMI.vijeo.valid.ind_B205` |
| P4 — ładunek na windzie | Lamp + Text Display | Stan zapamiętany przez model materiału. Przy braku uzgodnienia pokaż „Stan nieznany”. Odsłonięcie B205 podczas pozycjonowania nie oznacza utraty ładunku. | `GVL_HMI.vijeo.stationOccupied[3]`<br>`GVL_HMI.hmiV2.station.materialKnown`<br>`GVL_HMI.hmiV2.station.dataValid` |
| V201 | 2 × Lamp | Krańcówki HOME / WORK. Dla każdej lampki zastosuj jej własny bit valid. | `GVL_HMI.vijeo.value.ind_V201_HP`<br>`GVL_HMI.vijeo.value.ind_V201_WP` |
| V202 | 2 × Lamp | Krańcówki HOME / WORK. Dla każdej lampki zastosuj jej własny bit valid. | `GVL_HMI.vijeo.value.ind_V202_HP`<br>`GVL_HMI.vijeo.value.ind_V202_WP` |
| V203 | 2 × Lamp | Krańcówki HOME / WORK. Dla każdej lampki zastosuj jej własny bit valid. | `GVL_HMI.vijeo.value.ind_V203_HP`<br>`GVL_HMI.vijeo.value.ind_V203_WP` |
| Pozycjonery V201–V203 · komenda i ostrzeżenie | 2 × Lamp na pozycjoner | Komenda WORK i właściwy aktywny alarm. | `GVL_HMI.vijeo.value.ctrl_V{nr}`, nr 201–203, `GVL_HMI.vijeo.alarms.entries[a].active`, a 5, 6, 7 |
| Taśma · lampka komendy, kierunek, diagnostyka | Lamp + Text Display + String Display | Lampka wskazuje końcową komendę PLC. Kierunek INT 1 „IN”, −1 „OUT”, 0 „Postój”. Przy wyłączonej komendzie pokaż „Brak komendy ruchu”. Tekst PLC obok grafiki. | `GVL_HMI.hmiStatus.xConvElevRunning`<br>`GVL_HMI.hmiStatus.iConvElevDirection`<br>`GVL_HMI.hmiStatus.sConvElevDiagText` |
| Oś windy · pole Hz, stan i diagnostyka | Numeric Display + Text Display + 2 × Lamp + String Display | Częstotliwość rzeczywista, REAL w Hz (0,0). Wymagaj komunikacji ATV i ważnego pomiaru. Tekst stanu według słownika windy. | `GVL_HMI.hmiStatus.rElevFreq_Hz`<br>`GVL_HMI.hmiStatus.xVfdCommOk`<br>`GVL_Station.DriveFrequencyValid`<br>`GVL_HMI.hmiStatus.uiElevState`<br>`GVL_HMI.hmiStatus.xElevBusy`<br>`GVL_HMI.hmiStatus.xElevFault`<br>`GVL_HMI.hmiStatus.sElevDiagText` |
| V201/V202 — ruch grupy | Lamp | Ruch co najmniej jednego z dwóch pozycjonerów. | `GVL_HMI.hmiStatus.xM6_Busy` |
| Bieżący stos | Numeric Display / odczyt | Liczba blistrów w bieżącym kontekście. Pokaż w trybie Blistry. | `GVL_HMI.hmiStatus.uiTraysDone`<br>`GVL_HMI.hmiV2.state.uiProduction` |

<a id="panel-112"></a>

### Panel 112 — ST.2 — MANUAL · Winda

Powtórz lampki B201–B205, krańcówki V201–V203 oraz odczyt Hz, stan i diagnostykę osi z [102](#panel-102).

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Oś windy — góra / dół | 2 × Switch / Momentary ON | Żądaj ruchu osi tylko przy trzymaniu. Kod ustawia ręczną prędkość wolną. W serwisie użyj osobnych zezwoleń dla obu kierunków. | `GVL_HMI.vijeo.stationManual.positive[3]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[2]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[3]` |
| Tryb serwisowy windy | Switch / transakcja | Każde przyjęte naciśnięcie przełącza KF601. Lampkę powiąż z komendą wyjścia. | `GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.xReq`<br>`GVL_HMI.hmiStatus.xElevatorMaintenanceActive` |
| Taśma windy — IN / OUT | 2 × Switch / Momentary ON | Dodatni kierunek załącza IN, ujemny załącza OUT. Potwierdź etykiety kierunków na maszynie. | `GVL_HMI.vijeo.stationManual.positive[1]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[0]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[1]` |
| V201 lewy pozycjoner blistrów — WORK / HOME | 2 × Switch / Momentary ON | Żądaj osobno wybranego położenia. | `GVL_HMI.vijeo.stationManual.positive[9]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[8]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[9]` |
| V202 prawy pozycjoner blistrów — WORK / HOME | 2 × Switch / Momentary ON | Żądaj osobno wybranego położenia. | `GVL_HMI.vijeo.stationManual.positive[10]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[9]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[10]` |
| V203 pozycjoner pojemnika — WORK / HOME | 2 × Switch / Momentary ON | Żądaj osobno wybranego położenia. | `GVL_HMI.vijeo.stationManual.positive[11]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[10]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[11]` |
| Blokady | Lamp | Postój taśmy, zajętość osi, rezerwacja obszaru windy. | `GVL_HMI.vijeo.beltsStopped[1]`<br>`GVL_HMI.hmiStatus.xElevBusy`<br>`GVL_HMI.vijeo.elevatorAreaReserved` |
| Wymagane wznowienie | 3 × Lamp | W kolejności V201, V202, V203 pokaż wymóg resetu i nowego naciśnięcia po usunięciu przyczyny. | `GVL_HMI.vijeo.localRestartRequired[5]`<br>`GVL_HMI.vijeo.localRestartRequired[7]`<br>`GVL_HMI.vijeo.localRestartRequired[6]` |

Tryb serwisowy i jog osi używają `GVL_HMI.hmiV2.link.xElevatorServiceArmed`. Uzbrajaj go przez zwykły ARM także przy `xDataValid=FALSE`, jeśli driver i heartbeat PLC są aktualne. Przed żądaniem wpisz nowy `udiSessionId` do `GVL_HMI.vijeo.stationManual.sessionId`. Przycisk KF601 korzysta z transakcji `elevatorMaintenanceToggle` i pozwolenia PLC dla tego klucza. Przy aktywnym serwisie strzałki korzystają z `GVL_HMI.hmiStatus.xElevatorServiceUpAllowed` i `xElevatorServiceDownAllowed`. Zwolnij oś i wycofaj żądanie KF601 przy wyjściu, utracie sesji serwisowej lub zezwolenia. Taśma i pozostałe żądania wymagają zwykłego `xArmed`.

<a id="panel-122"></a>

### Panel 122 — ST.2 — PARAMETRY · Winda

Dodaj [wspólne kontrolki parametrów i resetu](#parametry-stacji).

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Stabilizacja | Numeric Display / Input Mode + Numeric Display / odczyt | ms, stabilizacja pozycji siłowników, postoju i przekazania. | Edycja `GVL_HMI.vijeo.stationEdit[1].sensorStableMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[1].sensorStableMs` |
| Nadzór zatrzymania | Numeric Display / Input Mode + Numeric Display / odczyt | ms, zatrzymanie windy i zwłoka odwrócenia taśmy. | Edycja `GVL_HMI.vijeo.stationEdit[1].stopDelayMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[1].stopDelayMs` |
| Nadzór przejazdu | Numeric Display / Input Mode + Numeric Display / odczyt | ms, przejazd, zwolnienie P4 i nadzór potwierdzenia P4. | Edycja `GVL_HMI.vijeo.stationEdit[1].moveTimeoutMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[1].moveTimeoutMs` |
| Timeout pozycjonerów | Numeric Display / Input Mode + Numeric Display / odczyt | ms, wspólny próg V201/V202/V203. | Edycja `GVL_HMI.vijeo.stationEdit[1].actuatorTimeoutMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[1].actuatorTimeoutMs` |
| Wolna prędkość | Numeric Display / Input Mode + Numeric Display / odczyt | Hz, wartość dodatnia. | Edycja `GVL_HMI.vijeo.elevatorSpeedEdit.slowHz`<br>Aktywna `GVL_HMI.vijeo.elevatorSpeedActual.slowHz` |
| Szybka prędkość | Numeric Display / Input Mode + Numeric Display / odczyt | Hz, od wolnej do zweryfikowanego maksimum napędu. | Edycja `GVL_HMI.vijeo.elevatorSpeedEdit.fastHz`<br>Aktywna `GVL_HMI.vijeo.elevatorSpeedActual.fastHz` |

Liczba blistrów w stosie oraz osobne progi Blistry/Pojemniki, próg zatrzymania w Hz i czasy dla każdego siłownika nie mają operatorskiego Apply w tym zestawie. W programie Blistry liczbę tacek w stosie ustala nastawa FANUC traysPerStack. Liczbę detali na wtrysk ustawia się na 125.

<a id="panel-103"></a>

### Panel 103 — ST.3 — STATUS · Rozładunek

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| B301 | Lamp | Strefa wyjazdu z windy wolna po potwierdzeniu polaryzacji B301. | `GVL_HMI.vijeo.value.ind_B301` |
| B302 / P5 | Lamp | Obecność ładunku na pozycji P5. | `GVL_HMI.vijeo.value.ind_B302` |
| B303 / P6 | Lamp | Obecność ładunku na pozycji P6. | `GVL_HMI.vijeo.value.ind_B303` |
| B304 / P7 | Lamp | Obecność ładunku na pozycji P7. | `GVL_HMI.vijeo.value.ind_B304` |
| V301/V302 lewy | 2 × Lamp | Krańcówki HOME / WORK. Dla każdej lampki zastosuj jej własny bit valid. | `GVL_HMI.vijeo.value.ind_V301_HP`<br>`GVL_HMI.vijeo.value.ind_V301_WP` |
| V301/V302 prawy | 2 × Lamp | Krańcówki HOME / WORK. Dla każdej lampki zastosuj jej własny bit valid. | `GVL_HMI.vijeo.value.ind_V302_HP`<br>`GVL_HMI.vijeo.value.ind_V302_WP` |
| V301/V302 · komenda i ostrzeżenie | 3 × Lamp | Końcowe komendy HOME i WORK oraz aktywny alarm. | `GVL_HMI.vijeo.unloadCoils[0].home`<br>`GVL_HMI.vijeo.unloadCoils[0].work`<br>`GVL_HMI.vijeo.alarms.entries[8].active` |
| V303/V304 lewy | 2 × Lamp | Krańcówki HOME / WORK. Dla każdej lampki zastosuj jej własny bit valid. | `GVL_HMI.vijeo.value.ind_V303_HP`<br>`GVL_HMI.vijeo.value.ind_V303_WP` |
| V303/V304 prawy | 2 × Lamp | Krańcówki HOME / WORK. Dla każdej lampki zastosuj jej własny bit valid. | `GVL_HMI.vijeo.value.ind_V304_HP`<br>`GVL_HMI.vijeo.value.ind_V304_WP` |
| V303/V304 · komenda i ostrzeżenie | 3 × Lamp | Końcowe komendy HOME i WORK oraz aktywny alarm. | `GVL_HMI.vijeo.unloadCoils[1].home`<br>`GVL_HMI.vijeo.unloadCoils[1].work`<br>`GVL_HMI.vijeo.alarms.entries[9].active` |
| Taśma · lampka komendy, kierunek, diagnostyka | Lamp + Text Display + String Display | Lampka wskazuje końcową komendę PLC. Kierunek (INT) wyświetl jako 1 naprzód, −1 wstecz, 0 postój. Przy wyłączonej komendzie pokaż brak komendy ruchu. Tekst obok grafiki. | `GVL_HMI.hmiStatus.xConvBottomRunning`<br>`GVL_HMI.hmiStatus.iConvBottomDirection`<br>`GVL_HMI.hmiStatus.sConvBottomDiagText` |
| Wydanie pojedyncze | 3 × Lamp | Gotowość do naciśnięcia przycisku lokalnego, wydawanie przez właściciela LOCAL (30), następnie „Odbierz stos lub pojemnik”. Kolejne wydanie po odbiorze przy B304. | Gotowość `GVL_HMI.hmiV2.station.localReady`<br>Wydawanie `GVL_HMI.hmiV2.station.owner`<br>`GVL_Station.Transport.busy`<br>Odbiór `GVL_HMI.hmiV2.station.waitingPickup` |
| Krok rozładunku / przyczyna / opróżnianie | Text Display + String Display + Lamp + Text Display | Wyświetl stan rozładunku według słownika, opis PLC i oddzielny krok pełnego opróżniania z panelu 2. Koniec zlecenia obsługuje ekran 2. | `GVL_HMI.hmiStatus.uiBottomState`<br>`GVL_HMI.hmiStatus.sBottomDiagText`<br>`GVL_HMI.hmiV2.station.draining`<br>`GVL_HMI.hmiV2.station.drainStep` |

<a id="panel-113"></a>

### Panel 113 — ST.3 — MANUAL · Rozładunek

Powtórz lampki B301–B304, krańcówki V301–V304 oraz komendę, kierunek i diagnostykę taśmy z [103](#panel-103).

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Taśma rozładunku — na zewnątrz | Switch / Momentary ON | PLC obsługuje kierunek KF31. Kierunek do windy czeka na potwierdzenie wyjścia i napędu. | `GVL_HMI.vijeo.stationManual.positive[2]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[2]` |
| V301/V302 — WORK / HOME | 2 × Switch / Momentary ON | Wspólne żądanie pierwszej pary przy zatrzymanej taśmie. | `GVL_HMI.vijeo.stationManual.positive[12]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[11]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[12]` |
| V303/V304 — WORK / HOME | 2 × Switch / Momentary ON | Wspólne żądanie drugiej pary przy zatrzymanej taśmie. | `GVL_HMI.vijeo.stationManual.positive[13]`<br>`GVL_HMI.vijeo.stationManual.negativeFrom2[12]`<br>`GVL_HMI.vijeo.stationManual.holdCounter[13]` |
| Wymagane wznowienie | 2 × Lamp | W kolejności V301/V302 i V303/V304 pokaż wymóg resetu i nowego naciśnięcia po usunięciu przyczyny. | `GVL_HMI.vijeo.localRestartRequired[8]`<br>`GVL_HMI.vijeo.localRestartRequired[9]` |
| Blokada i właściciel transferu | Lamp + 2 × Text Display | Pokaż zatrzymanie taśmy, właściciela i operację. Pojedyncze wydanie inicjuje przycisk fizyczny. | `GVL_HMI.vijeo.beltsStopped[2]`<br>`GVL_HMI.hmiV2.station.owner`<br>`GVL_HMI.hmiV2.station.action_` |

<a id="panel-123"></a>

### Panel 123 — ST.3 — PARAMETRY · Rozładunek

Dodaj [wspólne kontrolki parametrów i resetu](#parametry-stacji).

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Stabilizacja czujników i stoperów | Numeric Display / Input Mode + Numeric Display / odczyt | ms, także przy odbiorze. | Edycja `GVL_HMI.vijeo.stationEdit[2].sensorStableMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[2].sensorStableMs` |
| Zwłoka zatrzymania / zmiany kierunku | Numeric Display / Input Mode + Numeric Display / odczyt | ms, wspólna nastawa. | Edycja `GVL_HMI.vijeo.stationEdit[2].stopDelayMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[2].stopDelayMs` |
| Timeout kroku transportu | Numeric Display / Input Mode + Numeric Display / odczyt | ms, nadzór aktywnego kroku. | Edycja `GVL_HMI.vijeo.stationEdit[2].moveTimeoutMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[2].moveTimeoutMs` |
| Timeout stoperów | Numeric Display / Input Mode + Numeric Display / odczyt | ms, wspólny dla obu par. | Edycja `GVL_HMI.vijeo.stationEdit[2].actuatorTimeoutMs`<br>Aktywna `GVL_HMI.vijeo.stationActual[2].actuatorTimeoutMs` |

Oczekiwanie na zabranie stosu pokazuj jako komunikat procesu. Reset nie rozlicza wydania ani ładunku między czujnikami.

<a id="panel-104"></a>

### Panel 104 — ST.4 — STATUS · Magazyn przekładek

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| V401 | 2 × Lamp | Krańcówki HOME / WORK. Dla każdej lampki zastosuj jej własny bit valid. | `GVL_HMI.vijeo.value.ind_V401_HP`<br>`GVL_HMI.vijeo.value.ind_V401_WP` |
| V402 | 2 × Lamp | Krańcówki HOME / WORK. Dla każdej lampki zastosuj jej własny bit valid. | `GVL_HMI.vijeo.value.ind_V402_HP`<br>`GVL_HMI.vijeo.value.ind_V402_WP` |
| Obie osłony otwarte / zamknięte | 2 × Lamp | HOME obu oznacza otwarte, WORK obu zamknięte. Obok schematu pokaż wynik potwierdzony po stabilizacji. | `GVL_HMI.hmiStatus.xStorageRobotSideOpen`<br>`GVL_HMI.hmiStatus.xStorageRobotSideClosed` |
| Strona robota / strona operatora · pozwolenia i dostęp | 5 × Lamp | Po dwie lampki na stronę. Osobno pokaż żądanie operatora. | `GVL_HMI.hmiStatus.xStorageRobotPermission`<br>`GVL_HMI.hmiStatus.xStorageRobotAccessActive`<br>`GVL_HMI.hmiStatus.xStorageOperatorPermission`<br>`GVL_HMI.hmiStatus.xStorageOperatorAccessActive`<br>`GVL_HMI.hmiStatus.xStorageOperatorRequest` |
| B401 | Lamp | Niski poziom przekładek. | `GVL_HMI.vijeo.value.ind_B401` |
| B402 | Lamp | Magazyn pusty. | `GVL_HMI.vijeo.value.ind_B402` |
| Stan, ruch automatyczny i usterka · tekst i lampki | Text Display + 2 × Lamp + String Display | Stan magazynu według słownika, ruch, ostrzeżenie osłon i tekst diagnostyczny PLC. | `GVL_HMI.hmiStatus.uiStorageState`<br>`GVL_HMI.hmiStatus.xStorageBusy`<br>`GVL_HMI.vijeo.alarms.entries[10].active`<br>`GVL_HMI.hmiStatus.sStorageDiagText` |

<a id="panel-114"></a>

### Panel 114 — ST.4 — MANUAL · Osłony magazynu

Powtórz krańcówki V401/V402, potwierdzenie obu położeń, pozwolenia, dostęp, żądanie operatora oraz stan, ruch, usterkę i tekst z [104](#panel-104).

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Wyjścia osłon | 4 × Lamp | Końcowe komendy HOME/WORK obu osłon, wyłącznie podgląd. | `GVL_Robot.storageOut.Q_V401Home`<br>`GVL_Robot.storageOut.Q_V401Work`<br>`GVL_Robot.storageOut.Q_V402Home`<br>`GVL_Robot.storageOut.Q_V402Work` |

Panel 114 służy do podglądu. Wspólne otwieranie i zamykanie działa w automacie. Dodanie przycisku na panelu 114 wymaga wspólnej, zatwierdzonej komendy ręcznej po stronie PLC.

<a id="panel-124"></a>

### Panel 124 — ST.4 — PARAMETRY · Magazyn przekładek

Dodaj [wspólne kontrolki parametrów i resetu](#parametry-stacji).

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Stabilizacja obu osłon | Numeric Display / Input Mode + Numeric Display / odczyt | ms, czas potwierdzenia położenia. | Edycja `GVL_HMI.vijeo.storageEdit.sensorStableMs`<br>Aktywna `GVL_HMI.vijeo.storageActual.sensorStableMs` |
| Timeout ruchu obu osłon | Numeric Display / Input Mode + Numeric Display / odczyt | ms, jeden próg, osobny nadzór ruchu każdej osłony. | Edycja `GVL_HMI.vijeo.storageEdit.actuatorTimeoutMs`<br>Aktywna `GVL_HMI.vijeo.storageActual.actuatorTimeoutMs` |

Wczytaj pobiera pełny zestaw ST.4 do bufora PLC. Przy Zastosuj sterownik zachowuje wczytane `stopDelayMs` i `moveTimeoutMs`. Te dwie wartości mają mieścić się w limitach i są konfigurowane przy uruchomieniu PLC. Wykonawca magazynu używa dwóch nastaw z tabeli.

<a id="panel-105"></a>

### Panel 105 — ST.5 — STATUS · Robot i chwytak

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Robot · lampki Auto / gotowy / pracuje / błąd / HOME / komunikacja | 6 × Lamp | Gotowość wymaga potwierdzenia FANUC w aktywnej sesji procesowej. Lampka komunikacji wskazuje aktualność danych także podczas uzgodnienia. Program uruchamia operator z robota. | `GVL_HMI.hmiStatus.xRobotAutoMode`<br>`GVL_HMI.hmiStatus.xRobotReady`<br>`GVL_HMI.hmiStatus.xRobotRunning`<br>`GVL_HMI.hmiStatus.xRobotFault`<br>`GVL_HMI.hmiStatus.xRobotHome`<br>`GVL_HMI.hmiV2.state.xRobotDataValid` |
| Program rzeczywisty / zgodność · tekst i lampka | Text Display + Lamp | Odczytaj kod z FANUC i porównaj lokalnie z programem zlecenia przy ważnych danych. Użyj słownika programu. | `GVL_Robot.Rx.production_program`<br>`GVL_HMI.hmiV2.actual.uiProgram` |
| Krok / faza / oczekiwanie / kod błędu | 3 × Numeric Display + Text Display | Pokaż krok, fazę i błąd jako liczby. Kod oczekiwania przypisz do zasobu tekstowego. | Krok `GVL_HMI.hmiV2.state.uiRobotStep`<br>Faza `GVL_HMI.hmiV2.state.uiRobotPhase`<br>Oczekiwanie `GVL_HMI.hmiV2.state.uiRobotWaitCode`<br>Błąd `GVL_HMI.hmiV2.state.uiRobotFaultCode` |
| Kończenie operacji · lampki i licznik | 2 × Lamp + Numeric Display | Pokaż zatrzymywanie, liczbę nierozliczonych wtrysków i potwierdzenie rozliczenia operacji. | `GVL_Robot.Sts.order.stopping`<br>`GVL_HMI.hmiV2.state.uiUnsettled`<br>`GVL_HMI.hmiV2.state.xOpsSettled` |
| V501–V505 | 5 × Lamp + Numeric Display / wiersz | i=1 pneumatyczna oś 7 (V501), i=2…5 siłowniki V502…V505. Kolumny HOME, WORK, ruch, ważność, usterka i kod. | `GVL_HMI.vijeo.cylinders[i-1].atHome`<br>`GVL_HMI.vijeo.cylinders[i-1].atWork`<br>`GVL_HMI.vijeo.cylinders[i-1].busy`<br>`GVL_HMI.vijeo.cylinders[i-1].valid`<br>`GVL_HMI.vijeo.cylinders[i-1].fault`<br>`GVL_HMI.vijeo.cylinders[i-1].faultCode` |
| Próżnia V509–V513 | 5 × Lamp + Numeric Display / wiersz | i=1…5 w kolejności V509…V513. Kolumny komenda ssania, osiągnięta próżnia, ważność, komenda przedmuchu, alarm i kod. Przy braku zatwierdzonego sprzężenia pokaż „Brak danych”. | `GVL_HMI.vijeo.vacuum[i-1].hold`<br>`GVL_HMI.vijeo.vacuum[i-1].ok`<br>`GVL_HMI.vijeo.vacuum[i-1].valid`<br>`GVL_HMI.vijeo.vacuum[i-1].blow`<br>`GVL_HMI.vijeo.vacuum[i-1].fault`<br>`GVL_HMI.vijeo.vacuum[i-1].faultCode` |
| Dobre / próbki / odrzuty · liczniki detali | 3 × Numeric Display | Trzy odczyty UDINT w sztukach. Pokaż osobno dobre detale, próbki i odrzuty według rozliczonych zdarzeń. | `GVL_HMI.hmiV2.state.udiGood`<br>`GVL_HMI.hmiV2.state.udiSamples`<br>`GVL_HMI.hmiV2.state.udiRejects` |
| Blistry / ukończone jednostki · liczniki | 3 × Numeric Display | W Blistrach pokaż blistry bieżącego stosu i ukończone stosy, w Pojemnikach ukończone pojemniki. Widoczność zależy od potwierdzonego rodzaju produkcji. | `GVL_HMI.hmiStatus.uiTraysDone`<br>`GVL_HMI.hmiStatus.uiStacksDone`<br>`GVL_HMI.hmiStatus.uiBoxesDone`<br>`GVL_HMI.hmiV2.state.uiProduction` |
| Zażądaj próbek | Switch / transakcja | Zgłoś pobranie próbek. ACK dotyczy żądania w PLC, zakończenie rozlicza zdarzenie robota. | `GVL_HMI.hmiV2.cmd.samples.xReq` |
| Wtryskarka / EUROMAP | Switch / Change Panel | Otwórz panel 201. | Lokalnie w Vijeo |

Programy, zasoby i kody opisuje [katalog FANUC](../fanuc-robot/README.md).

Na [105](#panel-105) i [115](#panel-115) `GVL_HMI.vijeo.cylinders[0].atHome` i `atWork` pokazują krańcówki AP16. Kod przypisuje B11.0 prostej osi do HOME i B11.1 złamanej osi do WORK. Potwierdź funkcje na maszynie. Równe bity gaszą obie lampki. Ostatnia próbka może pozostać w polu, więc ważność lampki oprzyj na `GVL_HMI.vijeo.valid.ind_V501_HP` lub `ind_V501_WP`. `cylinders[0].valid` dotyczy statusu procesowego.

<a id="panel-115"></a>

### Panel 115 — ST.5 — MANUAL · Chwytak

Powtórz wszystkie lampki i odczyty siłowników V501–V505 oraz obwodów V509–V513 z [105](#panel-105). Zastosuj wskazaną tam ważność odczytu V501.

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Zezwolenie ręczne | Text Display + 3 × Lamp + akcja zapisu sesji | Pokaż Manual, wyłączoną współpracę, potwierdzone HOME i przekazanie chwytaka. Zapisz aktualne ID sesji gałęzi ręcznej przed wydaniem żądania. Pozwolenia i potwierdzenia poszczególnych obwodów są poniżej. | `GVL_HMI.hmiV2.state.uiMode`<br>`GVL_HMI.hmiV2.state.xWorkWithRobot`<br>`GVL_HMI.hmiV2.state.xRobotHomeValid`<br>`GVL_Robot.Plant.manualGripperHandover`<br>`GVL_HMI.vijeo.manual.udiSessionId` |
| V501–V505 — HOME / WORK | 2 × Switch / Momentary ON na siłownik | i=0…4 w kolejności V501–V505. Na nacisk zgłoś jeden kierunek. PLC może zachować przyjęty cel. | `GVL_HMI.vijeo.manual.cylHome[i]`, `GVL_HMI.vijeo.manual.cylWork[i]`, `GVL_HMI.vijeo.manual.holdCounter[i]` |
| V509–V513 — Załącz / Wyłącz / Przedmuch | 3 × Switch / Momentary ON ze skryptem na obwód | i=0…4 w kolejności V509–V513. Załącz: hold=1, valid=1. Wyłącz: hold=0, valid=1. Przedmuch: hold=0, valid=1, blowReq=1. | `GVL_HMI.vijeo.manual.vacHold[i]`, `GVL_HMI.vijeo.manual.vacValid[i]`, `GVL_HMI.vijeo.manual.blowReq[i]`, `GVL_HMI.vijeo.manual.holdCounter[5+i]` |
| Przyjęcie pozycji / potwierdzenia | 2 × Lamp + Numeric Display / siłownik | Dla i=1…5 pokaż przyjęcie celu obok potwierdzeń urządzenia. Kod reason opisuje odmowę. | `GVL_HMI.vijeo.cylinders[i-1].acceptedHome`<br>`GVL_HMI.vijeo.cylinders[i-1].acceptedWork`<br>`GVL_HMI.vijeo.cylinders[i-1].reason` |
| Przyjęcie próżni / wynik przedmuchu · lampki i kod | 2 × Lamp + 2 × Numeric Display / obwód | Wyświetl wynik obok potwierdzeń obwodu. Jedno żądanie przedmuchu na nacisk. PLC kończy przyjęty impuls. Po blowAck odczytaj blowResult (1 wykonano, 2 odmowa, 3 błąd) i powróć do neutralnego żądania przed następnym. | `GVL_HMI.vijeo.vacuum[i-1].accepted`<br>`GVL_HMI.vijeo.vacuum[i-1].reason`<br>`GVL_HMI.vijeo.vacuum[i-1].blowAck`<br>`GVL_HMI.vijeo.vacuum[i-1].blowResult` |
| Pozwolenia · wskaźniki dla obwodu | 4 × Lamp / obwód | Pokaż zezwolenie na ssanie, zwolnienie i przedmuch. Wstrzymaj aktywację przy braku potwierdzenia pneumatyki GAP-03/08. | `GVL_HMI.vijeo.vacuumInput[i-1].onAllowed`<br>`GVL_HMI.vijeo.vacuumInput[i-1].offAllowed`<br>`GVL_HMI.vijeo.vacuumInput[i-1].blowAllowed`<br>`GVL_HMI.vijeo.vacuumInput[i-1].blowConfigured` |

Przy Załącz i Wyłącz wymagaj `blowReq=0`. Przy zwolnieniu wycofaj bity `cylHome` lub `cylWork`, `vacValid` i `blowReq` należące do gestu. Zanik nacisku „Załącz” pozostawia cel ssania w PLC. Przedmuch wymaga zgody na zwolnienie, zgody na przedmuch i zatwierdzonego kanału. Zapisz kolejno `vacHold=0`, `vacValid=1`, `blowReq=1`. PLC pobiera cel i ważność przy przyjęciu żądania. Kolejny gest wymaga zaniku `blowAck`.

<a id="panel-125"></a>

### Panel 125 — ST.5 — PARAMETRY · Detale na wtrysk

Dodaj [wspólny Reset stanu](#parametry-stacji) dla n=5.

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Detale na wtrysk | Numeric Display / Input Mode + Numeric Display / odczyt | UINT w sztukach, wartość dodatnia. Kandydat i przyjęta wartość obok siebie. Ilość jest niezależna od liczby obwodów próżni. | Edycja `GVL_HMI.hmiV2.edit.uiBatchCount`<br>Aktywna `GVL_HMI.hmiV2.actual.uiBatchCount` |
| Zastosuj ilość | Switch / transakcja | Wymaga zamkniętego zlecenia, potwierdzonego postoju stacji i chwytaka, rozliczonych operacji oraz braku recovery. Rozpoczęte partie zachowują przypisaną ilość. | `GVL_HMI.hmiV2.cmd.station5ParamApply.xReq` |
| Wczytaj / Anuluj | Switch / transakcja | Wczytaj aktywną ilość. PLC przywraca także aktywny program w buforze wyboru na ekranie 2. | `GVL_HMI.hmiV2.cmd.station5ParamReload.xReq` |
| Czasy chwytaka | 5 × Numeric Display | Odczyty UDINT w ms kolejno stabilizacja, ruch, osiągnięcie próżni, czas przedmuchu i potwierdzenie zwolnienia. Wyłącznie odczyt. | `GVL_HMI.vijeo.gripperStableMs`<br>`GVL_HMI.vijeo.gripperMotionTimeoutMs`<br>`GVL_HMI.vijeo.gripperVacuumTimeoutMs`<br>`GVL_HMI.vijeo.gripperBlowMs`<br>`GVL_HMI.vijeo.gripperReleaseTimeoutMs` |

<a id="panel-201"></a>

### Panel 201 — WTRYSKARKA / EUROMAP

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| Podgląd / Manual | 2 × Switch / akcja lokalna | Zachowaj uiActivePanel=201. Przy przejściu z Manual na Podgląd zwolnij wszystkie żądania i zatrzymaj ich liczniki. | Lokalnie w Vijeo |
| KF101–KF111 | 11 × Lamp | Nazwy i aliasy wejść Krauss z [wykazu I/O](#io-euromap). | `GVL_HMI.vijeo.value.ind_KF{nr}` i `GVL_HMI.vijeo.valid.ind_KF{nr}`, nr 101–111 |
| KF202 · Zezwól na zamknięcie formy | Switch / Momentary ON + 2 × Lamp | Przytrzymaj, aby zgłosić zezwolenie w Manual. Dwie lampki odczytują niezależnie żądanie FANUC oraz logiczne pozwolenie PLC. | Żądanie `GVL_HMI.vijeo.immManual.positive[0]`<br>Licznik `GVL_HMI.vijeo.immManual.holdCounter[0]`<br>FANUC `GVL_Robot.Rx.imm_req_mouldClose`<br>PLC `GVL_Robot.Sts.imm.mouldClose` |
| KF203 · Zezwól na pełne otwarcie formy | Switch / Momentary ON + 2 × Lamp | Przytrzymaj, aby zgłosić zezwolenie w Manual. Dwie lampki odczytują niezależnie żądanie FANUC oraz logiczne pozwolenie PLC. | Żądanie `GVL_HMI.vijeo.immManual.positive[1]`<br>Licznik `GVL_HMI.vijeo.immManual.holdCounter[1]`<br>FANUC `GVL_Robot.Rx.imm_req_mouldFullOpen`<br>PLC `GVL_Robot.Sts.imm.mouldFullOpen` |
| KF205 · Zezwól na wyrzutnik w tył | Switch / Momentary ON + 2 × Lamp | Przytrzymaj, aby zgłosić zezwolenie w Manual. Dwie lampki odczytują niezależnie żądanie FANUC oraz logiczne pozwolenie PLC. | Żądanie `GVL_HMI.vijeo.immManual.positive[2]`<br>Licznik `GVL_HMI.vijeo.immManual.holdCounter[2]`<br>FANUC `GVL_Robot.Rx.imm_req_ejectorBack`<br>PLC `GVL_Robot.Sts.imm.ejectorBack` |
| KF206 · Zezwól na wyrzutnik w przód | Switch / Momentary ON + 2 × Lamp | Przytrzymaj, aby zgłosić zezwolenie w Manual. Dwie lampki odczytują niezależnie żądanie FANUC oraz logiczne pozwolenie PLC. | Żądanie `GVL_HMI.vijeo.immManual.positive[3]`<br>Licznik `GVL_HMI.vijeo.immManual.holdCounter[3]`<br>FANUC `GVL_Robot.Rx.imm_req_ejectorForward`<br>PLC `GVL_Robot.Sts.imm.ejectorForward` |
| Warunki trybu ręcznego | Text Display + 3 × Lamp + 2 × Numeric Display | Manual, aktualne HOME, współpraca wyłączona, postój i brak nierozliczonych wtrysków. Zezwolenia i ich blokady ocenia PLC. Pokaż ważność oraz kod przyczyny. | `GVL_HMI.hmiV2.state.uiMode`<br>`GVL_HMI.hmiV2.state.xRobotHomeValid`<br>`GVL_HMI.hmiV2.state.xWorkWithRobot`<br>`GVL_HMI.hmiV2.state.uiUnsettled`<br>`GVL_Robot.Sts.imm.valid`<br>`GVL_Robot.Sts.imm.reason` |
| Współpraca / cykl · wskaźniki | 4 × Lamp + Numeric Display | Wskaż opcję współpracy (KF204 logicznie), pozwolenie nowego cyklu, znany stan wtrysku, ostatni identyfikator i rozliczenie. Żądanie i końcowe zezwolenie są odrębne od wejść potwierdzenia Krauss. | `GVL_Robot.Sts.imm.withRobot`<br>`GVL_Robot.Sts.imm.newCyclePermit`<br>`GVL_Robot.Tx.imm_cycleKnown`<br>`GVL_Robot.Tx.imm_cycleId`<br>`GVL_Robot.Tx.imm_settled` |

Cztery przyciski Manual udostępnij po potwierdzeniu konfiguracji elektrycznej i blokad Krauss (GAP-05). PLC odrzuca przeciwstawne żądania i wymaga pełnego otwarcia formy dla zezwoleń wyrzutnika. Wskaźniki logiczne pokazują decyzję PLC, a lampki KF101–KF111 pokazują wejścia Krauss. Status urządzeń bezpieczeństwa można pokazać tylko z zatwierdzonych danych diagnostycznych.

<a id="panel-301"></a>

### Panel 301 — DIAGNOSTYKA

| Element | Typ i tryb | Działanie | Zmienna lub akcja |
|---|---|---|---|
| PLC/HMI | 6 × Numeric Display + String Display | Wersja kontraktu (4), stan sesji (0 nieuzbrojona, 20 uzbrojona), ID sesji i tekst PLC. Pokaż również oba liczniki heartbeat i aktywny panel ze wspólnego szablonu. | `GVL_HMI.hmiV2.link.uiContractVersion`<br>`GVL_HMI.hmiV2.link.uiSessionState`<br>`GVL_HMI.hmiV2.link.udiSessionId`<br>`GVL_HMI.hmiV2.link.sDiag`<br>`GVL_HMI.hmiV2.link.uiPlcHeartbeat`<br>`GVL_HMI.hmiV2.link.uiHmiHeartbeat`<br>`GVL_HMI.hmiV2.link.uiActivePanel` |
| FANUC · łącze, obraz, sesja i diagnostyka | 4 × Lamp + 2 × Numeric Display + String Display | Pokaż stan skanera, świeżość obrazu, aktywną sesję, ważność diagnostyki i tekst/kod. Wire FANUC v2 ma odrębną wersję od HMI v4. | `GVL_Robot.ScannerHealthy`<br>`GVL_Robot.ImageFresh`<br>`GVL_Robot.Sts.session`<br>`GVL_Robot.Sts.diagnosticValid`<br>`GVL_Robot.Sts.diag.code`<br>`GVL_Robot.Sts.diag.text`<br>`GVL_Robot.Rx.link_version` |
| Festo AP i ATV320 · wskaźniki | 5 × Lamp + Numeric Display | Bramka, świeżość danych, ważność całej stacji i przyczyna. Dla napędu komunikacja i ważność pomiaru Hz osobno. | `GVL_Station.Inputs.gatewayHealthy`<br>`GVL_Station.Inputs.imageFresh`<br>`GVL_HMI.hmiIo.dataValid`<br>`GVL_Station.Io.reason`<br>`GVL_HMI.hmiStatus.xVfdCommOk`<br>`GVL_Station.DriveFrequencyValid` |
| Moduły Festo | Lamp + String Display | Utwórz 11 wierszy według tabeli „Moduły Festo”. Lampka wskazuje ważność kanału, String Display odczytuje opis powiązanego rekordu. | [Indeksy modułów i rekordów](#moduly-festo) |
| I/O · przewijana tabela i lokalny wybór grupy | Tabela / Text + Lamp i Switch / akcja lokalna | Utwórz wiersze z wykazu I/O poniżej. Każdy zawiera stałą etykietę sygnału, kierunek i lampkę z ważnością. Przycisk wyboru grupy przełącza widok lokalny. | `GVL_HMI.vijeo.value.N`<br>`GVL_HMI.vijeo.valid.N`<br>[Wykaz aliasów](#wykaz-io) |
| Uzgodnienie stacji · model i pola statusu | 3 × Lamp + Numeric Display oraz po 2 × Lamp / pozycję | Pokaż wymagane recovery, nieuzgodniony materiał, potwierdzenie pustej stacji oraz nierozliczone wtryski. Rozwiń podgląd P1–P7 z modelu i pozycji czujników. | `GVL_HMI.hmiV2.state.xRecoveryRequired`<br>`GVL_HMI.hmiV2.station.materialKnown`<br>`GVL_HMI.hmiV2.station.emptyConfirmed`<br>`GVL_HMI.hmiV2.state.uiUnsettled`<br>`GVL_HMI.vijeo.stationOccupied[i-1]`<br>`GVL_HMI.vijeo.occupied[i-1]`<br>`GVL_HMI.vijeo.positionsValid[i-1]`<br>`GVL_HMI.hmiV2.station.dataValid` |
| Transport · operacja i przyczyna | 2 × Text Display + 3 × Numeric Display | Właściciel i operacja według słownika. Pokaż ID oraz kody blokad. | `GVL_HMI.hmiV2.station.owner`<br>`GVL_HMI.hmiV2.station.action_`<br>`GVL_Station.Transport.operationId`<br>`GVL_Station.Transport.reason`<br>`GVL_HMI.hmiV2.station.reason` |
| Potwierdź uzgodniony stan | Switch / transakcja | Po uzgodnieniu rzeczywistych ładunków, robota i wtrysków potwierdź proponowany kontekst. Pokaż wynik i aktualny stan recovery. | `GVL_HMI.hmiV2.cmd.recoveryConfirm.xReq` |
| Nowy pusty kontekst · serwis | Switch / transakcja | Użyj osobnego okna potwierdzenia. Transakcję inicjalizacji stosuj po potwierdzeniu pustej stacji, pustego chwytaka i rozliczenia wtrysków. | `GVL_HMI.hmiV2.cmd.newEmptyContext.xReq` |

Dla modelu wymagaj `GVL_HMI.hmiV2.station.dataValid` i `materialKnown`. Dla czujnika P1–P7 użyj `GVL_HMI.vijeo.positionsValid[i-1]`.

<a id="moduly-festo"></a>

#### Moduły Festo

| Etykieta | Lamp (ważność) | String Display (opis alarmu) |
|---|---|---|
| BAT100 — Bramka Festo AP | `GVL_HMI.vijeo.modules[0]` | `GVL_HMI.vijeo.alarms.entries[40].text` |
| BAT101 — Wejścia ST.4 | `GVL_HMI.vijeo.modules[1]` | `GVL_HMI.vijeo.alarms.entries[41].text` |
| BAT200 — Wyspa zaworowa ST.1 i ST.3 | `GVL_HMI.vijeo.modules[2]` | `GVL_HMI.vijeo.alarms.entries[42].text` |
| BAT201 — Wejścia ST.1 nr 1 | `GVL_HMI.vijeo.modules[3]` | `GVL_HMI.vijeo.alarms.entries[43].text` |
| BAT202 — Wejścia ST.1 nr 2 | `GVL_HMI.vijeo.modules[4]` | `GVL_HMI.vijeo.alarms.entries[44].text` |
| BAT203 — Wejścia ST.1 nr 3 | `GVL_HMI.vijeo.modules[5]` | `GVL_HMI.vijeo.alarms.entries[45].text` |
| BAT204 — Wejścia ST.3 nr 1 | `GVL_HMI.vijeo.modules[6]` | `GVL_HMI.vijeo.alarms.entries[46].text` |
| BAT205 — Wejścia ST.3 nr 2 | `GVL_HMI.vijeo.modules[7]` | `GVL_HMI.vijeo.alarms.entries[47].text` |
| BAT300 — Wyspa zaworowa ST.2 | `GVL_HMI.vijeo.modules[8]` | `GVL_HMI.vijeo.alarms.entries[48].text` |
| BAT301 — Wejścia ST.2 | `GVL_HMI.vijeo.modules[9]` | `GVL_HMI.vijeo.alarms.entries[49].text` |
| BAT400 — Wyspa zaworowa ST.5 i wejścia V501 | `GVL_HMI.vijeo.modules[10]` | `GVL_HMI.vijeo.alarms.entries[50].text` |

Indeks 11 jest rezerwą. V501 jest podłączony do AP16 na BAT400.

<a id="wykaz-io"></a>

#### Wykaz I/O panelu 301

Dla każdego wiersza utwórz etykietę Text oraz trójstanową Lamp. W pole wartości wstaw `GVL_HMI.vijeo.value.N`, a w pole ważności `GVL_HMI.vijeo.valid.N`. Zastąp N dokładną wartością z trzeciej kolumny. Wspólna komenda pary ma jeden wiersz. Użyj 118 wierszy z poniższych tabel. Rygiel i drzwi są podglądem diagnostycznym. Właściwe działanie funkcji bezpieczeństwa ocenia dedykowany układ.

##### ST.1 — załadunek

| Etykieta | Wskazanie | Alias N |
|---|---|---|
| V101/V102 — komenda WORK | Komenda PLC | `ctrl_V101_V102` |
| V101 — krańcówka HOME | Wejście | `ind_V101_HP` |
| V101 — krańcówka WORK | Wejście | `ind_V101_WP` |
| V102 — krańcówka HOME | Wejście | `ind_V102_HP` |
| V102 — krańcówka WORK | Wejście | `ind_V102_WP` |
| V103/V104 — komenda WORK | Komenda PLC | `ctrl_V103_V104` |
| V103 — krańcówka HOME | Wejście | `ind_V103_HP` |
| V103 — krańcówka WORK | Wejście | `ind_V103_WP` |
| V104 — krańcówka HOME | Wejście | `ind_V104_HP` |
| V104 — krańcówka WORK | Wejście | `ind_V104_WP` |
| V105/V106 — komenda WORK | Komenda PLC | `ctrl_V105_V106` |
| V105 — krańcówka HOME | Wejście | `ind_V105_HP` |
| V105 — krańcówka WORK | Wejście | `ind_V105_WP` |
| V106 — krańcówka HOME | Wejście | `ind_V106_HP` |
| V106 — krańcówka WORK | Wejście | `ind_V106_WP` |
| V107/V108 — komenda WORK | Komenda PLC | `ctrl_V107_V108` |
| V107 — krańcówka HOME | Wejście | `ind_V107_HP` |
| V107 — krańcówka WORK | Wejście | `ind_V107_WP` |
| V108 — krańcówka HOME | Wejście | `ind_V108_HP` |
| V108 — krańcówka WORK | Wejście | `ind_V108_WP` |
| V109/V110 — komenda WORK | Komenda PLC | `ctrl_V109_V110` |
| V109 — krańcówka HOME | Wejście | `ind_V109_HP` |
| V109 — krańcówka WORK | Wejście | `ind_V109_WP` |
| V110 — krańcówka HOME | Wejście | `ind_V110_HP` |
| V110 — krańcówka WORK | Wejście | `ind_V110_WP` |
| B101 — obecność P1 | Wejście | `ind_B101` |
| B102 — obecność P2 | Wejście | `ind_B102` |
| B103 — obecność P3 | Wejście | `ind_B103` |

##### ST.2 — winda

| Etykieta | Wskazanie | Alias N |
|---|---|---|
| V201 — komenda WORK | Komenda PLC | `ctrl_V201` |
| V201 — krańcówka HOME | Wejście | `ind_V201_HP` |
| V201 — krańcówka WORK | Wejście | `ind_V201_WP` |
| V202 — komenda WORK | Komenda PLC | `ctrl_V202` |
| V202 — krańcówka HOME | Wejście | `ind_V202_HP` |
| V202 — krańcówka WORK | Wejście | `ind_V202_WP` |
| V203 — komenda WORK | Komenda PLC | `ctrl_V203` |
| V203 — krańcówka HOME | Wejście | `ind_V203_HP` |
| V203 — krańcówka WORK | Wejście | `ind_V203_WP` |
| B201 — winda na poziomie górnym | Wejście | `ind_B201` |
| B202 — winda na poziomie pośrednim górnym | Wejście | `ind_B202` |
| B203 — winda na poziomie pośrednim dolnym | Wejście | `ind_B203` |
| B204 — winda na poziomie dolnym | Wejście | `ind_B204` |
| B205 — obecność na wysokości czujnika | Wejście | `ind_B205` |

##### ST.3 — rozładunek

| Etykieta | Wskazanie | Alias N |
|---|---|---|
| V301/V302 — komenda WORK | Komenda PLC | `ctrl_V301_V302` |
| V301 — krańcówka HOME | Wejście | `ind_V301_HP` |
| V301 — krańcówka WORK | Wejście | `ind_V301_WP` |
| V302 — krańcówka HOME | Wejście | `ind_V302_HP` |
| V302 — krańcówka WORK | Wejście | `ind_V302_WP` |
| V303/V304 — komenda WORK | Komenda PLC | `ctrl_V303_V304` |
| V303 — krańcówka HOME | Wejście | `ind_V303_HP` |
| V303 — krańcówka WORK | Wejście | `ind_V303_WP` |
| V304 — krańcówka HOME | Wejście | `ind_V304_HP` |
| V304 — krańcówka WORK | Wejście | `ind_V304_WP` |
| B301 — wolny wyjazd z windy | Wejście | `ind_B301` |
| B302 — obecność P5 | Wejście | `ind_B302` |
| B303 — obecność P6 | Wejście | `ind_B303` |
| B304 — obecność P7 | Wejście | `ind_B304` |

##### ST.4 — magazyn przekładek

| Etykieta | Wskazanie | Alias N |
|---|---|---|
| V401 — komenda WORK | Komenda PLC | `ctrl_V401` |
| V401 — krańcówka HOME | Wejście | `ind_V401_HP` |
| V401 — krańcówka WORK | Wejście | `ind_V401_WP` |
| V402 — komenda WORK | Komenda PLC | `ctrl_V402` |
| V402 — krańcówka HOME | Wejście | `ind_V402_HP` |
| V402 — krańcówka WORK | Wejście | `ind_V402_WP` |
| B401 — niski poziom przekładek | Wejście | `ind_B401` |
| B402 — brak przekładek | Wejście | `ind_B402` |

##### ST.5 — robot i chwytak

| Etykieta | Wskazanie | Alias N |
|---|---|---|
| V501 — komenda WORK | Komenda PLC | `ctrl_V501` |
| V501 — krańcówka HOME | Wejście | `ind_V501_HP` |
| V501 — krańcówka WORK | Wejście | `ind_V501_WP` |
| V502 — komenda WORK | Komenda PLC | `ctrl_V502` |
| V502 — krańcówka HOME | Wejście | `ind_V502_HP` |
| V502 — krańcówka WORK | Wejście | `ind_V502_WP` |
| V503 — komenda WORK | Komenda PLC | `ctrl_V503` |
| V503 — krańcówka HOME | Wejście | `ind_V503_HP` |
| V503 — krańcówka WORK | Wejście | `ind_V503_WP` |
| V504 — komenda WORK | Komenda PLC | `ctrl_V504` |
| V504 — krańcówka HOME | Wejście | `ind_V504_HP` |
| V504 — krańcówka WORK | Wejście | `ind_V504_WP` |
| V505 — komenda WORK | Komenda PLC | `ctrl_V505` |
| V505 — krańcówka HOME | Wejście | `ind_V505_HP` |
| V505 — krańcówka WORK | Wejście | `ind_V505_WP` |
| V509 — komenda ssania | Komenda PLC | `ctrl_V509` |
| V510 — komenda ssania | Komenda PLC | `ctrl_V510` |
| V511 — komenda ssania | Komenda PLC | `ctrl_V511` |
| V512 — komenda ssania | Komenda PLC | `ctrl_V512` |
| V513 — komenda ssania | Komenda PLC | `ctrl_V513` |

<a id="io-euromap"></a>

##### EUROMAP — wejścia Krauss

| Etykieta | Wskazanie | Alias N |
|---|---|---|
| KF101 — Odrzut | Wejście | `ind_KF101` |
| KF102 — Forma zamknięta | Wejście | `ind_KF102` |
| KF103 — Forma otwarta | Wejście | `ind_KF103` |
| KF104 — Forma w pozycji pośredniej | Wejście | `ind_KF104` |
| KF105 — Współpraca z robotem | Wejście | `ind_KF105` |
| KF106 — Wyrzutnik z tyłu | Wejście | `ind_KF106` |
| KF107 — Wyrzutnik z przodu | Wejście | `ind_KF107` |
| KF108 — Rdzeń 1 w pozycji 1 | Wejście | `ind_KF108` |
| KF109 — Rdzeń 1 w pozycji 2 | Wejście | `ind_KF109` |
| KF110 — Rdzeń 2 w pozycji 1 | Wejście | `ind_KF110` |
| KF111 — Rdzeń 2 w pozycji 2 | Wejście | `ind_KF111` |

##### Przyciski, transportery i andon

| Etykieta | Wskazanie | Alias N |
|---|---|---|
| S1 — przycisk osłon magazynu | Wejście | `ind_S1` |
| S5 — fizyczny Start / wznowienie po pauzie | Wejście | `ind_S5` |
| S6 — potwierdzenie załadunku | Wejście | `ind_S6` |
| S7 — żądanie pojedynczego wydania ST.3 | Wejście | `ind_S7` |
| LCK1-X2:7 — przycisk drzwi celi | Wejście | `ind_LCK1_X2_7` |
| LCK1-X5:1 — drzwi celi zamknięte | Wejście | `ind_LCK1_X5_1` |
| LCK1-X5:4 — błąd klamki Euchner (OI) | Wejście | `ind_LCK1_X5_4` |
| KF9/KF10 — pozwolenie otwarcia magazynu od strony robota | Wejście | `ind_KF9_KF10` |
| KF11/KF12 — pozwolenie otwarcia magazynu od strony operatora | Wejście | `ind_KF11_KF12` |
| H1 — podświetlenie przycisku osłon magazynu | Komenda PLC | `ctrl_H1` |
| H5 — gotowość na fizyczny Start | Komenda PLC | `ctrl_H5` |
| P7 — gotowość pojedynczego wydania ST.3 | Komenda PLC | `ctrl_P7` |
| KF30 — taśma załadunku | Komenda PLC | `ctrl_KF30` |
| KF31 — taśma rozładunku, wyjazd | Komenda PLC | `ctrl_KF31` |
| KF33 — taśma windy OUT | Komenda PLC | `ctrl_KF33` |
| KF34 — taśma windy IN | Komenda PLC | `ctrl_KF34` |
| KF35 — żądanie biegu napędu windy | Komenda PLC | `ctrl_KF35` |
| KEC12-Q0 — rygiel magazynu od strony robota | Komenda PLC | `ctrl_KEC12_Q0` |
| KEC12-Q1 — rygiel magazynu od strony operatora | Komenda PLC | `ctrl_KEC12_Q1` |
| PFA10-G — andon zielony | Komenda PLC | `ctrl_PFA10_G` |
| PFA10-O — andon pomarańczowy | Komenda PLC | `ctrl_PFA10_O` |
| PFA10-R — andon czerwony | Komenda PLC | `ctrl_PFA10_R` |
| PFA10-5 — sygnał dźwiękowy andon | Komenda PLC | `ctrl_PFA10_5` |

Przy niezatwierdzonym module, czujniku lub mapie pokaż „Brak danych”. Dotyczy to m.in. bariery ST.1, B205, polaryzacji B301 oraz połączeń IMM. S4 jest procesowym Stopem z KEB1/I3. `ind_S4` pokazuje znormalizowane naciśnięcie przy ważnym wejściu, a `ctrl_H4` stan wyjścia lampki Stop.

<a id="zasoby-tekstowe"></a>

## Zasoby tekstowe

Utwórz zasób Text Display dla każdego wiersza. Dla nieznanego kodu pokaż „Kod” i otrzymaną liczbę. Opisy i czynności alarmowe, diagnostyka i przyczyny odmowy są polami STRING z PLC.

| Zasób | Kod wejściowy | Etykiety |
|---|---|---|
| `TR_Tryb` | `GVL_HMI.hmiV2.state.uiMode` | 10 Manual, 20 Auto |
| `TR_StanZlecenia` | `GVL_HMI.hmiV2.state.uiOrderState` | 0 Zamknięte, 10 Otwarte, 20 Kończenie, 30 Opróżnianie, 90 Wymagane uzgodnienie |
| `TR_Produkcja` | `GVL_HMI.hmiV2.state.uiProduction` | 0 Brak, 10 Pojemniki, 20 Blistry |
| `TR_Program` | `GVL_HMI.hmiV2.actual.uiProgram` lub `GVL_Robot.Rx.production_program` | 0 Brak / nieznany, 1 Pojemniki, 2 Blistry |
| `TR_StanWykonania` | `GVL_HMI.hmiV2.state.uiExecutionState` | 0 Postój, 10 Gotowy, 20 Praca, 30 Zatrzymywanie, 40 Zatrzymany, 50 Opróżnianie, 90 Wymagane uzgodnienie |
| `TR_KrokOprozniania` | `GVL_HMI.hmiV2.station.drainStep` | 0 Bezczynny, 10 Wybór operacji, 20 Oczekiwanie na wykonanie, 40 Pauza, 100 Ukończone, 900 Błąd |
| `TR_WlascicielTransportu` | `GVL_HMI.hmiV2.station.owner` | 0 Brak, 10 Produkcja, 20 Opróżnianie, 30 Lokalne wydanie, 40 Manual |
| `TR_OperacjaTransportu` | `GVL_HMI.hmiV2.station.action_` | 0 Brak, 10 Winda w górę, 20 Winda w dół, 30 Podanie, 40 Rozładunek, 50 Przesunięcie, 60 Wydanie |
| `TR_KierunekTasmy` | `GVL_HMI.hmiStatus.iConvTopDirection` albo `GVL_HMI.hmiStatus.iConvBottomDirection` | -1 Wstecz, 0 Postój, 1 Naprzód, 2 Brak komendy ruchu |
| `TR_KierunekTasmyWindy` | `GVL_HMI.hmiStatus.iConvElevDirection` | -1 OUT, 0 Postój, 1 IN, 2 Brak komendy ruchu |
| `TR_BarieraZaladunku` | Lokalny kod bariery opisany poniżej | 0 Wolna, 1 Przerwana, 2 Stan nieznany |
| `TR_LadunekP4` | Lokalny kod P4 opisany poniżej | 0 Brak ładunku, 1 Ładunek obecny, 2 Stan nieznany |
| `TR_StanWindy` | `GVL_HMI.hmiStatus.uiElevState` | 0 Wyłączona, 10 Postój, 20 Ręcznie w górę, 21 Ręcznie w dół, 30 Automatycznie w górę, 31 Automatycznie w dół, 40 Zatrzymywanie, 900 Błąd |
| `TR_StanRozladunku` | `GVL_HMI.hmiStatus.uiBottomState` | 0 Inicjalizacja, 10 Postój, 20 Sprawdzanie warunków, 30 Przejazd, 40 Oczekiwanie na zatrzymanie, 50 Zakończono, 60 Pauza opróżniania, 70 Uzgadnianie rozładunku, 80 Oczekiwanie na odbiór, 90 Ustawianie stoperów, 900 Błąd |
| `TR_StanMagazynu` | `GVL_HMI.hmiStatus.uiStorageState` | 0 Wyłączony, 10 Postój, 20 Oczekiwanie na zgodę dla robota, 30 Otwieranie dla robota, 40 Otwarty dla robota, 50 Zamykanie po dostępie robota, 60 Zamykanie przed dostępem operatora, 70 Oczekiwanie na zgodę dla operatora, 80 Odryglowany dla operatora, 90 Oczekiwanie na zaryglowanie po dostępie operatora, 900 Błąd |
| `TR_OczekiwanieRobota` | `GVL_HMI.hmiV2.state.uiRobotWaitCode` | 0 Brak, 20 Oczekiwanie na partię, 30 Oczekiwanie na formę, 40 Oczekiwanie na chwytak, 50 Próżnia lub przedmuch, 60 Obszar lub nośnik, 70 Oczekiwanie na ACK, 80 Operator lub Start |

Dla kierunku podaj lokalny kod 2, gdy odpowiedni `GVL_HMI.hmiStatus.xConvTopRunning`, `xConvBottomRunning` lub `xConvElevRunning` jest FALSE. W pozostałych przypadkach podaj kierunek ze znakiem. Dla bariery podaj 2 przy nieważnym `GVL_HMI.hmiIo.barrierValid`, inaczej 0 lub 1 z `GVL_HMI.hmiIo.barrierBlocked`. Dla P4 podaj 2 przy nieważnym `GVL_HMI.hmiV2.station.dataValid` lub `materialKnown=FALSE`, inaczej 0 lub 1 z `GVL_HMI.vijeo.stationOccupied[3]`.

## Import symboli

1. Ustal pełny model bazowy, rozdzielczość, firmware i wersję Vijeo z Service Packiem. HMIDT351 oznacza wyświetlacz. Dobierz driver i adresy do projektu PLC.
2. W Machine Expert włącz Symbol Configuration. Wybierz całe GVL_HMI oraz pola GVL_Robot i GVL_Station według [wykazu](hmi-vijeo-symbols.txt). Sprawdź Members, w tym `hmiIo.barrierBlocked`, `barrierValid` i `dataValid`.
3. Uruchom Build → Generate Code. W aktualnym pliku `<projekt>.<sterownik>.<aplikacja>.xml` sprawdź obecność GVL_HMI, `ST_VijeoAlarmStatus.activeCount` i `activeRows`, a dla panelu 112 również `elevatorMaintenanceToggle`, `xElevatorServiceArmed`, `xElevatorServiceUpAllowed` i `xElevatorServiceDownAllowed`.
4. W projekcie zintegrowanym użyj Export Symbols to Vijeo-Designer i Variables → Import Variables From SoMachine. [Eksport symboli w projekcie zintegrowanym](https://product-help.schneider-electric.com/Machine%20Expert/V2.2/en/SoMProg/SoMProg/D-SE-0092535.html).
5. W Vijeo 6.3 przy importowaniu XML bezpośrednio użyj Variables → Link Variables → SoMachine Motion symbol files (*.xml). Wybierz istniejące urządzenie SOM_MyController. Dodaj `hmiIo`, `hmiStatus`, `hmiV2` i `vijeo` jako Elements in equipment folder. Korzystaj z pól w utworzonym folderze PLC_SOM_MyController. Po kolejnym eksporcie użyj Update.
6. Sprawdź typy, indeksy, dostęp R/RW, polskie znaki, zawijanie, klawiaturę oraz docelową rozdzielczość. Do próby STRING użyj `GVL_HMI.hmiStatus.sElevDiagText`. [Długość zmiennej tekstowej](https://www.se.com/ar/es/faqs/FA283025/).

<a id="proby-odbiorcze"></a>

## Próby odbiorcze HMI

Zapisz wyniki symulacji, komunikacji z PLC i prób na stanowisku. Odbiór Vijeo pozostaje otwarty.

| Test | Próba | Wynik wymagany |
|---|---|---|
| HMI-01 / AT-01 | Zablokowane żądanie Auto/produkcji/zlecenia. Następnie poprawne | Potwierdzony tryb nie zmienia się od samego kliknięcia. Widoczny powód odmowy. Start zlecenia bez ruchu |
| HMI-02 / AT-09/14 | Trzymany jog: puść, zmień stronę, wyłącz sieć, zrestartuj panel, zatrzymaj skrypt hold. Zasymuluj utratę zdarzenia zwolnienia osi windy przy odświeżaniu innego licznika | PLC unieważnia jog w zatwierdzonym czasie. Brak wznowienia ze starego TRUE. Nie następuje przypadkowe zwolnienie detalu/podciśnienia |
| Serwis 112 | Włącz KF601 na postoju. Sprawdź sesję serwisową przy ważnym driverze i nieważnym xDataValid, osobne dopuszczenie ruchu oraz opuszczenie panelu i utratę heartbeat. | Komenda KF601 i niezależne pozwolenia kierunków odpowiadają PLC. Stare żądanie po utracie sesji nie wznawia ruchu. |
| HMI-03 | Podwójny klik, opóźniony ACK, utrata połączenia w każdej fazie T, restart PLC | Jeden skutek. Odpowiedź dotyczy właściwych ID klucza/żądania/sesji. Cache starego wyniku i opóźniony telegram poprzedniej sesji nie są przyjmowane. Brak odtworzenia komendy po reconnect |
| HMI-04 | Edycja bez Apply, Apply poza zakresem, przepełnienie, wolna>szybka, czas wpisany w niewłaściwej jednostce | Brak częściowego zastosowania. Walidacja w PLC. Czytelny wynik i odczyt actual |
| HMI-05 / AT-13 | Restart panelu/PLC podczas edycji i po Apply | Brak nadpisania zerami. Retencja według ustaleń. Wymagany Reload przy nieaktualnej rewizji |
| HMI-06 / AT-11/12 | Ostrzeżenie i alarm w różnych skanach, potem dwa zgłoszenia w jednym skanie, ACK, ustąpienie przyczyny, ponowne wystąpienie, Reset oraz więcej niż 12 aktywnych przyczyn | Pasek pokazuje dane pierwszego wiersza, kolejność od najnowszego, większy kod przy remisie, zniknięcie i przesunięcie wierszy po ustąpieniu, 12 wierszy i pełny licznik przy nadmiarze. ACK w PLC zachowuje pozycję aktywnego wpisu. Andon działa według klasy alarmu, ostrzeżenie nie powoduje globalnego Stop, a Reset nie powoduje ruchu. Oczekiwanie na odbiór pozostaje statusem procesu. |
| HMI-07 / AT-09 | Utrata danych przy HOME/WORK=TRUE i przy FALSE | Wyraźny brak danych, zablokowane komendy. Brak traktowania ostatniej wartości jak aktualnej |
| HMI-08 | Uprawnienia operator/serwis, jeżeli wymagane przez uzgodniony projekt | Dostęp zgodny z zatwierdzonym katalogiem. PLC nadal egzekwuje blokady procesu niezależnie od widoczności ekranu |
| HMI-09 / AT-14 | Przeciwne jogi/cele. Zapis zakazanej komendy spoza HMI. Stoper przy aktywnej taśmie | Odrzucenie przez PLC z przyczyną, brak ukrytego kolejkowania |
| HMI-10 / AT-08/10 | Manual EUROMAP bez HOME, w ruchu, potem przy poprawnych warunkach i przejściu Auto | Zgodne pozwolenia PLC, osobne wskazania żądania, decyzji i wejścia Krauss. Wejście w Auto kasuje żądania ręczne. |
| HMI-11 / AT-01/14 | Przegląd każdego przycisku, ekranów, polskich znaków i opisu celu | Typ i tryb zgodne z tabelą panelu, odpowiednia dostępność, powód blokady, stan rzeczywisty i czytelne jednostki |
| HMI-12 | Porównanie eksportów PLC i Vijeo oraz próby typów | Każdy wymagany symbol istnieje, właściwy typ/zakres/kierunek. -1 nie staje się 65535. Częstotliwość REAL i czasy w ms poprawne, statusy mają dostęp R |
| HMI-13 / AT-02/04 | Pauza i Wznów w obu produkcjach i podczas opróżniania. Spróbuj wznowić podczas kończenia operacji, po fizycznym Stopie oraz po utracie sesji. | Rozpoczęte operacje kończą się, zlecenie i stan ładunków pozostają zachowane. Wznów wymaga rozliczonej pauzy HMI, aktualnej sesji i gotowości Startu. Odrzucone żądanie nie uruchamia ruchu po ustąpieniu blokady. |

Przejdź po wszystkich 20 panelach i sprawdź powroty, zapisy numeru ekranu oraz zerowanie żądań przy zmianie widoku. Do kompletu odbioru dołącz edytowalny projekt, wersję narzędzia i targetu, eksport symboli, kopię zapasową, raport kompilacji oraz wyniki testów.

[Integracja PLC stacji](station-integration.md).
