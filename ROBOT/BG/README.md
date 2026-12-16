# Logiki BG i powiązania statusów kontrolera

Pakiet zawiera odczyty statusów kontrolera i monitor zadań `KRSTAT` skompilowany w KTRANS V9.40. `space_entry_di = 249` wskazuje zgodę PLC na wjazd przez EtherNet/IP `89/1/577`. `BG_BIND` wystawia `F[401]=ON` dla kompletnej konfiguracji źródeł. Odbiór źródeł na robocie potwierdza osobno `F[402]`.

## Programy uruchamiane jako BG Logic

| Program | Lokalizacja | Odpowiedzialność |
|---|---|---|
| BG_PLC | [komunikacja LIVE](../COMM/BG_PLC.LS) | heartbeat PLC/robot, watchdog partnera i serwisu, aktualność BG_STATUS/BG_GUARD |
| BG_STATUS | [BG_STATUS.LS](BG_STATUS.LS) | natywne statusy, arbiter NONE/BOX/TRAY, rzeczywiste HOME, program i zwolnienie obszarów |
| BG_GUARD | [BG_GUARD.LS](BG_GUARD.LS) | dopuszczenie produkcji i zatrzask krytycznego przerwania |

Zarejestruj te trzy programy w `SETUP → BG Logic`. `BG_BIND` jest wywoływany jednorazowo. `PLC_SVC` i `KRSTAT` działają jako osobne zadania bez grupy ruchu.

BG_PLC jest jedynym writerem heartbeat GO. PLC_TX zapisuje pozostałe DO/GO. BG_STATUS i BG_GUARD operują lokalnym interfejsem R/F; PLC jest właścicielem rzeczywistych wyjść chwytaka i EUROMAP.

BG_STATUS oraz BG_GUARD zapisują własne znaczniki $FAST_CLOCK. W LIVE używają dwóch rejestrów, które w odizolowanym TEST służą jako mockClock/testResult; aliasy są jawne w [manifeście tacek](../TRAY/resources.json). Pakietów nie łączyć. Cofnięcie zegara lub nieaktualny skan odbiera ważność. Jednostkę zegara i timeouty należy zmierzyć na V9.40.

## Źródła statusów

Dla każdego pola podać udokumentowany odczyt kontrolera lub wyrażenie boolowskie, potwierdzone na fizycznej wersji. Generator dopuszcza źródła systemowe i wskazane wewnętrzne I/O; odrzuca samą stałą bez źródła. Nie zapisuje zmiennych systemowych ani przypisań I/O.

| Pole | Wymagane znaczenie |
|---|---|
| `autoMode` / `t1Mode` / `t2Mode` | W `SYSTEM → Config` przypisz pola trybów do trzech wolnych DO. Zmapuj je odpowiednio na `F[432–434]` przez rack 34, slot 1, start numer flagi. Potwierdź dostępne pozycje i wzajemną wyłączność. |
| `tpEnabled` | `UO[8]`. Jeśli ten sygnał nie odpowiada włączeniu TP, porównaj `SO[7]` i użyj go po potwierdzeniu. |
| `systemReady` / `fault` | `UO[2]` i `UO[6]`. Alternatywy `KRSTAT.systemReady` i `KRSTAT.fault` odczytują logiczne `OPOUT[17]` i `OPOUT[21]` z tej samej próbki monitora. Użyj alternatywy po sprawdzeniu obu stanów na docelowym FANUC. |
| `estopActive` | `$MOR.$SAFETY_STAT`, maski 1, 2 i 64. Porównaj zmianę przy naciśnięciu i zwolnieniu każdego źródła E-STOP z ekranem `Stop Signal`. Alternatywnie użyj `Signal to set if E-STOP` na wolnym DO zmapowanym na `F[437]`. Odczyt jest diagnostyczny. |
| `inputSimulated` / `outputSimulated` | `Set if INPUT SIMULATED` i `Set if OUTPUT SIMULATED` na dwóch wolnych DO zmapowanych na `F[435–436]`. Sprawdź symulację osobno dla obu kierunków w kopii testowej. |
| `home` | Aktualna, włączona i nauczona Reference Position grupy 1. |
| `task_monitor` | `KRSTAT` odczytuje osobno `MAIN_BOX` i `MAIN_TRAY` według nazw zadań. |
| space_entry_di | numer zweryfikowanego standardowego DI z PLC poza zakresem DI121–248. ON oznacza pozwolenie wejścia po pełnym otwarciu i odebraniu KF202 |

`BG_STATUS` zapisuje `F[425:W_HOME]` z pól `$REFPOS1[1].$ENABLED` i `$REFPOS1[1].$ATPERCH`. Na docelowej rewizji FANUC potwierdź import Mixed Logic i zmianę `F[425]` po wejściu w tolerancję oraz wyjściu poza nią. Publikacja HOME do PLC wymaga ważności `F[403]`. `PLC_TX` zapisuje `DO[156]` na podstawie przygotowanej ramki v2.

Przed przypisaniem wyjść diagnostycznych sprawdź ich wykorzystanie na kontrolerze, w programach i w mapie I/O. Po zmianie `SYSTEM → Config` wykonaj restart wymagany przez FANUC i porównaj źródło z flagą wewnętrzną. [FANUC System Config](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=168) · [Flagi rack 34](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=652).

Potwierdź przejście `EipOutWords[36].0 → DI[249] → F[444]`. Po zmianie powiązań odtwórz pakiet poleceniem `python -B tools/build_fanuc_tray.py`. `F[401]` oznacza komplet konfiguracji. `F[403]` wymaga również `F[402]` po odbiorze źródeł, `F[404]` po sprawdzeniu zasobów i `F[445]` ze świeżą próbką monitora.

