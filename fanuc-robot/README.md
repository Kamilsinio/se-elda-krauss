# FANUC w stanowisku Krauss

Docelowe urządzenia to FANUC M‑20iD/25 (A05B-1228-B202, R25920836) i R‑30iB Mate Plus (A05B-2682-B144, E25910205). Tabliczka kontrolera podaje 3 × 200–230 V AC, 50/60 Hz, 3,0 kVA. Fizyczny backup z 20.10.2026 ma HandlingTool V9.40P/80. Backup celi ROBOGUIDE `krauss-robot-test` z 30.11.2026 zawiera TP obu main i programy BG/BOX, a raport identyfikuje wirtualny kontroler V9.40P/91 z modelem ARC Mate 120iD. Status uruchomienia, mapa i próby są w [instrukcji konfiguracji](../docs/fanuc-konfiguracja-komunikacji.md). [Metadane backupu VRC](bcp/BACKUP-2026-11-30/BACKDATE.DT) · [Raport systemu VRC](bcp/BACKUP-2026-11-30/SUMMARY.DG).

## Produkcja

Operator wybiera i uruchamia program lokalnie przez `SELECT → TYPE → Collections → PRODUKCJA`. Fizyczny Start jest przyjmowany przez PLC, który przekazuje nowy `startToken` modulo 65536. Po uruchomieniu i recovery program pobiera wartość bazową tokenu i czeka na kolejną zmianę. Start UOP i zdalny wybór programu są poza zakresem. Kolekcje `TACKI`, `POJEMNIKI`, `WSPOLNE` i `DIAGNOSTYKA` tworzy się jako typ CO po wczytaniu podprogramów. [Kolekcje SELECT](COMMON/collections.json).

| Program | Przebieg i nastawy |
|---|---|
| [MAIN_TRAY](TRAY/MAIN_TRAY.LS) | Pobranie pustej tacki z P3 i odłożenie na windzie. Cztery grupy po dwie sztuki z dobrego wtrysku są odkładane osobno na 20 nauczonych celach PR96–115. Pierwsze cztery kolumny od lewej zapełnia od dołu, górny rząd od prawej. Tacka mieści 40 detali z pięciu dobrych wtrysków. Profil rozdziela cztery obwody par i obwód tacki. `pairCylinderMap` przypisuje V502–V505 do par, po jednym siłowniku na parę. |
| [MAIN_BOX](BOX/MAIN_BOX.LS) | PLC podaje pojemnik i utrzymuje pozycję windy. Robot odkłada grupy w kolejnych sekcjach P1–P3, w ramach sekcji najpierw zmienia X. Cała partia mieści się w jednej sekcji. P2/P3 można wyłączyć przez X=Y=0. Pojemność sekcji musi być wielokrotnością liczby grup. Robot dodaje Z warstwy i przekłada pojedynczą przekładkę między warstwami. Staging `trayHeight`, `traysPerStack` i `trayMask` oznaczają w BOX skok Z, liczbę warstw i maskę przekładki. |

Przyjęte żądanie próbek obejmuje cały następny komplet. Odrzut ma pierwszeństwo i trafia do miejsca próbek z osobnym rozliczeniem. Obie dyspozycje omijają sloty produkcyjne. Szukanie tacki lub przekładki jest krokowe z ograniczonym zejściem i liczbą prób. Przed produkcją zatwierdza się geometrię, czasy i profil rzeczywistego narzędzia. Test TRAY modeluje niezależne siłowniki F‑2844. F‑2680 grupuje ruchy, a porty Y502/Y503 pozostają do potwierdzenia.

Podprogramy `TR_*` i `BX_*` sprawdzają argument CALL, właściciela i działanie właściwego main. `INIT/APPLY/EXIT` obsługują nastawy i wybór, `CHECK/READY/PACK` przygotowują zadania, `IMM/DROP/FULL` wykonują pobranie z formy i odkładanie, a `STOP/REPORT/BADSTATE/GUARD` prowadzą postój, diagnostykę i blokadę ruchu. Krok 710 oznacza zwykły postój, 720 zamknięte zlecenie w HOME, 900 uzgodnienie.

