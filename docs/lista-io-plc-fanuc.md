# Lista I/O PLC ↔ FANUC — Krauss

Mapa dotyczy PLC Schneider M241 i robota FANUC M‑20iD/25 z R‑30iB Mate Plus. Obejmuje wszystkie sygnały aplikacyjne EtherNet/IP v2 obu kierunków, źródła statusów robota oraz kanały strefy formy. Raport VRC potwierdza mapę DI/DO/GI/GO v2. Backup fizycznego kontrolera z 20.10.2026 pokazuje starszy blok EtherNet/IP `DI[121–184]` i `DO[121–184]`. Odbiór pełnej mapy, natywnych statusów i przewodów na docelowym robocie pozostaje otwarty. [Konfiguracja FANUC–PLC](fanuc-konfiguracja-komunikacji.md) · [Raport VRC](../ROBOT/bcp/BACKUP-2026-11-30/SUMMARY.DG)

## Forma i Space Function

| Sygnał | PLC — źródło lub odbiornik | FANUC — przypisanie lub odczyt | Znaczenie stanu ON |
| --- | --- | --- | --- |
| **Forma w pełni otwarta** | Wejście Krauss `KF103`, `KEC1/I3`, `%IX4.3`, `GVL_IO_RAW.di.ind_e67_imm_mould_open`. PLC wysyła `Tx.imm_mouldOpen` przez `EipOutWords[3]` bit **9**. | **`DI[178]`** `IMMFormaOtw`, `89/1/58`, kopia w `F[558]`. | Krauss potwierdza pełne otwarcie formy. |
| **Forma zamknięta** | Wejście Krauss `KF102`, `KEC1/I2`, `%IX4.2`, `GVL_IO_RAW.di.ind_e67_imm_mould_closed`. PLC wysyła `Tx.imm_mouldClosed` przez `EipOutWords[3]` bit **7**. | **`DI[176]`** `IMMFormaZam`, `89/1/56`, kopia w `F[556]`. | Krauss potwierdza zamknięcie formy. |
| Forma w pozycji pośredniej | Wejście Krauss `KF104`, `KEC1/I4`, `%IX4.4`, `GVL_IO_RAW.di.ind_e67_imm_mould_in_intermediate_position`. PLC wysyła `Tx.imm_mouldIntermediate` przez `EipOutWords[3]` bit **8**. | `DI[177]` `IMMFormaPozSr`, `89/1/57`, kopia w `F[557]`. | Krauss potwierdza pozycję pośrednią. |
| Ważność danych formy | `Tx.imm_valid`, `EipOutWords[3]` bit **14**. | `DI[183]` `IMMWaz`, `89/1/63`, kopia w `F[563]`. | Dane procesowe interfejsu wtryskarki są ważne. |
| **`SPACE_ENTRY` — zgoda PLC na wjazd** | Dedykowane wyjście `GVL_IO_RAW.dout.ctrl_robot_mould_entry_permit`. Kandydat ze schematu to `KEC11/Q11` → `KF304`. | `Input Signal` w `SETUP → Space fnct → G1 → DETAIL` i ten sam numer w `space_entry_di`. Kandydat to **`DI[104]`**, `48/1/4`. | PLC udzieliło zgody na wejście do strefy formy. |
| **`SPACE_CLEAR` — robot poza strefą formy** | Dedykowane wejście `GVL_IO_RAW.di.ind_robot_mould_space_clear`. Kandydat ze schematu to `KF401` → `KEC2/I0`. | `Output Signal` w tej samej strefie. Kandydat to **`DO[101]`**, `48/1/1`. | TCP jest poza obszarem `IMM` przy ustawieniu `Inside`. `OFF` oznacza zajęcie obszaru podczas prawidłowej pracy funkcji. |

Strefa `IMM` w Space Function ma jedno pole `Input Signal` i jedno `Output Signal`. Przypisz do nich odpowiednio **`SPACE_ENTRY` i `SPACE_CLEAR`** po potwierdzeniu kanałów. Do odczytu stanu formy w programie robota służą `DI[178]` i `DI[176]`. Dla `IMM` projekt wskazuje `Inside/Outside = Inside` i `Priority = High`. Kanały strefy są poza ramką v2, a `space_entry_di` wymaga numeru spoza `DI[121–248]`. [Instrukcja FANUC B-83284EN/10, §3.14](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=159) · [Mapa I/O Krauss](io-mapping-krauss.csv) · [Wiązania FANUC](../ROBOT/BG/bindings.json)

PLC może wystawić `SPACE_ENTRY`, gdy strefa jest uzbrojona, została zarezerwowana, `KF202` jest zdjęte co najmniej przez poprzedni skan PLC, forma jest w pełni otwarta (`KF103 = 1`, `KF102 = 0`, `KF104 = 0`) i Krauss potwierdza blokadę zamykania na `GVL_IO_RAW.di.ind_imm_mould_closing_blocked`. Adres tego potwierdzenia pozostaje otwarty. `DI[171]` informuje o wystawieniu komendy zamykania przez PLC. `KF201` (`%QX4.0`) przekazuje do Krauss informację o wolnej strefie, a `KF202` (`%QX4.1`) zgodę na zamknięcie. Funkcje bezpieczeństwa realizują oddzielne obwody. [Logika formy](../Modules/ImmInterface/FB_ImmInterface.st) · [Wejścia PLC](../Modules/PRG_Main.st) · [Wyjścia PLC](../Modules/PRG_IO_Write.st)

## Przewodowe I/O robota według schematu

Krauss wystawia trzy sygnały równolegle do PLC i do CRMA15 robota, przez osobne przekaźniki. Wiersze ze słowem „kandydat” wskazują trasę ze schematu. Adresy PLC przy tych trasach i rezerwach wynikają z pozycji kanału w module i wymagają potwierdzenia w Device I/O Mapping. Projekt PLC pozostawia oba wiązania Space Function otwarte. [Schemat P0001, arkusze 040, 061, 151, 171 i 173](<sources/Schemat elektryczny.PDF>) · [Mapa I/O Krauss](io-mapping-krauss.csv)

| Kierunek | PLC — kanał i znaczenie | FANUC — kanał i znaczenie |
| --- | --- | --- |
| Krauss → PLC i FANUC | **`%IX4.2`**, `KEC1/I2`, `KF102` — forma zamknięta. | **`DI[101]`**, `48/1/1`, `KF301` przez `XCRMA15:9` (A5) — przewodowy stan zamknięcia. |
| Krauss → PLC i FANUC | **`%IX4.3`**, `KEC1/I3`, `KF103` — forma w pełni otwarta. | **`DI[102]`**, `48/1/2`, `KF302` przez `XCRMA15:10` (B5) — przewodowy stan otwarcia. |
| Krauss → PLC i FANUC | `%IX4.5`, `KEC1/I5`, `KF105` — wtryskarka zezwala na pracę z robotem. | `DI[103]`, `48/1/3`, `KF303` przez `XCRMA15:11` (A6) — przewodowy sygnał pracy z robotem. |
| PLC → FANUC | `KEC11/Q11`, przewidywany `%QX5.3`, `KF304` — rezerwa ze schematu, kandydat na `SPACE_ENTRY`. | `DI[104]`, `48/1/4`, `XCRMA15:12` (B6) — kandydat do `Input Signal` dla zgody PLC na wjazd. |
| PLC → FANUC | `KEC11/Q12–Q15`, przewidywane `%QX5.4–%QX5.7`, `KF305–KF308` — rezerwy. | `DI[105–108]`, `48/1/5–8`, `XCRMA15:13–16` — wejścia rezerwowe według schematu. |
| FANUC → PLC | `KEC2/I0`, przewidywany `%IX6.0`, `KF401` — „ROB Mould area free”, kandydat na `SPACE_CLEAR`. | `DO[101]`, `48/1/1`, `XCRMA15:29` (A15) — kandydat do `Output Signal` strefy `IMM`. Sprawdź, czy żaden pozostawiony program nie zapisuje DO. |
| FANUC → PLC | `KEC2/I1`, przewidywany `%IX6.1`, `KF402` — „ROB Enable mould closure” według schematu. | `DO[102]`, `48/1/2`, `XCRMA15:30` (B15) — sygnał zgody zamknięcia według schematu. W bieżącej aplikacji zgodę `KF202` wystawia PLC. |
| FANUC → PLC | `KEC2/I2`, przewidywany `%IX6.2`, `KF403` — funkcja do wyjaśnienia. HMI ma pole `ind_robot_kf403_tbd`. | `DO[103]`, `48/1/3`, `XCRMA15:31` (A16) — schemat opisuje ten punkt również jako „ROB Mould area free”. |
| FANUC → PLC | `KEC2/I3–I7`, przewidywane `%IX6.3–%IX6.7`, `KF404–KF408` — rezerwy. | `DO[104–108]`, `48/1/4–8`, `XCRMA15:32–36` — wyjścia rezerwowe według schematu. |

Arkusz 172 pokazuje `DI[109–120]` na zaciskach `XCRMA15:17–28` bez przypisanych funkcji. Arkusz 173 pokazuje przewody wyjść `DO[101–108]`. [Schemat P0001](<sources/Schemat elektryczny.PDF>)