## Monitor KRSTAT

Wczytaj [krstat.pc](krstat.pc) i `KRSTAT_ON` do tego samego pakietu LIVE co oba main. Po `PLC_INIT`, przy zatrzymanych main i po wyzerowaniu `F[402]`, wykonaj `KRSTAT_ON` jednorazowo przez `SELECT`. Powtórz start monitora po jego zakończeniu lub restarcie kontrolera. Kompilację źródła [KRSTAT.KL](KRSTAT.KL) wykonaj z tego katalogu poleceniem `ktrans.exe /ver V9.40-1 KRSTAT.KL`.

Przy obu załadowanych main i działającym `PLC_SVC` porównaj `STATUS → Program` z `box_state`, `tray_state`, `box_status` i `tray_status` w `DATA → KAREL Vars → KRSTAT`. Sprawdź przed pierwszym startem, podczas CALL i WAIT, przy HOLD/PAUSE, po ABORT oraz po normalnym zakończeniu. `0` w polu `*_state` oznacza zakończone zadanie, `1` pracę, `2` pauzę, `-1` wynik nierozstrzygnięty. Jeżeli V9.40 zwraca kod błędu dla nieaktywnego zadania, wpisz go w `absent_status` wyłącznie po potwierdzeniu, że oznacza brak zadania obu załadowanych main. Wartość domyślna `0` akceptuje tylko poprawne odpowiedzi API. `write_status` pokazuje wynik zapisu do `R[361]`.

`R[361]` zawiera licznik próbki razy 64 i sześć bitów danych. Bity 0–3 oznaczają kolejno BOX praca, BOX pauza, TRAY praca, TRAY pauza. Bity 4–5 to odczyt gotowości i alarmu z KAREL. Publikacja `0` oznacza wynik nieważny. `BG_STATUS` wymaga zmiany licznika i sprawdza jego wiek względem `R[138]` w tickach `$FAST_CLOCK`. Zmierz okres monitora i cykl BG. Potwierdź spadek `F[445]` i `F[403]` po zakończeniu `KRSTAT` i ponowne uzgodnienie przed Startem.

## Reakcje i ograniczenia

[Właściciel i recovery](../README.md#właściciel-i-recovery) opisuje właściciela R331 i procedurę inicjalizacji/zmiany trybu. Właściciela zapisuje wyłącznie BG_STATUS. Po przyznaniu main i jego etapy korzystają z prywatnych banków. Oba natywnie aktywne/paused main lub oba żądania powodują konflikt, blokadę appArm/productionPermit i konieczność jawnego uzgodnienia.

BG_GUARD sprawdza sesję, aktualność BG, tryb i status kontrolera, wybrany program, zlecenie, ważność używanych obwodów, ładunek i potwierdzenia siłowników oraz dostęp do zajętych obszarów. Celowe zwalnianie grupy jest odróżnione od utraty pozostałych niesionych detali.

Przy przerwaniu blokuje appArm/productionPermit, zatrzaskuje recovery i unieważnia aktualną pewność ładunku. Zachowuje maskę i kontekst do uzgodnienia. Nie zrzuca próżni przez reset rejestrów ani nie wystawia bezpośrednich poleceń cewek.

UALM[1] jest osobną instrukcją zgłoszenia procesu. Warunki alarmu sterują skokami wyłącznie do przodu. Loader V9.40 zgłaszał ASBN-092, gdy UALM znajdowało się w jednoliniowym IF Mixed Logic. Przed alarmApproved trzeba potwierdzić na kontrolerze reakcję MAIN_TRAY i MAIN_BOX podczas ruchu i WAIT oraz sposób ponownego dopuszczenia. Potwierdzić także alarm zaniku adaptera i zachowanie po zatrzymaniu PLC_SVC, BG_PLC i każdego BG. Do tego czasu alarmApproved/motionApproved są OFF.

recoveryApproved umożliwia operatorowi skasowanie alarmu i przeprowadzenie uzgodnienia bez ponawiania zgłoszenia w każdej próbie resetu; nie kasuje blokady procesu ani nie daje komendy ruchu. Do wznowienia potrzebne są spójny kontekst, gotowa sesja oraz nowy fizyczny Start.

Zwolnienie obszaru jest ważne także po zwykłym Stop, nawet bez newOperationPermit/finishPermit. Potwierdzenie z drogi programu jest unieważniane przy zmianie trybu, nieznanej pozycji lub przerwaniu; po zakończeniu programu nie dowodzi miejsca robota po ręcznym jogu. HOME, clear i granted są sygnałami procesowymi, nie safety.

## Odbiór przed ruchem

Sprawdzić dostępność R1–400, F do 759 i PR do 115 przed potwierdzeniem `capacityVerified`. Sprawdzić zasoby R/F/PR i kolizje z makrami/BG, wykonać import LS oraz zatwierdzić składnię na V9.40P/80. Domyślny tryb skanowania BG to Normal. Czasy skanu i obciążenie wymagają pomiaru. BG mogą wracać po zasileniu zgodnie z ustawieniem kontrolera, a produkcja wymaga jawnej inicjalizacji i uzgodnienia.

Źródła odniesienia obejmują dostarczony HandlingTool 8.30 i manual zmiennych Rev.G (§2.3.23–25, §2.5.1, §2.12.27.4, §2.15.11). [KAREL `GET_TSK_INFO`](https://www.mroelectric.com/static/application/product/pdfs/A05B-2518-C204-EMH.pdf#page=488). Odbiór źródeł na fizycznym V9.40P/80 pozostaje otwarty.