Każdy main używa odrębnego osiowego `P[1:HOME]` zgodnego z Reference Position 1 i osobnej uczonej drogi powrotnej. Przy wymaganiu współrzędnych przez loader naucz punkt w kopii uruchomieniowej, wyeksportuj LS i przenieś właściwy rekord `P[1]` z `/POS` do `TRAY/home.pos` albo `BOX/home.pos`, po czym wygeneruj LS. Cele TRAY i bazy BOX wymagają sprawdzenia UFRAME/UTOOL, pionowego podejścia po Z, TCP, ładunku i całej drogi z detalem. [Punkty TRAY](TRAY/points.csv) · [Punkty BOX](BOX/points.csv).

## Właściciel i recovery

`BG_STATUS` zapisuje `R331` (0 wolny, 1 BOX, 2 TRAY). Przyznanie wymaga zgodnych statusów właściwego main, HOME, zamkniętego zlecenia, znanego pustego chwytaka i rozliczenia cykli oraz kanałów. Równoczesne wybranie obu main blokuje dopuszczenie i wymaga wspólnego uzgodnienia przy obu zadaniach zakończonych. `expectedProgram` i status `PLC_SVC` nie identyfikują main.

| Komenda lokalna | TRAY | BOX | Zastosowanie |
|---|---|---|---|
| INIT | F1 | F101 | Zeruje prywatny bank wybranego, rozbrojonego main przy zamkniętym zleceniu i potwierdzonym pustym postoju. |
| NEW | F2 | F102 | Przygotowuje nowy pusty kontekst po domknięciu zlecenia i uzgodnieniu stacji. |
| RECOVERY / sprawdzono kontekst z PLC | F3/F4 | F103/F104 | Zezwala na uzgodnienie i potwierdza porównanie kontekstu z PLC. |
| Potwierdzony pusty postój | F5 | F105 | Jawne potwierdzenie stanu fizycznego. |
| Wczytaj RECEPTURA do staging / APPLY | F485/F47 | F486/F151 | Wczytuje i stosuje nastawy w zamkniętym, rozliczonym postoju. APPLY jest jednorazowe. |
| EXIT | F48 | F152 | Jednorazowe żądanie zwolnienia właściciela w 710, 720 albo 900 po zamknięciu zlecenia, przy HOME, potwierdzonym pustym postoju i rozliczonej partii. |

Nastawy są oddzielne od kopii aktywnej. Po odbiorze można podać komplet kluczy staging w `TRAY/recipe.json` lub `BOX/recipe.json`, żeby generator zapisał nastawy w sekcji RECEPTURA właściwego main. Zmianę programu zakończ przez EXIT i zakończenie poprzedniego zadania, również w PAUSE.

Zwykły Stop zachowuje częściowo napełniony nośnik i pozwala dokończyć rozpoczęte operacje N/N+1. BOX kończy rozpoczętą obsługę przekładki, a w przypadku oczekiwania przed wejściem może odłożyć tę czynność do wznowienia, jeśli brak nierozliczonego wtrysku. Po ABORT, utracie sesji lub przerwaniu krytycznym sprawdź fizyczny ładunek, cykl, indeksy i trwałe skutki ACK w PLC. Wróć uzgodnioną drogą do faktycznego HOME, doprowadź kanały do stanu neutralnego, zakończ synchronizację i potwierdź recovery oraz sprawdzenie kontekstu. Wznowienie niepewnego odłożenia wymaga rozliczenia rzeczywistego stanu. Przerwane pobranie tacki, koniec pełnej tacki lub nierozliczona przekładka, warstwa albo stos wymagają jawnego sprawdzenia fizycznego i rozliczenia. Po uzgodnieniu wymagany jest świeży fizyczny Start. INIT zachowaj dla pustego, rozliczonego stanowiska.

## Komunikacja i BG

Jedynym partnerem wymiany procesowej FANUC jest PLC M241 przez EtherNet/IP. DI, DO, GI i GO opisują logiczne sygnały adaptera `89/1`. Fizyczne I/O procesowe FANUC jest niepodłączone. PLC rozstrzyga wyjścia EUROMAP 67 oraz pneumatykę chwytaka. Ramka v2 ma **227 pól i 80 B w każdym kierunku**. PLC `PRG_IO_Read/Write` przenoszą 40 WORD ↔ 80 BYTE w kolejności little endian. Pola i ich semantykę określa [katalog sygnałów v2](../docs/robot-plc-signals.json), a offsety [mapa FANUC](COMM/mapping.csv) i [layout PLC](../docs/plc-robot-wire.json).