Przed wpisaniem `104` w `Input Signal` i `101` w `Output Signal` potwierdź oba tory od przekaźnika do zmiennej PLC, polaryzację, dostępność oraz właściciela `DO[101]`. Przeprowadź próbę zajęcia i zwolnienia strefy oraz zaniku zgody `SPACE_ENTRY`, także w T1/JOG. Numery starszych programów mogą różnić się od schematu P0001 — rozstrzygaj według rzeczywistego stanu sterownika i przewodów. [Konfiguracja strefy formy](fanuc-konfiguracja-komunikacji.md#home-i-strefa-formy) · [FANUC B-83284EN/10, §3.14](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=156)

## Statusy robota do konfiguracji

Adresy wyjściowe FANUC poniżej należą do mapy v2 i są zapisywane przez aplikację. Kolumna „Źródło FANUC” wskazuje sygnał, który ma zasilać odpowiednie pole `sources` w `ROBOT/BG/bindings.json`. HOME ma wpisane źródło. Pozostałe źródła wymienione jako otwarte wymagają powiązania i sprawdzenia na V9.40. [Wiązania](../ROBOT/BG/bindings.json) · [BG_STATUS](../ROBOT/BG/BG_STATUS.LS) · [PLC_TX](../ROBOT/COMM/PLC_TX.LS)

| Status | Wejście w PLC i znaczenie | Wyjście FANUC | Źródło FANUC i konfiguracja |
| --- | --- | --- | --- |
| **HOME** | `EipInWords[2]` bit **3**, `Rx.production_home` — robot w tolerancji HOME. | **`DO[156]`**, `89/1/36` | `home` → `F[425]`. `SETUP → Ref Position → G1 → 1`: naucz pozycję zgodną z HOME obu programów, ustaw tolerancje i `ENABLE`. BG odczytuje `$REFPOS1[1].$ENABLED` oraz `$REFPOS1[1].$ATPERCH`. `UO[7] ATPERCH` można wykorzystać do porównania podczas próby. |
| **AUTO** | `EipInWords[2]` bit **0**, `Rx.production_autoMode` — selektor w AUTO. | **`DO[153]`**, `89/1/33` | `autoMode` → `F[416]`. Rzeczywisty tryb kontrolera. Powiązanie otwarte. |
| **T1** | `EipInWords[2]` bit **11**, `Rx.production_t1Mode` — selektor w T1. | **`DO[164]`**, `89/1/44` | `t1Mode` → `F[417]`. Rzeczywisty tryb kontrolera. Powiązanie otwarte. |
| **T2** | `EipInWords[2]` bit **12**, `Rx.production_t2Mode` — selektor w T2. | **`DO[165]`**, `89/1/45` | `t2Mode` → `F[418]`. Rzeczywisty tryb kontrolera. Powiązanie otwarte. |
| **Alarm** | `EipInWords[2]` bit **2**, `Rx.production_fault` — zgłoszony błąd lub wymagane uzgodnienie przez aktywny main. | **`DO[155]`**, `89/1/35` | `fault` → `F[422]`. `UO[6] FAULT` jest kandydatem do odczytu natywnego alarmu. BG może dodatkowo wystawić alarm aplikacji. Powiązanie otwarte. |
| E‑STOP diagnostyczny | `EipInWords[2]` bit **1**, `Rx.production_estopActive` — aktywny E‑STOP raportowany przez robota. | `DO[154]`, `89/1/34` | `estopActive` → `F[421]`. Zbiorczy stan E‑STOP kontrolera. Powiązanie otwarte. |
| System gotowy | `EipInWords[2]` bit **10**, `Rx.production_systemReady` — gotowość kontrolera. | `DO[163]`, `89/1/43` | `systemReady` → `F[420]`. Kandydat `UO[2] SYSRDY`. Powiązanie otwarte. |
| Pendant włączony | `EipInWords[2]` bit **13**, `Rx.production_tpEnabled` — włączony Teach Pendant. | `DO[166]`, `89/1/46` | `tpEnabled` → `F[419]`. Kandydat `UO[8] TPENBL`. Powiązanie otwarte. |
| Symulacja wejść | `EipInWords[2]` bit **4**, `Rx.production_inputSimulated` — aktywna symulacja wejść. | `DO[157]`, `89/1/37` | `inputSimulated` → `F[423]`. Powiązanie otwarte. |
| Symulacja wyjść | `EipInWords[2]` bit **7**, `Rx.production_outputSimulated` — aktywna symulacja wyjść. | `DO[160]`, `89/1/40` | `outputSimulated` → `F[424]`. Powiązanie otwarte. |
| Program pracuje | `EipInWords[2]` bit **8**, `Rx.production_running` — wybrany program produkcyjny wykonuje się. | `DO[161]`, `89/1/41` | Oddzielne `running` i `paused` dla `MAIN_TRAY` i `MAIN_BOX`. Powiązania otwarte. |
| Zatrzymywanie procesu | `EipInWords[2]` bit **9**, `Rx.production_stopping` — robot rozlicza rozpoczęte operacje. | `DO[162]`, `89/1/42` | Stan aplikacji robota. |
| Oczekiwanie na wznowienie | `EipInWords[2]` bit **14**, `Rx.production_waitingResume` — robot czeka na świadome wznowienie. | `DO[167]`, `89/1/47` | Stan aplikacji robota. |
| Kod błędu aplikacji | `EipInWords[22]` — całe słowo, `Rx.production_faultCode`. | `GO[19]`, `89/1/353` | Kod aplikacji z `R[97]`. `0` oznacza brak kodu aplikacyjnego. |

W `I/O → TYPE → SOP` porównaj `SI[8]` i `SI[9]` w każdej pozycji selektora. Dla AUTO instrukcja FANUC podaje oba sygnały w stanie ON. Na docelowym kontrolerze sprawdź kombinacje T1/T2 i wzajemną wyłączność wyprowadzonych statusów. Generator przyjmuje zweryfikowane odczyty `SI`, `SO`, `UO`, `DI`, flagi i zmienne systemowe. [Instrukcja FANUC, warunki AUTO](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=95) · [Generator powiązań](../tools/fanuc_common.py#L145)

W `SYSTEM → Config` pola `Signal to set in AUTO mode`, `Signal to set in T1 mode`, `Signal to set in T2 mode`, `Signal to set if E-STOP` oraz pola symulacji wejść i wyjść mogą wystawić natywne statusy na osobnych wolnych DO. DO z tabeli zapisuje `PLC_TX`. Powiązanie BG oparte na odczycie dodatkowego DO wymaga rozszerzenia listy operandów generatora. [Instrukcja FANUC, `SYSTEM → Config`](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=168) · [Odbiór powiązań BG](../ROBOT/BG/README.md)

Obecna wersja `BG_BIND` ustawia `F[401]` na OFF, ponieważ część powiązań jest otwarta. Publikacja m.in. HOME i trybów zależy od `F[403]`, czyli kompletności i odbioru powiązań oraz odbioru zasobów (`F[401]`, `F[402]`, `F[404]`). Podczas próby HOME sprawdź przejścia przez tolerancję, `F[425]`, `F[403]`, `DO[156]` i bit PLC. [BG_BIND](../ROBOT/BG/BG_BIND.LS) · [BG_STATUS](../ROBOT/BG/BG_STATUS.LS)

Istniejące UOP na racku 48 stanowią osobną mapę. Przykładowo backup fizyczny wskazuje `UO[6] FAULT` na `48/1/22`, a alarm aplikacji dla PLC wychodzi przez `DO[155]` na `89/1/35`. [Raport VRC z mapą UOP](../ROBOT/bcp/BACKUP-2026-11-30/SUMMARY.DG#L1381) · [Konfiguracja FANUC–PLC](fanuc-konfiguracja-komunikacji.md)

## Sterowanie procesem z PLC

| Funkcja | Wyjście w PLC i znaczenie | Wejście FANUC i działanie |
| --- | --- | --- |
| Start procesu | Przycisk `S5`, `KEB1/I4`, `%IX0.4`. Po zaakceptowaniu Startu PLC zwiększa licznik `Tx.production_startToken` i wysyła całe `EipOutWords[35]`. | `GI[28]` `ProdStart`, `89/1/561`, kopia w `R[78]`. Nowa wartość jest zdarzeniem dla aplikacji. Program `MAIN_BOX` lub `MAIN_TRAY` wybiera się i uruchamia lokalnie. |
| Stop procesu | `EipOutWords[4]` bit **9**, `Tx.production_stopRequest` — normalne żądanie zatrzymania z logiki PLC. Adres osobnego fizycznego przycisku Stop pozostaje otwarty. | `DI[194]` `ProdStop`, `89/1/74`. Aplikacja kończy rozpoczęte operacje według zezwoleń. |
| Krytyczna blokada procesu | `EipOutWords[4]` bit **3**, `Tx.production_criticalBlock` — blokada procesu. | `DI[188]` `ProdKrytBlok`, `89/1/68`. Pole wykorzystywane przez logikę procesu i BG. |

Start procesu i Stop w powyższej tabeli są częścią wymiany v2. Projekt uruchamia main lokalnie na robocie i zachowuje istniejące przypisania UOP. [Instrukcja FANUC–PLC](fanuc-konfiguracja-komunikacji.md) · [Obsługa main](../ROBOT/README.md)

## Przypisanie EtherNet/IP w Machine Expert

| Kierunek | Assembly | Symbol w mapowaniu PLC | FANUC, rack `89`, slot `1` |
| --- | --- | --- | --- |
| PLC → FANUC | `151`, `80 B` | `GVL_Robot.EipOutWords[0..39]` | `DI[121–248]` od portu 1, `GI[1–28]` od portu 129, po 16 bitów. |
| FANUC → PLC | `101`, `80 B` | `GVL_Robot.EipInWords[0..39]` | `DO[121–184]` od portu 1, `GO[1–28]` od portu 65, po 16 bitów. |

W projekcie PLC adresy obrazu są symboliczne. Słowa i bity PLC liczą się od `0`, porty FANUC od `1`. `EipOutWords[3].9` w tabeli znaczy słowo 3, bit 9 (maska `16#0200`). `Tx` i `Rx` oznaczają odpowiednio `GVL_Robot.Tx` i `GVL_Robot.Rx`. `DI[228–248]` są przypisane w bloku cyfrowym, bez sygnałów v2. Porty `577–640` w kierunku FANUC i `513–640` w kierunku PLC pozostają rezerwą. [Zmienne PLC](../GVLs/GVL_Robot.st) · [Mapa FANUC](../ROBOT/COMM/mapping.csv) · [Kodek PLC](../Modules/RobotCodec/FB_RobotCodec.st)

Po przypisaniu tablic sprawdź `GI[1]` i `GO[1]` (wersja `2`) oraz zmienny heartbeat na `GI[2]` i `GO[2]`. Przy odczycie statusów w PLC uwzględnij zdrowie skanera, świeżość obrazu i ważność sesji. [EtherNet/IP i próby odbiorcze](fanuc-konfiguracja-komunikacji.md)

## Pełna mapa sygnałów v2

Każdy wiersz wskazuje pole PLC, znaczenie sygnału oraz etykietę i port FANUC `89/1`. `F` i `R` to wewnętrzne flagi i rejestry robota używane przez wymianę. GI i GO zajmują całe słowo. [Mapa FANUC](../ROBOT/COMM/mapping.csv) · [Pola PLC](plc-robot-wire.json) · [Znaczenia sygnałów](robot-plc-signals.json)

### PLC → FANUC (DI)

| PLC, obraz | PLC, pole | Znaczenie sygnału | FANUC, sygnał i opis | Port 89/1 |
| --- | --- | --- | --- | ---: |
| `EipOutWords[0].0` | `Tx.area_elevator_granted` | 1: przyznany dostęp do tego obszaru przy utrzymanym accessReq i blokadach. | `DI[121]` `WindZez` → `F[501]` | 1 |
| `EipOutWords[0].1` | `Tx.area_elevator_ready` | 1: materiał/urządzenie gotowe. Nie jest przyznaniem dostępu. | `DI[122]` `WindGot` → `F[502]` | 2 |
| `EipOutWords[0].2` | `Tx.area_elevator_valid` | 1: aktualne dane zależnych urządzeń. | `DI[123]` `WindWaz` → `F[503]` | 3 |
| `EipOutWords[0].3` | `Tx.area_source_granted` | 1: przyznany dostęp do tego obszaru przy utrzymanym accessReq i blokadach. | `DI[124]` `ZrodZez` → `F[504]` | 4 |
| `EipOutWords[0].4` | `Tx.area_source_ready` | 1: materiał/urządzenie gotowe. Nie jest przyznaniem dostępu. | `DI[125]` `ZrodGot` → `F[505]` | 5 |
| `EipOutWords[0].5` | `Tx.area_source_valid` | 1: aktualne dane zależnych urządzeń. | `DI[126]` `ZrodWaz` → `F[506]` | 6 |
| `EipOutWords[0].6` | `Tx.area_storage_granted` | 1: przyznany dostęp do tego obszaru przy utrzymanym accessReq i blokadach. | `DI[127]` `MagZez` → `F[507]` | 7 |
| `EipOutWords[0].7` | `Tx.area_storage_ready` | 1: materiał/urządzenie gotowe. Nie jest przyznaniem dostępu. | `DI[128]` `MagGot` → `F[508]` | 8 |
| `EipOutWords[0].8` | `Tx.area_storage_valid` | 1: aktualne dane zależnych urządzeń. | `DI[129]` `MagWaz` → `F[509]` | 9 |
| `EipOutWords[0].9` | `Tx.cyl_V501_acceptedHome` | 1: bieżące żądanie HOME przyjęte przez arbitraż. | `DI[130]` `V501AkHome` → `F[510]` | 10 |
| `EipOutWords[0].10` | `Tx.cyl_V501_acceptedWork` | 1: bieżące żądanie WORK przyjęte przez arbitraż. | `DI[131]` `V501AkWork` → `F[511]` | 11 |
| `EipOutWords[0].11` | `Tx.cyl_V501_atHome` | 1: rzeczywiste HOME po filtracji. 0: brak potwierdzenia HOME. | `DI[132]` `V501WHome` → `F[512]` | 12 |
| `EipOutWords[0].12` | `Tx.cyl_V501_atWork` | 1: rzeczywiste WORK po filtracji. 0: brak potwierdzenia WORK. | `DI[133]` `V501WWork` → `F[513]` | 13 |
| `EipOutWords[0].13` | `Tx.cyl_V501_busy` | 1: trwa ruch do przyjętego celu. | `DI[134]` `V501Trwa` → `F[514]` | 14 |
| `EipOutWords[0].14` | `Tx.cyl_V501_valid` | 1: aktualne czujniki i diagnostyka. 0: nie używać potwierdzeń. | `DI[135]` `V501Waz` → `F[515]` | 15 |
| `EipOutWords[0].15` | `Tx.cyl_V502_acceptedHome` | 1: bieżące żądanie HOME przyjęte przez arbitraż. | `DI[136]` `V502AkHome` → `F[516]` | 16 |
| `EipOutWords[1].0` | `Tx.cyl_V502_acceptedWork` | 1: bieżące żądanie WORK przyjęte przez arbitraż. | `DI[137]` `V502AkWork` → `F[517]` | 17 |
| `EipOutWords[1].1` | `Tx.cyl_V502_atHome` | 1: rzeczywiste HOME po filtracji. 0: brak potwierdzenia HOME. | `DI[138]` `V502WHome` → `F[518]` | 18 |
| `EipOutWords[1].2` | `Tx.cyl_V502_atWork` | 1: rzeczywiste WORK po filtracji. 0: brak potwierdzenia WORK. | `DI[139]` `V502WWork` → `F[519]` | 19 |
| `EipOutWords[1].3` | `Tx.cyl_V502_busy` | 1: trwa ruch do przyjętego celu. | `DI[140]` `V502Trwa` → `F[520]` | 20 |
| `EipOutWords[1].4` | `Tx.cyl_V502_valid` | 1: aktualne czujniki i diagnostyka. 0: nie używać potwierdzeń. | `DI[141]` `V502Waz` → `F[521]` | 21 |
| `EipOutWords[1].5` | `Tx.cyl_V503_acceptedHome` | 1: bieżące żądanie HOME przyjęte przez arbitraż. | `DI[142]` `V503AkHome` → `F[522]` | 22 |
| `EipOutWords[1].6` | `Tx.cyl_V503_acceptedWork` | 1: bieżące żądanie WORK przyjęte przez arbitraż. | `DI[143]` `V503AkWork` → `F[523]` | 23 |
| `EipOutWords[1].7` | `Tx.cyl_V503_atHome` | 1: rzeczywiste HOME po filtracji. 0: brak potwierdzenia HOME. | `DI[144]` `V503WHome` → `F[524]` | 24 |
| `EipOutWords[1].8` | `Tx.cyl_V503_atWork` | 1: rzeczywiste WORK po filtracji. 0: brak potwierdzenia WORK. | `DI[145]` `V503WWork` → `F[525]` | 25 |
| `EipOutWords[1].9` | `Tx.cyl_V503_busy` | 1: trwa ruch do przyjętego celu. | `DI[146]` `V503Trwa` → `F[526]` | 26 |
| `EipOutWords[1].10` | `Tx.cyl_V503_valid` | 1: aktualne czujniki i diagnostyka. 0: nie używać potwierdzeń. | `DI[147]` `V503Waz` → `F[527]` | 27 |
| `EipOutWords[1].11` | `Tx.cyl_V504_acceptedHome` | 1: bieżące żądanie HOME przyjęte przez arbitraż. | `DI[148]` `V504AkHome` → `F[528]` | 28 |
| `EipOutWords[1].12` | `Tx.cyl_V504_acceptedWork` | 1: bieżące żądanie WORK przyjęte przez arbitraż. | `DI[149]` `V504AkWork` → `F[529]` | 29 |
| `EipOutWords[1].13` | `Tx.cyl_V504_atHome` | 1: rzeczywiste HOME po filtracji. 0: brak potwierdzenia HOME. | `DI[150]` `V504WHome` → `F[530]` | 30 |
| `EipOutWords[1].14` | `Tx.cyl_V504_atWork` | 1: rzeczywiste WORK po filtracji. 0: brak potwierdzenia WORK. | `DI[151]` `V504WWork` → `F[531]` | 31 |
| `EipOutWords[1].15` | `Tx.cyl_V504_busy` | 1: trwa ruch do przyjętego celu. | `DI[152]` `V504Trwa` → `F[532]` | 32 |
| `EipOutWords[2].0` | `Tx.cyl_V504_valid` | 1: aktualne czujniki i diagnostyka. 0: nie używać potwierdzeń. | `DI[153]` `V504Waz` → `F[533]` | 33 |
| `EipOutWords[2].1` | `Tx.cyl_V505_acceptedHome` | 1: bieżące żądanie HOME przyjęte przez arbitraż. | `DI[154]` `V505AkHome` → `F[534]` | 34 |
| `EipOutWords[2].2` | `Tx.cyl_V505_acceptedWork` | 1: bieżące żądanie WORK przyjęte przez arbitraż. | `DI[155]` `V505AkWork` → `F[535]` | 35 |
| `EipOutWords[2].3` | `Tx.cyl_V505_atHome` | 1: rzeczywiste HOME po filtracji. 0: brak potwierdzenia HOME. | `DI[156]` `V505WHome` → `F[536]` | 36 |
| `EipOutWords[2].4` | `Tx.cyl_V505_atWork` | 1: rzeczywiste WORK po filtracji. 0: brak potwierdzenia WORK. | `DI[157]` `V505WWork` → `F[537]` | 37 |
| `EipOutWords[2].5` | `Tx.cyl_V505_busy` | 1: trwa ruch do przyjętego celu. | `DI[158]` `V505Trwa` → `F[538]` | 38 |
| `EipOutWords[2].6` | `Tx.cyl_V505_valid` | 1: aktualne czujniki i diagnostyka. 0: nie używać potwierdzeń. | `DI[159]` `V505Waz` → `F[539]` | 39 |
| `EipOutWords[2].7` | `Tx.event_blisterFinished_ack` | 1: ukończenie pojedynczego blistra zarejestrowane raz. | `DI[160]` `PelTacACK` → `F[540]` | 40 |
| `EipOutWords[2].8` | `Tx.event_blisterPicked_ack` | 1: zdarzenie blisterPicked zarejestrowane dokładnie raz w bieżącej sesji. 0: kanał wolny po req=0. | `DI[161]` `PobrTaACK` → `F[541]` | 41 |
| `EipOutWords[2].9` | `Tx.event_blisterPlaced_ack` | 1: zdarzenie blisterPlaced zarejestrowane dokładnie raz w bieżącej sesji. 0: kanał wolny po req=0. | `DI[162]` `OdlTacACK` → `F[542]` | 42 |
| `EipOutWords[2].10` | `Tx.event_immPickupCompleted_ack` | 1: zdarzenie immPickupCompleted zarejestrowane dokładnie raz w bieżącej sesji. 0: kanał wolny po req=0. | `DI[163]` `PobrIMACK` → `F[543]` | 43 |
| `EipOutWords[2].11` | `Tx.event_layerFinished_ack` | 1: zdarzenie layerFinished zarejestrowane dokładnie raz w bieżącej sesji. 0: kanał wolny po req=0. | `DI[164]` `WarstwACK` → `F[544]` | 44 |
| `EipOutWords[2].12` | `Tx.event_productsPlaced_ack` | 1: zdarzenie productsPlaced zarejestrowane dokładnie raz w bieżącej sesji. 0: kanał wolny po req=0. | `DI[165]` `DobreACK` → `F[545]` | 45 |
| `EipOutWords[2].13` | `Tx.event_samplesPlaced_ack` | 1: zdarzenie samplesPlaced zarejestrowane dokładnie raz w bieżącej sesji. 0: kanał wolny po req=0. | `DI[166]` `ProbkiACK` → `F[546]` | 46 |
| `EipOutWords[2].14` | `Tx.event_spacerPlaced_ack` | 1: zdarzenie spacerPlaced zarejestrowane dokładnie raz w bieżącej sesji. 0: kanał wolny po req=0. | `DI[167]` `PrzeklACK` → `F[547]` | 47 |
| `EipOutWords[2].15` | `Tx.event_stackFinished_ack` | 1: zdarzenie stackFinished zarejestrowane dokładnie raz w bieżącej sesji. 0: kanał wolny po req=0. | `DI[168]` `PelLadACK` → `F[548]` | 48 |
| `EipOutWords[3].0` | `Tx.imm_applied_ejectorBack` | 1: końcowy procesowy sygnał ejectorBack wystawiony po arbitrażu. 0: niewystawiony. Nie potwierdza ruchu maszyny. | `DI[169]` `IMMPWyrzTyl` → `F[549]` | 49 |
| `EipOutWords[3].1` | `Tx.imm_applied_ejectorForward` | 1: końcowy procesowy sygnał ejectorForward wystawiony po arbitrażu. 0: niewystawiony. Nie potwierdza ruchu maszyny. | `DI[170]` `IMMPWyrzPrz` → `F[550]` | 50 |
| `EipOutWords[3].2` | `Tx.imm_applied_mouldClose` | 1: końcowy procesowy sygnał mouldClose wystawiony po arbitrażu. 0: niewystawiony. Nie potwierdza ruchu maszyny. | `DI[171]` `IMMPZamForme` → `F[551]` | 51 |
| `EipOutWords[3].3` | `Tx.imm_applied_mouldFullOpen` | 1: końcowy procesowy sygnał mouldFullOpen wystawiony po arbitrażu. 0: niewystawiony. Nie potwierdza ruchu maszyny. | `DI[172]` `IMMPOtwForme` → `F[552]` | 52 |
| `EipOutWords[3].4` | `Tx.imm_cycleKnown` | 1: model rozpoczętych wtrysków uzgodniony. 0: stan nieznany, blokada nowych cykli. | `DI[173]` `IMMCyklZnany` → `F[553]` | 53 |
| `EipOutWords[3].5` | `Tx.imm_ejectorBack` | 1: wyrzutnik w pozycji tylnej. | `DI[174]` `IMMWyrzTyl` → `F[554]` | 54 |
| `EipOutWords[3].6` | `Tx.imm_ejectorForward` | 1: wyrzutnik w pozycji przedniej. | `DI[175]` `IMMWyrzPrz` → `F[555]` | 55 |
| `EipOutWords[3].7` | `Tx.imm_mouldClosed` | 1: potwierdzona forma zamknięta. Nie dowodzi rozpoczęcia wtrysku. | `DI[176]` `IMMFormaZam` → `F[556]` | 56 |
| `EipOutWords[3].8` | `Tx.imm_mouldIntermediate` | 1: potwierdzona pozycja pośrednia. Dostępność wg GAP-05. | `DI[177]` `IMMFormaPozSr` → `F[557]` | 57 |
| `EipOutWords[3].9` | `Tx.imm_mouldOpen` | 1: potwierdzona forma otwarta. | `DI[178]` `IMMFormaOtw` → `F[558]` | 58 |
| `EipOutWords[3].10` | `Tx.imm_newCyclePermit` | 1: PLC pozwala na nowy wtrysk w bieżącej fazie. 0: blokada nowych wtrysków. | `DI[179]` `IMMNowyCykl` → `F[559]` | 59 |
| `EipOutWords[3].11` | `Tx.imm_pickupPending` | 1: cycleId przydzielono do nowego pobrania i jeszcze go nie potwierdzono przez immPickupCompleted. 0: nie rozpoczynać ponownego pobrania tego identyfikatora. | `DI[180]` `IMMDoPobr` → `F[560]` | 60 |
| `EipOutWords[3].12` | `Tx.imm_reject` | 1: odrzut detali w powiązanym cyklu. 0: brak odrzutu. | `DI[181]` `IMMOdrzut` → `F[561]` | 61 |
| `EipOutWords[3].13` | `Tx.imm_settled` | 1: rozliczone rozpoczęte wtryski i wymagane operacje maszyny. | `DI[182]` `IMMRozlicz` → `F[562]` | 62 |
| `EipOutWords[3].14` | `Tx.imm_valid` | 1: dane EUROMAP aktualne i znormalizowane. 0: nieważne. | `DI[183]` `IMMWaz` → `F[563]` | 63 |
| `EipOutWords[3].15` | `Tx.imm_withRobot` | 1: maszyna potwierdza współpracę z robotem po normalizacji. | `DI[184]` `IMMZRobot` → `F[564]` | 64 |
| `EipOutWords[4].0` | `Tx.link_ready` | 1: lokalny interfejs gotowy. 0: brak gotowości, nie jest to pozwolenie ruchu. | `DI[185]` `LaczGot` → `F[565]` | 65 |
| `EipOutWords[4].1` | `Tx.link_syncAck` | 1: potwierdzenie żądania synchronizacji partnera. 0: brak potwierdzenia. | `DI[186]` `LaczSyncACK` → `F[566]` | 66 |
| `EipOutWords[4].2` | `Tx.link_syncRequest` | 1: żądanie nowej synchronizacji. 0: brak żądania. | `DI[187]` `LaczSyncReq` → `F[567]` | 67 |
| `EipOutWords[4].3` | `Tx.production_criticalBlock` | 1: blokada krytyczna. 0: brak zgłoszonej blokady. Nie jest sygnałem safety. | `DI[188]` `ProdKrytBlok` → `F[568]` | 68 |
| `EipOutWords[4].4` | `Tx.production_endOrderRequest` | 1: zakończyć operacje. PLC następnie opróżnia stację. | `DI[189]` `ProdKoniecZlec` → `F[569]` | 69 |
| `EipOutWords[4].5` | `Tx.production_finishPermit` | 1: dozwolone dokończenie rozliczanych operacji przy spełnionych blokadach. 0: brak pozwolenia. | `DI[190]` `ProdDokonczZez` → `F[570]` | 70 |
| `EipOutWords[4].6` | `Tx.production_newOperationPermit` | 1: można rozpocząć nową operację produkcyjną. 0: nie rozpoczynać kolejnej. | `DI[191]` `ProdNoweZez` → `F[571]` | 71 |
| `EipOutWords[4].7` | `Tx.production_orderActive` | 1: zlecenie otwarte. 0: brak aktywnego zlecenia. | `DI[192]` `ProdZlecON` → `F[572]` | 72 |
| `EipOutWords[4].8` | `Tx.production_recoveryRequired` | 1: wymagane uzgodnienie stanu. 0: uzgodniony stan. | `DI[193]` `ProdRecovery` → `F[573]` | 73 |
| `EipOutWords[4].9` | `Tx.production_stopRequest` | 1: normalny Stop. Trzymać do rozliczenia i świadomego wznowienia. | `DI[194]` `ProdStop` → `F[574]` | 74 |
| `EipOutWords[4].10` | `Tx.production_withRobot` | 1: współpraca wybrana. 0: samodzielny Krauss po wymaganym Stop i HOME. | `DI[195]` `ProdZRobot` → `F[575]` | 75 |
| `EipOutWords[4].11` | `Tx.samples_req` | 1: jednorazowe żądanie odłożenia próbek. 0: zwolnienie kanału po ACK. | `DI[196]` `ProbkiReq` → `F[576]` | 76 |
| `EipOutWords[4].12` | `Tx.vac_1_accepted` | 1: bieżący cmdValid/hold został przyjęty. | `DI[197]` `Vac1Akc` → `F[577]` | 77 |
| `EipOutWords[4].13` | `Tx.vac_1_blowAck` | 1: terminalny wynik przedmuchu dostępny. Trzymany do blowReq=0. | `DI[198]` `Vac1DmACK` → `F[578]` | 78 |
| `EipOutWords[4].14` | `Tx.vac_1_busy` | 1: wykonywanie przedmuchu lub oczekiwanie na próg po przyjętym zadaniu. | `DI[199]` `Vac1Trwa` → `F[579]` | 79 |
| `EipOutWords[4].15` | `Tx.vac_1_holdApplied` | 1: końcowa komenda próżni jest załączona. Nie jest pomiarem podciśnienia. | `DI[200]` `Vac1TrzymAkt` → `F[580]` | 80 |
| `EipOutWords[5].0` | `Tx.vac_1_ok` | 1: rzeczywiste podciśnienie OK. 0: próg nieosiągnięty. Ważne z valid. | `DI[201]` `Vac1OK` → `F[581]` | 81 |
| `EipOutWords[5].1` | `Tx.vac_1_valid` | 1: aktualne wejścia i diagnostyka obwodu. | `DI[202]` `Vac1Waz` → `F[582]` | 82 |
| `EipOutWords[5].2` | `Tx.vac_2_accepted` | 1: bieżący cmdValid/hold został przyjęty. | `DI[203]` `Vac2Akc` → `F[583]` | 83 |
| `EipOutWords[5].3` | `Tx.vac_2_blowAck` | 1: terminalny wynik przedmuchu dostępny. Trzymany do blowReq=0. | `DI[204]` `Vac2DmACK` → `F[584]` | 84 |
| `EipOutWords[5].4` | `Tx.vac_2_busy` | 1: wykonywanie przedmuchu lub oczekiwanie na próg po przyjętym zadaniu. | `DI[205]` `Vac2Trwa` → `F[585]` | 85 |
| `EipOutWords[5].5` | `Tx.vac_2_holdApplied` | 1: końcowa komenda próżni jest załączona. Nie jest pomiarem podciśnienia. | `DI[206]` `Vac2TrzymAkt` → `F[586]` | 86 |
| `EipOutWords[5].6` | `Tx.vac_2_ok` | 1: rzeczywiste podciśnienie OK. 0: próg nieosiągnięty. Ważne z valid. | `DI[207]` `Vac2OK` → `F[587]` | 87 |
| `EipOutWords[5].7` | `Tx.vac_2_valid` | 1: aktualne wejścia i diagnostyka obwodu. | `DI[208]` `Vac2Waz` → `F[588]` | 88 |
| `EipOutWords[5].8` | `Tx.vac_3_accepted` | 1: bieżący cmdValid/hold został przyjęty. | `DI[209]` `Vac3Akc` → `F[589]` | 89 |
| `EipOutWords[5].9` | `Tx.vac_3_blowAck` | 1: terminalny wynik przedmuchu dostępny. Trzymany do blowReq=0. | `DI[210]` `Vac3DmACK` → `F[590]` | 90 |
| `EipOutWords[5].10` | `Tx.vac_3_busy` | 1: wykonywanie przedmuchu lub oczekiwanie na próg po przyjętym zadaniu. | `DI[211]` `Vac3Trwa` → `F[591]` | 91 |
| `EipOutWords[5].11` | `Tx.vac_3_holdApplied` | 1: końcowa komenda próżni jest załączona. Nie jest pomiarem podciśnienia. | `DI[212]` `Vac3TrzymAkt` → `F[592]` | 92 |
| `EipOutWords[5].12` | `Tx.vac_3_ok` | 1: rzeczywiste podciśnienie OK. 0: próg nieosiągnięty. Ważne z valid. | `DI[213]` `Vac3OK` → `F[593]` | 93 |
| `EipOutWords[5].13` | `Tx.vac_3_valid` | 1: aktualne wejścia i diagnostyka obwodu. | `DI[214]` `Vac3Waz` → `F[594]` | 94 |
| `EipOutWords[5].14` | `Tx.vac_4_accepted` | 1: bieżący cmdValid/hold został przyjęty. | `DI[215]` `Vac4Akc` → `F[595]` | 95 |
| `EipOutWords[5].15` | `Tx.vac_4_blowAck` | 1: terminalny wynik przedmuchu dostępny. Trzymany do blowReq=0. | `DI[216]` `Vac4DmACK` → `F[596]` | 96 |
| `EipOutWords[6].0` | `Tx.vac_4_busy` | 1: wykonywanie przedmuchu lub oczekiwanie na próg po przyjętym zadaniu. | `DI[217]` `Vac4Trwa` → `F[597]` | 97 |
| `EipOutWords[6].1` | `Tx.vac_4_holdApplied` | 1: końcowa komenda próżni jest załączona. Nie jest pomiarem podciśnienia. | `DI[218]` `Vac4TrzymAkt` → `F[598]` | 98 |
| `EipOutWords[6].2` | `Tx.vac_4_ok` | 1: rzeczywiste podciśnienie OK. 0: próg nieosiągnięty. Ważne z valid. | `DI[219]` `Vac4OK` → `F[599]` | 99 |
| `EipOutWords[6].3` | `Tx.vac_4_valid` | 1: aktualne wejścia i diagnostyka obwodu. | `DI[220]` `Vac4Waz` → `F[600]` | 100 |
| `EipOutWords[6].4` | `Tx.vac_5_accepted` | 1: bieżący cmdValid/hold został przyjęty. | `DI[221]` `Vac5Akc` → `F[601]` | 101 |
| `EipOutWords[6].5` | `Tx.vac_5_blowAck` | 1: terminalny wynik przedmuchu dostępny. Trzymany do blowReq=0. | `DI[222]` `Vac5DmACK` → `F[602]` | 102 |
| `EipOutWords[6].6` | `Tx.vac_5_busy` | 1: wykonywanie przedmuchu lub oczekiwanie na próg po przyjętym zadaniu. | `DI[223]` `Vac5Trwa` → `F[603]` | 103 |
| `EipOutWords[6].7` | `Tx.vac_5_holdApplied` | 1: końcowa komenda próżni jest załączona. Nie jest pomiarem podciśnienia. | `DI[224]` `Vac5TrzymAkt` → `F[604]` | 104 |
| `EipOutWords[6].8` | `Tx.vac_5_ok` | 1: rzeczywiste podciśnienie OK. 0: próg nieosiągnięty. Ważne z valid. | `DI[225]` `Vac5OK` → `F[605]` | 105 |
| `EipOutWords[6].9` | `Tx.vac_5_valid` | 1: aktualne wejścia i diagnostyka obwodu. | `DI[226]` `Vac5Waz` → `F[606]` | 106 |
| `EipOutWords[6].10` | `Tx.event_rejectsPlaced_ack` | Odrzut zarejestrowany raz dla bieżącego REQ. Utrzymać ACK do REQ=0. | `DI[227]` `OdrzutACK` → `F[607]` | 107 |

### PLC → FANUC (GI)

| PLC, obraz | PLC, pole | Znaczenie sygnału | FANUC, sygnał i opis | Port 89/1 |
| --- | --- | --- | --- | ---: |
| `EipOutWords[8]` | `Tx.link_version` | Wersja kontraktu: 2. Inna wartość blokuje uzbrojenie. | `GI[1]` `LaczWers` → `R[51]` | 129 |
| `EipOutWords[9]` | `Tx.link_heartbeat` | Licznik 0..65535 modulo 65536. Cykliczny niezależnie od WAIT programu. | `GI[2]` `LaczHB` → `R[52]` | 145 |
| `EipOutWords[10]` | `Tx.area_elevator_reason` | Kod blokady/oczekiwania. Jak dla urządzeń. | `GI[3]` `WindPrzyczyna` → `R[53]` | 161 |
| `EipOutWords[11]` | `Tx.area_source_reason` | Kod blokady/oczekiwania. Jak dla urządzeń. | `GI[4]` `ZrodPrzyczyna` → `R[54]` | 177 |
| `EipOutWords[12]` | `Tx.area_storage_reason` | Kod blokady/oczekiwania. Jak dla urządzeń. | `GI[5]` `MagPrzyczyna` → `R[55]` | 193 |
| `EipOutWords[13]` | `Tx.cyl_V501_reason` | 0 brak. 10 brak sesji. 20 tryb. 30 blokada. 40 konflikt. 50 nieaktualne wejścia. 60 timeout. 70 sprzeczne czujniki. 80 odzyskiwanie. | `GI[6]` `V501Przyczyna` → `R[56]` | 209 |
| `EipOutWords[14]` | `Tx.cyl_V502_reason` | 0 brak. 10 brak sesji. 20 tryb. 30 blokada. 40 konflikt. 50 nieaktualne wejścia. 60 timeout. 70 sprzeczne czujniki. 80 odzyskiwanie. | `GI[7]` `V502Przyczyna` → `R[57]` | 225 |
| `EipOutWords[15]` | `Tx.cyl_V503_reason` | 0 brak. 10 brak sesji. 20 tryb. 30 blokada. 40 konflikt. 50 nieaktualne wejścia. 60 timeout. 70 sprzeczne czujniki. 80 odzyskiwanie. | `GI[8]` `V503Przyczyna` → `R[58]` | 241 |
| `EipOutWords[16]` | `Tx.cyl_V504_reason` | 0 brak. 10 brak sesji. 20 tryb. 30 blokada. 40 konflikt. 50 nieaktualne wejścia. 60 timeout. 70 sprzeczne czujniki. 80 odzyskiwanie. | `GI[9]` `V504Przyczyna` → `R[59]` | 257 |
| `EipOutWords[17]` | `Tx.cyl_V505_reason` | 0 brak. 10 brak sesji. 20 tryb. 30 blokada. 40 konflikt. 50 nieaktualne wejścia. 60 timeout. 70 sprzeczne czujniki. 80 odzyskiwanie. | `GI[10]` `V505Przyczyna` → `R[60]` | 273 |
| `EipOutWords[18]` | `Tx.imm_cycleId` | Identyfikator rzeczywiście rozpoczętego cyklu przydzielonego do pobrania. Utrzymać do końca handshake immPickupCompleted. Następne starty PLC zapisuje osobno. Modulo 65536. | `GI[11]` `IMMCykl` → `R[61]` | 289 |
| `EipOutWords[19]` | `Tx.imm_reason` | Kod blokady w ImmInterface. Jak dla urządzeń. | `GI[12]` `IMMPrzyczyna` → `R[62]` | 305 |
| `EipOutWords[20]` | `Tx.imm_unsettledCount` | Liczba rozpoczętych wtrysków, których robot jeszcze nie rozliczył. Prowadzi PLC. | `GI[13]` `IMMNieRozlicz` → `R[63]` | 321 |
| `EipOutWords[21]` | `Tx.production_blockCode` | 0: brak. Kody diagnostyczne według kontraktu. | `GI[14]` `ProdKodBlok` → `R[64]` | 337 |
| `EipOutWords[22]` | `Tx.production_expectedProgram` | 0: brak wyboru. 1: Pojemniki. 2: Blistry. Nie wybiera programu na FANUC. | `GI[15]` `ProdProgram` → `R[65]` | 353 |
| `EipOutWords[23]` | `Tx.production_stackId` | Identyfikator aktualnego stosu/pojemnika nadany przez PLC. Nie zmieniać przed zakończeniem wymian tego stosu. | `GI[16]` `ProdLad` → `R[66]` | 369 |
| `EipOutWords[24]` | `Tx.vac_1_blowResult` | 0 brak. 1 impuls zakończony i potwierdzenie zwolnienia aktualne. 2 odrzucono. 3 usterka/timeout. Stabilne przy blowAck=1. | `GI[17]` `Vac1DmWyn` → `R[67]` | 385 |
| `EipOutWords[25]` | `Tx.vac_1_reason` | Kody przyczyn jak dla siłowników. 90 utrata próżni. 100 brak potwierdzonej konfiguracji przedmuchu. | `GI[18]` `Vac1Przyczyna` → `R[68]` | 401 |
| `EipOutWords[26]` | `Tx.vac_2_blowResult` | 0 brak. 1 impuls zakończony i potwierdzenie zwolnienia aktualne. 2 odrzucono. 3 usterka/timeout. Stabilne przy blowAck=1. | `GI[19]` `Vac2DmWyn` → `R[69]` | 417 |
| `EipOutWords[27]` | `Tx.vac_2_reason` | Kody przyczyn jak dla siłowników. 90 utrata próżni. 100 brak potwierdzonej konfiguracji przedmuchu. | `GI[20]` `Vac2Przyczyna` → `R[70]` | 433 |
| `EipOutWords[28]` | `Tx.vac_3_blowResult` | 0 brak. 1 impuls zakończony i potwierdzenie zwolnienia aktualne. 2 odrzucono. 3 usterka/timeout. Stabilne przy blowAck=1. | `GI[21]` `Vac3DmWyn` → `R[71]` | 449 |
| `EipOutWords[29]` | `Tx.vac_3_reason` | Kody przyczyn jak dla siłowników. 90 utrata próżni. 100 brak potwierdzonej konfiguracji przedmuchu. | `GI[22]` `Vac3Przyczyna` → `R[72]` | 465 |
| `EipOutWords[30]` | `Tx.vac_4_blowResult` | 0 brak. 1 impuls zakończony i potwierdzenie zwolnienia aktualne. 2 odrzucono. 3 usterka/timeout. Stabilne przy blowAck=1. | `GI[23]` `Vac4DmWyn` → `R[73]` | 481 |
| `EipOutWords[31]` | `Tx.vac_4_reason` | Kody przyczyn jak dla siłowników. 90 utrata próżni. 100 brak potwierdzonej konfiguracji przedmuchu. | `GI[24]` `Vac4Przyczyna` → `R[74]` | 497 |
| `EipOutWords[32]` | `Tx.vac_5_blowResult` | 0 brak. 1 impuls zakończony i potwierdzenie zwolnienia aktualne. 2 odrzucono. 3 usterka/timeout. Stabilne przy blowAck=1. | `GI[25]` `Vac5DmWyn` → `R[75]` | 513 |
| `EipOutWords[33]` | `Tx.vac_5_reason` | Kody przyczyn jak dla siłowników. 90 utrata próżni. 100 brak potwierdzonej konfiguracji przedmuchu. | `GI[26]` `Vac5Przyczyna` → `R[76]` | 529 |
| `EipOutWords[34]` | `Tx.imm_batchCount` | Ilość sztuk przypisana do przydzielonego cycleId (1..65535). Stabilna wraz z cycleId i reject do końca handshake immPickupCompleted. Nie bieżący parametr HMI. | `GI[27]` `IMMSztPart` → `R[77]` | 545 |
| `EipOutWords[35]` | `Tx.production_startToken` | Licznik modulo 65536 zwiększany wyłącznie po przyjętym fizycznym Start. Zastana wartość po inicjalizacji/recovery nie uruchamia pracy. Potrzebna kolejna zmiana. Nie jest zdalnym START UOP. | `GI[28]` `ProdStart` → `R[78]` | 561 |

### FANUC → PLC (DO)

| PLC, obraz | PLC, pole | Znaczenie sygnału | FANUC, sygnał i opis | Port 89/1 |
| --- | --- | --- | --- | ---: |
| `EipInWords[0].0` | `Rx.area_elevator_accessReq` | 1: robot żąda dostępu. 0: zwalnia żądanie po opuszczeniu obszaru. | `DO[121]` `WindWejReq` z `F[672]` | 1 |
| `EipInWords[0].1` | `Rx.area_elevator_clear` | 1: robot faktycznie poza obszarem i nie planuje wejścia bez nowego przyznania. 0: brak zwolnienia. Nie jest safety. | `DO[122]` `WindPoza` z `F[673]` | 2 |
| `EipInWords[0].2` | `Rx.area_source_accessReq` | 1: robot żąda dostępu. 0: zwalnia żądanie po opuszczeniu obszaru. | `DO[123]` `ZrodWejReq` z `F[674]` | 3 |
| `EipInWords[0].3` | `Rx.area_source_clear` | 1: robot faktycznie poza obszarem i nie planuje wejścia bez nowego przyznania. 0: brak zwolnienia. Nie jest safety. | `DO[124]` `ZrodPoza` z `F[675]` | 4 |
| `EipInWords[0].4` | `Rx.area_storage_accessReq` | 1: robot żąda dostępu. 0: zwalnia żądanie po opuszczeniu obszaru. | `DO[125]` `MagWejReq` z `F[676]` | 5 |
| `EipInWords[0].5` | `Rx.area_storage_clear` | 1: robot faktycznie poza obszarem i nie planuje wejścia bez nowego przyznania. 0: brak zwolnienia. Nie jest safety. | `DO[126]` `MagPoza` z `F[677]` | 6 |
| `EipInWords[0].6` | `Rx.cyl_V501_home` | 1: żądanie pozycji HOME. 0: brak tego żądania. Para 00=brak nowego ruchu, 11=odrzuć. | `DO[127]` `V501Home` z `F[678]` | 7 |
| `EipInWords[0].7` | `Rx.cyl_V501_work` | 1: żądanie pozycji WORK. 0: brak tego żądania. Para 00=brak nowego ruchu, 11=odrzuć. | `DO[128]` `V501Work` z `F[679]` | 8 |
| `EipInWords[0].8` | `Rx.cyl_V502_home` | 1: żądanie pozycji HOME. 0: brak tego żądania. Para 00=brak nowego ruchu, 11=odrzuć. | `DO[129]` `V502Home` z `F[680]` | 9 |
| `EipInWords[0].9` | `Rx.cyl_V502_work` | 1: żądanie pozycji WORK. 0: brak tego żądania. Para 00=brak nowego ruchu, 11=odrzuć. | `DO[130]` `V502Work` z `F[681]` | 10 |
| `EipInWords[0].10` | `Rx.cyl_V503_home` | 1: żądanie pozycji HOME. 0: brak tego żądania. Para 00=brak nowego ruchu, 11=odrzuć. | `DO[131]` `V503Home` z `F[682]` | 11 |
| `EipInWords[0].11` | `Rx.cyl_V503_work` | 1: żądanie pozycji WORK. 0: brak tego żądania. Para 00=brak nowego ruchu, 11=odrzuć. | `DO[132]` `V503Work` z `F[683]` | 12 |
| `EipInWords[0].12` | `Rx.cyl_V504_home` | 1: żądanie pozycji HOME. 0: brak tego żądania. Para 00=brak nowego ruchu, 11=odrzuć. | `DO[133]` `V504Home` z `F[684]` | 13 |
| `EipInWords[0].13` | `Rx.cyl_V504_work` | 1: żądanie pozycji WORK. 0: brak tego żądania. Para 00=brak nowego ruchu, 11=odrzuć. | `DO[134]` `V504Work` z `F[685]` | 14 |
| `EipInWords[0].14` | `Rx.cyl_V505_home` | 1: żądanie pozycji HOME. 0: brak tego żądania. Para 00=brak nowego ruchu, 11=odrzuć. | `DO[135]` `V505Home` z `F[686]` | 15 |
| `EipInWords[0].15` | `Rx.cyl_V505_work` | 1: żądanie pozycji WORK. 0: brak tego żądania. Para 00=brak nowego ruchu, 11=odrzuć. | `DO[136]` `V505Work` z `F[687]` | 16 |
| `EipInWords[1].0` | `Rx.event_blisterFinished_req` | 1: pojedynczy blister napełniony. Nie oznacza ukończenia stosu. | `DO[137]` `PelTacReq` z `F[688]` | 17 |
| `EipInWords[1].1` | `Rx.event_blisterPicked_req` | 1: nowe zdarzenie blisterPicked. Utrzymać do ACK. Następne po pełnym wyzerowaniu kanału. | `DO[138]` `PobrTaReq` z `F[689]` | 18 |
| `EipInWords[1].2` | `Rx.event_blisterPlaced_req` | 1: nowe zdarzenie blisterPlaced. Utrzymać do ACK. Następne po pełnym wyzerowaniu kanału. | `DO[139]` `OdlTacReq` z `F[690]` | 19 |
| `EipInWords[1].3` | `Rx.event_immPickupCompleted_req` | 1: nowe zdarzenie immPickupCompleted. Utrzymać do ACK. Następne po pełnym wyzerowaniu kanału. | `DO[140]` `PobrIMReq` z `F[691]` | 20 |
| `EipInWords[1].4` | `Rx.event_layerFinished_req` | 1: nowe zdarzenie layerFinished. Utrzymać do ACK. Następne po pełnym wyzerowaniu kanału. | `DO[141]` `WarstwReq` z `F[692]` | 21 |
| `EipInWords[1].5` | `Rx.event_productsPlaced_req` | 1: nowe zdarzenie productsPlaced. Utrzymać do ACK. Następne po pełnym wyzerowaniu kanału. | `DO[142]` `DobreReq` z `F[693]` | 22 |
| `EipInWords[1].6` | `Rx.event_samplesPlaced_req` | 1: nowe zdarzenie samplesPlaced. Utrzymać do ACK. Następne po pełnym wyzerowaniu kanału. | `DO[143]` `ProbkiReq` z `F[694]` | 23 |
| `EipInWords[1].7` | `Rx.event_spacerPlaced_req` | 1: nowe zdarzenie spacerPlaced. Utrzymać do ACK. Następne po pełnym wyzerowaniu kanału. | `DO[144]` `PrzeklReq` z `F[695]` | 24 |
| `EipInWords[1].8` | `Rx.event_stackFinished_req` | 1: nowe zdarzenie stackFinished. Utrzymać do ACK. Następne po pełnym wyzerowaniu kanału. | `DO[145]` `PelLadReq` z `F[696]` | 25 |
| `EipInWords[1].9` | `Rx.imm_req_ejectorBack` | 1: robot żąda procesowego pozwolenia ejectorBack. 0: nie żąda. PLC kontroluje końcowe wyjście. | `DO[146]` `IMMZWyrzTyl` z `F[697]` | 26 |
| `EipInWords[1].10` | `Rx.imm_req_ejectorForward` | 1: robot żąda procesowego pozwolenia ejectorForward. 0: nie żąda. PLC kontroluje końcowe wyjście. | `DO[147]` `IMMZWyrzPrz` z `F[698]` | 27 |
| `EipInWords[1].11` | `Rx.imm_req_mouldClose` | 1: robot żąda procesowego pozwolenia mouldClose. 0: nie żąda. PLC kontroluje końcowe wyjście. | `DO[148]` `IMMZZamForme` z `F[699]` | 28 |
| `EipInWords[1].12` | `Rx.imm_req_mouldFullOpen` | 1: robot żąda procesowego pozwolenia mouldFullOpen. 0: nie żąda. PLC kontroluje końcowe wyjście. | `DO[149]` `IMMZOtwForme` z `F[700]` | 29 |
| `EipInWords[1].13` | `Rx.link_ready` | 1: lokalny interfejs gotowy. 0: brak gotowości, nie jest to pozwolenie ruchu. | `DO[150]` `LaczGot` z `F[701]` | 30 |
| `EipInWords[1].14` | `Rx.link_syncAck` | 1: potwierdzenie żądania synchronizacji partnera. 0: brak potwierdzenia. | `DO[151]` `LaczSyncACK` z `F[702]` | 31 |
| `EipInWords[1].15` | `Rx.link_syncRequest` | 1: żądanie nowej synchronizacji. 0: brak żądania. | `DO[152]` `LaczSyncReq` z `F[703]` | 32 |
| `EipInWords[2].0` | `Rx.production_autoMode` | 1: AUTO. 0: poza AUTO. | `DO[153]` `ProdTrybAUTO` z `F[704]` | 33 |
| `EipInWords[2].1` | `Rx.production_estopActive` | 1: diagnostyczny E-STOP. Nie zastępuje toru bezpieczeństwa. | `DO[154]` `ProdEStopAkt` z `F[705]` | 34 |
| `EipInWords[2].2` | `Rx.production_fault` | ON oznacza zgłoszony błąd FANUC lub wymagane uzgodnienie aktywnego programu. | `DO[155]` `ProdAlar_obota` z `F[706]` | 35 |
| `EipInWords[2].3` | `Rx.production_home` | 1: potwierdzone HOME z monitorowania pozycji. Nie ustawiać stale w programie. | `DO[156]` `ProdHome` z `F[707]` | 36 |
| `EipInWords[2].4` | `Rx.production_inputSimulated` | 1: symulowane wejścia. Blokada odbioru produkcyjnego. | `DO[157]` `ProdSymWejsc` z `F[708]` | 37 |
| `EipInWords[2].5` | `Rx.production_loadKnown` | 1: maska ładunku uzgodniona z czujnikami. 0: stan nieznany, nie traktować jako pusty. | `DO[158]` `ProdLadZnany` z `F[709]` | 38 |
| `EipInWords[2].6` | `Rx.production_operationsSettled` | 1: robot rozliczył pobranie/odłożenie wszystkich przypisanych rozpoczętych wtrysków. Nie potwierdza transferów PLC. | `DO[159]` `ProdOperRozl` z `F[710]` | 39 |
| `EipInWords[2].7` | `Rx.production_outputSimulated` | 1: symulowane wyjścia. Blokada odbioru produkcyjnego. | `DO[160]` `ProdSymWyjsc` z `F[711]` | 40 |
| `EipInWords[2].8` | `Rx.production_running` | 1: program produkcyjny wykonuje się. 0: nie wykonuje się. | `DO[161]` `ProdPraca` z `F[712]` | 41 |
| `EipInWords[2].9` | `Rx.production_stopping` | 1: kończenie rozpoczętych operacji. | `DO[162]` `ProdZatrzym` z `F[713]` | 42 |
| `EipInWords[2].10` | `Rx.production_systemReady` | 1: gotowość systemu. 0: brak. | `DO[163]` `ProdSyst_Gotow` z `F[714]` | 43 |
| `EipInWords[2].11` | `Rx.production_t1Mode` | 1: T1. 0: nie T1. | `DO[164]` `ProdTrybT1` z `F[715]` | 44 |
| `EipInWords[2].12` | `Rx.production_t2Mode` | 1: T2. 0: nie T2. | `DO[165]` `ProdTrybT2` z `F[716]` | 45 |
| `EipInWords[2].13` | `Rx.production_tpEnabled` | 1: pendant aktywny. 0: nieaktywny. | `DO[166]` `ProdPendantON` z `F[717]` | 46 |
| `EipInWords[2].14` | `Rx.production_waitingResume` | 1: oczekiwanie na świadome wznowienie. | `DO[167]` `ProdCzekaStart` z `F[718]` | 47 |
| `EipInWords[2].15` | `Rx.samples_ack` | 1: żądanie próbek przyjęte. Nie oznacza odłożenia. Ukończenie przez event.samplesPlaced. | `DO[168]` `ProbkiACK` z `F[719]` | 48 |
| `EipInWords[3].0` | `Rx.vac_1_blowReq` | 1: jednorazowy przedmuch. Utrzymać do blowAck. 0: brak/zwolnienie żądania. | `DO[169]` `Vac1DmReq` z `F[720]` | 49 |
| `EipInWords[3].1` | `Rx.vac_1_cmdValid` | 1: jawnie zadany stan próżni. 0: brak nowego zadania, nie wyłącza samoczynnie podciśnienia. | `DO[170]` `Vac1WazCmd` z `F[721]` | 50 |
| `EipInWords[3].2` | `Rx.vac_1_hold` | 1: utrzymuj próżnię. 0: żądaj wyłączenia, tylko gdy cmdValid=1. | `DO[171]` `Vac1Trzymaj` z `F[722]` | 51 |
| `EipInWords[3].3` | `Rx.vac_2_blowReq` | 1: jednorazowy przedmuch. Utrzymać do blowAck. 0: brak/zwolnienie żądania. | `DO[172]` `Vac2DmReq` z `F[723]` | 52 |
| `EipInWords[3].4` | `Rx.vac_2_cmdValid` | 1: jawnie zadany stan próżni. 0: brak nowego zadania, nie wyłącza samoczynnie podciśnienia. | `DO[173]` `Vac2WazCmd` z `F[724]` | 53 |
| `EipInWords[3].5` | `Rx.vac_2_hold` | 1: utrzymuj próżnię. 0: żądaj wyłączenia, tylko gdy cmdValid=1. | `DO[174]` `Vac2Trzymaj` z `F[725]` | 54 |
| `EipInWords[3].6` | `Rx.vac_3_blowReq` | 1: jednorazowy przedmuch. Utrzymać do blowAck. 0: brak/zwolnienie żądania. | `DO[175]` `Vac3DmReq` z `F[726]` | 55 |
| `EipInWords[3].7` | `Rx.vac_3_cmdValid` | 1: jawnie zadany stan próżni. 0: brak nowego zadania, nie wyłącza samoczynnie podciśnienia. | `DO[176]` `Vac3WazCmd` z `F[727]` | 56 |
| `EipInWords[3].8` | `Rx.vac_3_hold` | 1: utrzymuj próżnię. 0: żądaj wyłączenia, tylko gdy cmdValid=1. | `DO[177]` `Vac3Trzymaj` z `F[728]` | 57 |
| `EipInWords[3].9` | `Rx.vac_4_blowReq` | 1: jednorazowy przedmuch. Utrzymać do blowAck. 0: brak/zwolnienie żądania. | `DO[178]` `Vac4DmReq` z `F[729]` | 58 |
| `EipInWords[3].10` | `Rx.vac_4_cmdValid` | 1: jawnie zadany stan próżni. 0: brak nowego zadania, nie wyłącza samoczynnie podciśnienia. | `DO[179]` `Vac4WazCmd` z `F[730]` | 59 |
| `EipInWords[3].11` | `Rx.vac_4_hold` | 1: utrzymuj próżnię. 0: żądaj wyłączenia, tylko gdy cmdValid=1. | `DO[180]` `Vac4Trzymaj` z `F[731]` | 60 |
| `EipInWords[3].12` | `Rx.vac_5_blowReq` | 1: jednorazowy przedmuch. Utrzymać do blowAck. 0: brak/zwolnienie żądania. | `DO[181]` `Vac5DmReq` z `F[732]` | 61 |
| `EipInWords[3].13` | `Rx.vac_5_cmdValid` | 1: jawnie zadany stan próżni. 0: brak nowego zadania, nie wyłącza samoczynnie podciśnienia. | `DO[182]` `Vac5WazCmd` z `F[733]` | 62 |
| `EipInWords[3].14` | `Rx.vac_5_hold` | 1: utrzymuj próżnię. 0: żądaj wyłączenia, tylko gdy cmdValid=1. | `DO[183]` `Vac5Trzymaj` z `F[734]` | 63 |
| `EipInWords[3].15` | `Rx.event_rejectsPlaced_req` | Potwierdzone odłożenie odrzutu do miejsca próbek. Osobny kanał i rozliczenie. Nie zwiększa dobrych sztuk ani próbek. Pełny REQ/ACK. | `DO[184]` `OdrzutReq` z `F[735]` | 64 |

### FANUC → PLC (GO)

| PLC, obraz | PLC, pole | Znaczenie sygnału | FANUC, sygnał i opis | Port 89/1 |
| --- | --- | --- | --- | ---: |
| `EipInWords[4]` | `Rx.link_version` | Wersja kontraktu: 2. Inna wartość blokuje uzbrojenie. | `GO[1]` `LaczWers` z `PLC_TX` (wartość `2`) | 65 |
| `EipInWords[5]` | `Rx.link_heartbeat` | Licznik 0..65535 modulo 65536. Cykliczny niezależnie od WAIT programu. | `GO[2]` `LaczHB` z `R[135]` | 81 |
| `EipInWords[6]` | `Rx.event_blisterFinished_index` | Indeks ukończonego blistra od 0, stabilny w całej wymianie. | `GO[3]` `PelTacIdx` z `R[107]` | 97 |
| `EipInWords[7]` | `Rx.event_blisterFinished_stackId` | Identyfikator stosu blistrów, stabilny w całej wymianie. | `GO[4]` `PelTacLad` z `R[108]` | 113 |
| `EipInWords[8]` | `Rx.event_blisterPicked_stackId` | Identyfikator stosu/pojemnika nadany przez PLC. Echo production.stackId. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[5]` `PobrTaLad` z `R[109]` | 129 |
| `EipInWords[9]` | `Rx.event_blisterPlaced_stackId` | Identyfikator stosu/pojemnika nadany przez PLC. Echo production.stackId. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[6]` `OdlTacLad` z `R[110]` | 145 |
| `EipInWords[10]` | `Rx.event_immPickupCompleted_cycleId` | Identyfikator rzeczywiście rozpoczętego wtrysku. Wiąże zdarzenie z rozliczeniem detali. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[7]` `PobrIMCykl` z `R[111]` | 161 |
| `EipInWords[11]` | `Rx.event_immPickupCompleted_stackId` | Identyfikator stosu/pojemnika nadany przez PLC. Echo production.stackId. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[8]` `PobrIMLad` z `R[112]` | 177 |
| `EipInWords[12]` | `Rx.event_layerFinished_index` | Indeks ukończonej warstwy od 0. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[9]` `WarstwIdx` z `R[113]` | 193 |
| `EipInWords[13]` | `Rx.event_layerFinished_stackId` | Identyfikator stosu/pojemnika nadany przez PLC. Echo production.stackId. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[10]` `WarstwLad` z `R[114]` | 209 |
| `EipInWords[14]` | `Rx.event_productsPlaced_count` | Potwierdzona liczba odłożonych detali: UINT 1..65535, nie więcej niż nierozliczona ilość przypisanej partii. Niezależna od obwodów próżni. Nastawę stosować tylko przy wyłączonym zleceniu i niepracującej stacji (DEC-18). Payload stabilny przed REQ=1 aż do ACK=0. | `GO[11]` `DobreSzt` z `R[115]` | 225 |
| `EipInWords[15]` | `Rx.event_productsPlaced_cycleId` | Identyfikator rzeczywiście rozpoczętego wtrysku. Wiąże zdarzenie z rozliczeniem detali. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[12]` `DobreCykl` z `R[116]` | 241 |
| `EipInWords[16]` | `Rx.event_productsPlaced_stackId` | Identyfikator stosu/pojemnika nadany przez PLC. Echo production.stackId. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[13]` `DobreLad` z `R[117]` | 257 |
| `EipInWords[17]` | `Rx.event_samplesPlaced_count` | Potwierdzona liczba odłożonych detali: UINT 1..65535, nie więcej niż nierozliczona ilość przypisanej partii. Niezależna od obwodów próżni. Nastawę stosować tylko przy wyłączonym zleceniu i niepracującej stacji (DEC-18). Payload stabilny przed REQ=1 aż do ACK=0. | `GO[14]` `ProbkiSzt` z `R[118]` | 273 |
| `EipInWords[18]` | `Rx.event_samplesPlaced_cycleId` | Identyfikator rzeczywiście rozpoczętego wtrysku. Wiąże zdarzenie z rozliczeniem detali. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[15]` `ProbkiCykl` z `R[119]` | 289 |
| `EipInWords[19]` | `Rx.event_samplesPlaced_stackId` | Identyfikator stosu/pojemnika nadany przez PLC. Echo production.stackId. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[16]` `ProbkiLad` z `R[120]` | 305 |
| `EipInWords[20]` | `Rx.event_spacerPlaced_stackId` | Identyfikator stosu/pojemnika nadany przez PLC. Echo production.stackId. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[17]` `PrzeklLad` z `R[121]` | 321 |
| `EipInWords[21]` | `Rx.event_stackFinished_stackId` | Identyfikator stosu/pojemnika nadany przez PLC. Echo production.stackId. Stabilne przed REQ=1 aż do ACK=0. Osobny payload każdego kanału. | `GO[18]` `PelLadLad` z `R[122]` | 337 |
| `EipInWords[22]` | `Rx.production_faultCode` | 0 brak. Kod przyczyny, odrębny od miejsca. | `GO[19]` `ProdKodBledu` z `R[97]` | 353 |
| `EipInWords[23]` | `Rx.production_loadMask` | Bity 0..4: zajęcie fizycznych obwodów próżni 1..5 według potwierdzonego profilu narzędzia. Nie liczba detali. W F-2680 obwód 3 dotyczy blistrów. Pozostałe bity 0. Ważne tylko z loadKnown=1. | `GO[20]` `ProdMaskLad` z `R[98]` | 369 |
| `EipInWords[24]` | `Rx.production_phase` | 0 nieznana. 10 oczekiwanie. 20 pobranie IMM. 30 odkładanie. 40 obsługa nośnika lub przekładek. 50 próbki lub odrzuty. 60 zatrzymywanie i powrót HOME. 70 postój. 900 błąd lub uzgodnienie. | `GO[21]` `ProdFaza` z `R[99]` | 385 |
| `EipInWords[25]` | `Rx.production_program` | 0: żaden/nieznany. 1: Pojemniki. 2: Blistry. Identyfikacja programu faktycznie uruchomionego. | `GO[22]` `ProdProgram` z `R[100]` | 401 |
| `EipInWords[26]` | `Rx.production_step` | Numer kroku bieżącego programu robota. | `GO[23]` `ProdKrok` z `R[101]` | 417 |
| `EipInWords[27]` | `Rx.production_waitCode` | Kod powodu oczekiwania. 0 brak. 10 synchronizacja. 20 pozwolenie lub partia. 30 forma. 40 siłownik chwytaka. 50 próżnia lub przedmuch. 60 dostęp do obszaru lub nośnika. 70 ACK. 80 operator lub Start. | `GO[24]` `ProdCzekaKod` z `R[102]` | 433 |
| `EipInWords[28]` | `Rx.samples_result` | 0 brak. 1 przyjęto. 2 odrzucono. Stabilne przy samples.ack=1. | `GO[25]` `ProbkiWynik` z `R[145]` | 449 |
| `EipInWords[29]` | `Rx.event_rejectsPlaced_count` | Potwierdzona ilość odłożonej grupy odrzutów 1..65535. Nie więcej niż pozostała ilość partii. Stabilne od REQ=1 do ACK=0. | `GO[26]` `OdrzutSzt` z `R[123]` | 465 |
| `EipInWords[30]` | `Rx.event_rejectsPlaced_cycleId` | Identyfikator partii odrzutów przypisany przed pobraniem. Stabilne od REQ=1 do ACK=0. | `GO[27]` `OdrzutCykl` z `R[124]` | 481 |
| `EipInWords[31]` | `Rx.event_rejectsPlaced_stackId` | Kontekst stosu w chwili przypisania partii. Odrzut nie zapełnia tacki. Stabilne od REQ=1 do ACK=0. | `GO[28]` `OdrzutLad` z `R[125]` | 497 |
