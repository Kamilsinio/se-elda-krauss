# Logiki BG i powiązania statusów kontrolera

Pakiet zawiera odczyty statusów kontrolera i monitor zadań `KRSTAT` skompilowany w KTRANS V9.40. Backup `1732` potwierdza `space_entry_di = 249` na EtherNet/IP `89/1/577`. `BG_BIND` wystawia `F[401]=ON` dla kompletnej konfiguracji źródeł w plikach. Odbiór źródeł na robocie potwierdza osobno `F[402]`.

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
| `tpEnabled` | `DO[108]` odpowiada `UO[8] TPENBL`. Na robocie porównaj oba stany z przełącznikiem TP i `SO[7]`. |
| `systemReady` / `fault` | `DO[102]` i `DO[106]` odpowiadają `UO[2] SYSRDY` i `UO[6] FAULT`. Porównaj zmianę obu par w I/O i odpowiadających im flag BG. |
| `estopActive` | `$MOR.$SAFETY_STAT`, maski 1, 2 i 64. Porównaj zmianę przy naciśnięciu i zwolnieniu każdego źródła E-STOP z ekranem `Stop Signal`. Alternatywnie użyj `Signal to set if E-STOP` na wolnym DO zmapowanym na `F[437]`. Odczyt jest diagnostyczny. |
| `inputSimulated` / `outputSimulated` | `Set if INPUT SIMULATED` i `Set if OUTPUT SIMULATED` na dwóch wolnych DO zmapowanych na `F[435–436]`. Sprawdź symulację osobno dla obu kierunków w kopii testowej. |
| `home` | Aktualna, włączona i nauczona Reference Position grupy 1. |
| `task_monitor` | `KRSTAT` odczytuje osobno `MAIN_BOX` i `MAIN_TRAY` według nazw zadań. |
| space_entry_di | numer zweryfikowanego standardowego DI z PLC poza zakresem DI121–248. ON oznacza pozwolenie wejścia po pełnym otwarciu i odebraniu KF202 |

### Odczyt backupu fizycznego z 16.12.2026

Podstawą odbioru konfiguracji jest backup `bcp-rob-20261216-1732`, V9.40P/80. `UI[1–18]` i `DI[101–118]` mają wspólne porty wejściowe `48/1/1–18`. `UO[1–20]` i `DO[101–120]` korzystają z `48/1/1–20`. W próbce `SYSRDY=OFF`, `FAULT=ON` i `TPENBL=ON` po obu stronach przypisań i na odpowiadających im flagach BG. `BG_STATUS.TP` jest bitowo identyczny z kopiami 17:17 i 16:10. Do odbioru pozostają aktualizacja `BG_STATUS` do wersji z odczytem DO i przejścia ON/OFF. [Stany I/O](../bcp/bcp-rob-20261216-1732/summary.dg#L561) · [Flagi BG](../bcp/bcp-rob-20261216-1732/summary.dg#L1211)

| Status BG | Sygnał UOP | Odczyt BG | Adres |
|---|---|---|---|
| `F[420]` | `UO[2] SYSRDY` | `DO[102]` | `48/1/2` |
| `F[422]` | `UO[6] FAULT` | `DO[106]` | `48/1/6` |
| `F[419]` | `UO[8] TPENBL` | `DO[108]` | `48/1/8` |

W kopii `1732` `SYSTEM → Config` ma `DO[201–206]`. Porównanie `DIOCFGSV.IO` z `1717` wykazało sześć dodanych wpisów rack 34. Wszystkie mają `ACTIV` na ekranie po restarcie. W próbce T1 `DO[202]`, `F[433]` i `F[417]` są ON, a AUTO i T2 są OFF. Do odbioru pozostają pozostałe przejścia trybów, oba sygnały symulacji oraz porównanie diagnostycznego E-STOP z ekranem `Stop Signal`. [Konfiguracja](../bcp/bcp-rob-20261216-1732/sysvars.sv) · [Ekran ACTIV](../bcp/bcp-rob-20261216-1732/logbook.ls#L536) · [Próbka flag](../bcp/bcp-rob-20261216-1732/summary.dg#L1208)

| Pole `SYSTEM → Config` | DO | `RACK / SLOT / START` | Flaga |
|---|---|---|---|
| `Signal to set in AUTO mode` | 201 | `34 / 1 / 432` | `F[432]` |
| `Signal to set in T1 mode` | 202 | `34 / 1 / 433` | `F[433]` |
| `Signal to set in T2 mode` | 203 | `34 / 1 / 434` | `F[434]` |
| `Set if INPUT SIMULATED` | 204 | `34 / 1 / 435` | `F[435]` |
| `Set if OUTPUT SIMULATED` | 205 | `34 / 1 / 436` | `F[436]` |
| `Signal to set if E-STOP` | 206 | `34 / 1 / 437` | `F[437]` do porównania z `$MOR.$SAFETY_STAT` |

Wszystkie **250 przypisań `89/1`** odpowiada mapie projektu, w tym `DI[249] → 89/1/577` i `DO[185] → 89/1/513`. Space Function G1 nr 1 jest włączona z UF 3 i UT 1. Adapter jest włączony z rozmiarami 40/40 WORD i `$KEEP_IO_ADP = FALSE`. Log startu zawiera `PRIO-231` (Idle) i aktywny `PRIO-083` po zmianach I/O. Do odbioru pozostają inicjalizacja I/O, połączenie `RUNNING` ze skanerem PLC oraz próba obu bitów IMM. [Mapa](../bcp/bcp-rob-20261216-1732/summary.dg#L1419) · [Adapter](../bcp/bcp-rob-20261216-1732/syseip.sv) · [Alarmy](../bcp/bcp-rob-20261216-1732/errall.ls#L3)

`$REFPOS1[1]` ma zapisane `HOME`, `ENABLED = TRUE`, `ATPERCH = TRUE` i tolerancję 0,2° na każdej z sześciu osi. Pozycja odniesienia odpowiada `MC_HOME`, a `F[425]` jest ON. Do odbioru pozostaje przejście `F[425]` poza tolerancją i publikacja do PLC. Backup potwierdza pojemność 400 `R`, 115 `PR` w G1 oraz obecność `F[759]`. [Reference Position](../bcp/bcp-rob-20261216-1732/sysvars.sv) · [R](../bcp/bcp-rob-20261216-1732/numreg.vr) · [PR](../bcp/bcp-rob-20261216-1732/posreg.vr)

`MIXLOGIC.SV` potwierdza wpisy `BG_STATUS`, `BG_PLC` i `BG_GUARD`. `KRSTAT.PC` jest w kopii. `R[361]=0`, zmienne monitora mają stan `Uninitialized`, a `F[401–404]` i `F[445]` są OFF. Do odbioru pozostaje start monitora, zmiana licznika próbki i reakcja obu main na RUN, PAUSE i ABORT. `F[402]` pozostaje OFF do odbioru źródeł. Raport fizycznego kontrolera nie wykazuje `R796`. Do importu zaktualizowanego `BG_STATUS` przygotuj TP dla docelowej konfiguracji. [Wpisy BG](../bcp/bcp-rob-20261216-1732/mixlogic.sv) · [Stan KRSTAT](../bcp/bcp-rob-20261216-1732/krstat.vr) · [Flagi](../bcp/bcp-rob-20261216-1732/summary.dg#L1193)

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