- `PLC_LIVE` uruchamia `PLC_SVC`, który wywołuje `PLC_SCAN` dla RX, linku, walidacji żądań i TX. Po obu wymianach sync REQ/ACK oraz uzgodnieniu następuje READY. Heartbeat i aktualność grup warunkują ważność danych. Utrata sesji cofa uzbrojenie i zachowuje dane wymagające uzgodnienia.
- `BG_PLC` zapisuje wyłącznie swój heartbeat GO i nadzoruje łącze, serwis oraz pozostałe BG. `PLC_TX` zapisuje pozostałe DO/GO. `BG_STATUS` odczytuje statusy kontrolera oraz świeżą próbkę `KRSTAT` dla obu main. `BG_GUARD` odbiera dopuszczenie i żąda uzgodnienia przy krytycznym przerwaniu. `BG_BIND` i `KRSTAT_ON` wywołuje się jawnie przy rozruchu. [Powiązania i odbiór BG](BG/README.md).
- PLC rejestruje wtrysk na potwierdzonym fizycznym starcie. `cycleId`, `batchCount` i wynik są związane z przydzieloną partią. Pobranie rejestruje `immPickupCompleted` po wyjeździe z formy. Rozliczenie dobrych detali, próbek i odrzutów korzysta z osobnych kanałów z `count/cycleId/stackId`. Warstwa i stos mają odrębne zdarzenia. Stop kończy również rozpoczęty fizycznie N+1, jeśli N jest odkładany.
- Wymiana zdarzenia przebiega `REQ=1 → ACK=1 → REQ=0 → ACK=0`. Nadajnik utrzymuje payload do końca wymiany, odbiorca wystawia ACK po zapisaniu skutku. Niepewny ACK po utracie sesji wymaga uzgodnienia. Przedmuch daje ACK dopiero po wyniku terminalnym, a utrzymane żądanie nie powtarza impulsu.
- Przy wjeździe do obszaru utrzymuj `accessReq` i korzystaj z ważnego `granted`. `clear` pochodzi z faktycznego wyjazdu. Przed wjazdem do formy wymagane są pełne otwarcie, zdjęta zgoda na zamknięcie i osobny sprzętowy DI `SPACE_ENTRY`. `SPACE_CLEAR` pochodzi ze Space Function, poza ramką v2.
- Na PLC `FB_RobotController` prowadzi kodek, link, zdarzenia, rejestr cykli, chwytak, obszary i recovery. `GVL_RobotRetain.Context` ma schemat 4. Zachowuje dane do uzgodnienia także po zaniku zasilania. Retencję, ważność źródeł i bezpieczne zachowanie pneumatyki trzeba odebrać na stanowisku. [Integracja PLC](../MachineExpert/Programs/PRG_Main.st) · [GVL robota](../MachineExpert/GVLs/GVL_Robot.st).

`TEST/COMM` jest odrębnym pakietem tylko do osobnej kopii kontrolera. Powiela nazwy LIVE i zajmuje R1–28. `PLC_TEST` przeprowadza synchronizację i zdarzenie z count=7, oczekuje `testResult=1` przy `configured/run=OFF`. Wyjścia i heartbeat są zerowane, `PLC_LIVE` nie uruchamia serwisu. [Zasoby TEST](TEST/COMM/resources.json).

Na HMI i pendancie szukaj przyczyny z bieżącym krokiem i `faultCode`. W obu main 1001 oznacza nastawy, 1100–1102 dopuszczenie ruchu, punkt lub stan, 1201 przedmuch, 1301–1303 przyjęcie partii, 1401–1409 uzgodnienie, 1501–1502 szukanie i potwierdzenie próżni, 1601 grupę/cel odkładania, 1700 + numer kroku timeout, 1800 blokadę BG, a 1900 niespójny stan sekwencji. Kody przypisane poszczególnym warunkom odczytasz w podprogramach wskazanych przez aktywny krok.

## Makra chwytaka pod User Key

| Program | Działanie po naciśnięciu |
|---|---|
| [MC_AXIS7](COMM/MC_AXIS7.LS) | Przełącza V501 między potwierdzoną pozycją prostą (HOME) a złamaną (WORK). |
| [MC_VAC4](COMM/MC_VAC4.LS) | Przełącza ssanie detali V509–V512 w jednym skanie PLC. Jeśli wszystkie cztery komendy ssania są włączone, wyłącza komplet. W pozostałych stanach załącza komplet. Obwód tacki V513 jest niezależny. |

Wczytaj oba makra z aktualnym pakietem LIVE `COMM` i odpowiadającą mu wersją PLC. Oba programy mają pustą maskę grup ruchu. W `MENU → SETUP → Macro` przypisz każdy program do wybranego `UK[n]`. [FANUC Basic Function B-83284EN/10, §9.1](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=561)

Makra są dostępne przy aktywnym pendancie w T1, w trybie Manual PLC z wyłączoną współpracą, przy HOME robota, zamkniętym zleceniu, postoju i potwierdzonym przekazaniu chwytaka (`manualGripperHandover`). PLC weryfikuje komunikację, blokady i pozwolenia poszczególnych obwodów. Komunikat „Chwytak: brak potwierdzenia” oznacza brak potwierdzonego przyjęcia z PLC. Położenie osi i poziom podciśnienia odczytuje się z istniejących potwierdzeń chwytaka.

`PLC_TX` przekazuje żądanie 601 lub 602 przez GO24. PLC odpowiada w GI14 kodem 610 (gotowość), 611 (przyjęto 601), 612 (przyjęto 602) lub 619 (odmowa). Po zakończeniu makro zwalnia żądanie. Następna zmiana wymaga ponownego stanu gotowości. Bieżące adresy EtherNet/IP i rozmiar ramki pozostają wspólne z produkcją.

## Makro ruchowe HOME

`MC_HOME` ma podtyp Macro i grupę ruchu 1. Wybiera `UTOOL_NUM=1` i wykonuje jeden ruch osiowy `J P[1:HOME] 100% FINE`. Linia `//OVERRIDE=1%` jest wyłączona, więc ruch odbywa się z aktualną globalną korektą prędkości. Punkt lokalny ma UF 0, UT 1 i osie 0°, −38,977°, 20,720°, 0°, −110,720°, 0°. [MC_HOME](COMM/MC_HOME.LS)

W `MENU → SETUP → Macro` przypisz program do wybranego `SU[n]`. Przy pracy w T1 z aktywnym pendantem trzymaj `SHIFT` do końca ruchu. [FANUC Basic Function B-83284EN/10, §9.1](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=561)

Przed użyciem potwierdź zgodność punktu z Reference Position 1 i sprawdź całą trajektorię od planowanej pozycji startowej z rzeczywistym chwytakiem i ładunkiem. Makro jedzie bezpośrednio do punktu HOME w osiach.

## Źródła i weryfikacja

| Potrzeba | Źródło |
|---|---|
| Nastawy, kroki, przydział rejestrów i flag | [TRAY](TRAY/resources.json) · [BOX](BOX/resources.json) · [COMMON](COMMON/resources.json) · [COMM](COMM/resources.json) |
| Znaczenia operandów na pendancie, jednostki i kody | [Produkcja CSV](COMMON/descriptions.csv) · [Produkcja JSON](COMMON/descriptions.json) · [COMM CSV](COMM/descriptions.csv) · [COMM JSON](COMM/descriptions.json) |
| Zmiana pakietu programów na istniejącym kontrolerze | [Migracja nazw](program-migration.csv) · [Odbiór i backup](../docs/fanuc-konfiguracja-komunikacji.md) |

Na kontrolerze sprawdź R1–400, flagi do F759 i PR do PR115 oraz zajętość przez inne programy. COMM/TRAY używają R1–200, BOX R201–330, wybór i dane wspólne R331–360, w tym R359–360 dla makr. R361–367 obsługują statusy BG i monitor zadań. R368–400 są rezerwą. Konfiguracja pozostawia zatwierdzenia zasobów, wiązań, ruchu i uczenia wyłączone do odbioru.

Źródła LIVE i słowniki odtwarzają [generator COMM](../tools/build_fanuc_comm.py), [generator produkcji i BG](../tools/build_fanuc_tray.py) oraz [generator kodeka PLC](../tools/build_plc_robot.py). Zmieniaj definicje generatorów i opisy operandów u źródła. Weryfikuj przez `python -B tools/check_plc_release.py` z katalogu repozytorium. Zestaw obejmuje wykonanie ST/LS z modelami sygnałów i urządzeń oraz porównanie plików generowanych.
