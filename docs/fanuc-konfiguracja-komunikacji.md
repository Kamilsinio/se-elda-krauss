# Uruchomienie FANUC i połączenia z PLC

Fizyczny backup `bcp-rob-20261216-1732` potwierdza V9.40P/80, TP obu main, 250 przypisań `89/1`, adapter 40/40 WORD i sześć aktywnych przypisań rack 34. Do odbioru pozostają adresacja i wymiana ze skanerem, przejścia statusów po aktualizacji `BG_STATUS`, świeżość `KRSTAT` i próby ruchowe. [Raport fizycznego robota](../fanuc-robot/bcp/bcp-rob-20261216-1732/summary.dg) · [Stan powiązań](../fanuc-robot/BG/README.md#odczyt-backupu-fizycznego-z-16122026)

## Przygotowanie

1. W `MENU → STATUS → Version ID` odczytaj wersję, opcje i model G1. Sprawdź model, TCP i ramy przed próbą geometrii. Zapisz kopie celi, sterownika FANUC, projektu PLC z mapą i kontekstu retencji. Próby zaczynaj przy odebranej możliwości zamknięcia formy i uruchomienia napędów.
2. W kontrolowanym rozruchu użyj `MENU → NEXT → PROGRAM SETUP`. Sprawdź minimum R400, PR115, F759, dostępność `UALM[1]`, miejsce na pakiet i zajętość zasobów przez pozostałe programy, makra i BG. Konfiguracja celi zakłada 4 User Tasks, 10 User Alarms, 512 portów cyfrowych, 10 UTOOL i 9 UFRAME. Wróć przez `FCTN → START (COLD)`. `F[404]` ustaw dopiero po weryfikacji zasobów.
3. W `SYSTEM → Config` potwierdź tryb LOCAL. Kopia `1732` ma `$REMOTE_CFG.$REMOTE_TYPE=1`, odpowiadające ustawieniu Remote widocznemu we wcześniejszym zrzucie. Operator uruchamia main z SELECT. PLC obsługuje fizyczny Start i przekazuje token procesu przez EtherNet/IP. Zatrzymaj main, serwis i BG, zaimportuj spójne COMM, BG, TRAY i BOX oraz odtwórz kolekcje SELECT według [manifestu](../fanuc-robot/COMMON/collections.json). TEST używa kolidujących nazw i zasobów, więc wymaga osobnej kopii celi. [Ustawienia kontrolera](../fanuc-robot/bcp/bcp-rob-20261216-1732/sysvars.sv) · [Ekran Remote/Local](../fanuc-robot/bcp/bcp-rob-20261216-1610/logbook.ls#L1476)

## EtherNet/IP

Na stanowisku FANUC ma `10.0.1.21/16`, PLC M241 ma `10.0.1.1`, a brama to `10.0.0.200`. Backup `1732` potwierdza ustawienia `QUICC0` robota i wpis hosta `plc`. W aktualnym projekcie M241 sprawdź adres celu skanera `10.0.1.21`, a na FANUC stan adaptera `RUNNING`. Wirtualny kontroler w odizolowanej sieci testowej musi mieć wolny adres. [Pełna adresacja stanowiska](../README.md#adresacja-ip-stanowiska) · [Ethernet backupu](../fanuc-robot/bcp/bcp-rob-20261216-1732/ethernet.dg#L11) · [Instrukcja EtherNet/IP](https://studylib.net/doc/27278184/fanuc-ethernet-ip)

1. FANUC `I/O → TYPE → EtherNet/IP`. Wybierz właściwe połączenie ADP, wyłącz je na czas zmiany i wejdź w `CONFIG`. Ustaw Input i Output po **40 WORD**. Po włączeniu i wymaganym restarcie sprawdź `ONLINE` bez skanera oraz `RUNNING` po połączeniu. W `SYSTEM → Variables` sprawdź `$EIP_CFG.$KEEP_IO_ADP = FALSE` i rzeczywistą reakcję alarmu oraz sygnałów na zanik. Sprawdź także `$IO_AUTO_CFG` i `$IO_AUTO_UOP` pod kątem wpływu na istniejące przypisania.
2. W Machine Expert `Devices → Industrial Ethernet Manager → FANUC_Robot_R30iB_Plus → Connections` ustaw cyclic, configuration assembly **100/0 B**, scanner→target **151/80 B**, target→scanner **101/80 B**. Uzgodnij instancje z opcjami FANUC i EDS. Dostarczony `fanucrobot_eip_v900.eds` ma Vendor 356, Type 12, Code 4, Revision 3.1 i rozmiar domyślny 8 B. `32 ms` w obu kierunkach jest punktem wyjścia EDS do odizolowanej próby. RPI i timeouty ustal po pomiarze.
3. W `I/O Mapping` przypisz 101 do `GVL_Robot.EipInWords[0..39]` i 151 do `GVL_Robot.EipOutWords[0..39]`. `PRG_IO_Read/Write` przenoszą WORD ↔ BYTE little endian. Przywiąż `GVL_Robot.ScannerHealthy` i `GVL_Robot.ImageFresh` do rzeczywistej kondycji i aktualności połączenia FANUC. Numer połączenia 257 dotyczy ATV320. [Schneider Machine Expert](https://product-help.schneider-electric.com/Machine%20Expert/V2.0/en/ESMEEtherNetIP/ESMEEtherNetIP/D-SE-0056942.html) · [Kodek PLC](plc-robot-wire.json).

## Mapa I/O i KRAUSSIO

Wymiana procesowa FANUC odbywa się wyłącznie z PLC M241 przez EtherNet/IP. Wszystkie poniższe logiczne DI/DO/GI/GO są w rack 89, slot 1. Fizyczne I/O procesowe FANUC, w tym CRMA15 z racku 48, jest niepodłączone. Porty liczą się od 1 oddzielnie dla wejść i wyjść. Ręczna konfiguracja jest w `I/O → Digital / Group → CONFIG`. Dla GI/GO każdy wiersz ma 16 bitów. `CLR_ASG` kasuje całą mapę. [Mapa sygnałów](../fanuc-robot/COMM/mapping.csv).

| Kierunek | FANUC | Słowa PLC od 0 | Port początkowy |
|---|---|---|---|
| PLC → FANUC | DI121–248, czynne DI121–227 | 0–7 | 1 |
| PLC → FANUC | GI1–28 | 8–35 | 129 + 16 × (nr GI − 1) |
| FANUC → PLC | DO121–184 | 0–3 | 1 |
| FANUC → PLC | GO1–28 | 4–31 | 65 + 16 × (nr GO − 1) |
| PLC → FANUC | DI249, SPACE_ENTRY | 36, bit 0 | 577 |
| FANUC → PLC | DO185, SPACE_CLEAR | 32, bit 0 | 513 |

Porty 578–640 do FANUC i 514–640 do PLC stanowią rezerwę. DI228–248 należą do przypisanego bloku cyfrowego, lecz nie mają aktywnych sygnałów v2. Pierwsze dwa słowa grupowe w obu kierunkach to wersja 2 i heartbeat.

Backup `1732` potwierdza mapę `89/1` i sześć działających przypisań rack 34. [Plik I/O do próby w ROBOGUIDE](../fanuc-robot/SETUP/backup-20261216-vrc/README.md) dokumentuje wcześniejszą korektę. Wczytanie całego pliku I/O zastępuje także odrębne wpisy rack 34. Poniższe kroki opisują procedurę KRAUSSIO dla odtwarzania mapy na kopii lub kontroli po zmianach.

1. Zapisz `DIOCFGSV.IO`. Załaduj [kraussio.pc](../fanuc-robot/SETUP/kraussio.pc) przed [KRIO_CHK](../fanuc-robot/SETUP/KRIO_CHK.LS) i [KRIO_APL](../fanuc-robot/SETUP/KRIO_APL.LS). Bez loadera ASCII utwórz jednowierszowe TP z maską grup `*,*,*,*,*`, wywołujące KRAUSSIO z całkowitym argumentem `0` dla audytu i `24089` dla zapisu.
2. W odizolowanej i zatrzymanej kopii wybierz `KRIO_CHK` i wykonaj od początku. Raport znajdziesz w `MENU → USER`. `AUDIT OK - MISSING n` oznacza brakujące wpisy. Przy istniejących DI/DO121–184 i pustych GI/GO oczekiwane jest 122. Przy bazowych zakresach DI121–248 i DO121–184, pustych GI/GO i bez kanałów strefy oczekiwane jest 58. Konflikty, wymuszenia i dodatkowych właścicieli pozycji wyjaśnij przed zapisem.
3. Jeżeli autoprzydział zajął zakresy cyfrowe aż do 512, DI249 i DO185 mogą kolidować z GI1 i GO1. Po sprawdzeniu zależności wyłącz autoprzydział w kopii (`$IO_AUTO_CFG = FALSE`), ogranicz cyfrowe przypisania 89/1 do powyższych zakresów i uruchom kontroler ponownie. W VRC po restarcie pojawiły się także `DI249–312: 89/1/577` i `DO185–312: 89/1/513`. Po potwierdzeniu braku wykorzystania nadmiarowych pozycji ogranicz te wiersze do pojedynczych `DI249` i `DO185`.
4. Po zgodnym audycie uruchom `KRIO_APL`. Po `WRITTEN n - CYCLE POWER` wykonaj restart i ponów `KRIO_CHK`. Wynikiem odbiorowym jest `MAP OK - 250 ITEMS`, brak dodatkowych pozycji 89/1, stan `ACTIV` i brak wymuszeń. Pierwsze uruchomienie po zmianie przypisań może wyłączyć wyjścia. Po błędzie `SET FAILED` odczytaj numer pozycji i status, porównaj zapisy oczekujące i wykonaj ponowny audyt przed dokończeniem albo przywróć backup mapy z tej samej jednostki.

R5 toleruje nieprzypisane porty, brak komentarza i pustą grupę w dozwolonych przypadkach odczytu. Przy `CONFLICT`, `SLOT IN USE`, `SIM ACTIVE` lub `MODE` sprawdź właściciela, konfigurację i symulacje. Odtworzenie binarki w `fanuc-robot/SETUP` wykonuje KTRANS V9.40 poleceniem `ktrans.exe /ver V9.40-1 KRAUSSIO.KL`. [Źródło KAREL](../fanuc-robot/SETUP/KRAUSSIO.KL) · [FANUC KAREL Reference](https://www.mroelectric.com/static/app/product/pdfs/A05B-2518-C204-EMH.pdf).

## HOME i strefa formy

- W `SETUP → Ref Position → G1 → 1 → DETAIL` naucz odebrany HOME i zatwierdzone tolerancje J1–J6, ustaw `ENABLE`. Porównaj `@Pos`, UO7 ATPERCH i `P[1:HOME]` obu main. `BG_STATUS` zapisuje F425 z `$REFPOS1[1].$ENABLED` i `$REFPOS1[1].$ATPERCH`. Potwierdź import Mixed Logic i zmianę flagi po przekroczeniu tolerancji na docelowej rewizji. Przy ważnym F403 sprawdź DO156 zapisywane przez `PLC_TX` i odczyt HOME w PLC. Dodatkowy DO dla Reference Position wymaga osobnego, wolnego kanału.
- W `SETUP → Space fnct → G1 → DETAIL` skonfiguruj `IMM`, `Priority = High`, `Inside/Outside = Inside`, a dla samodzielnej strefy `Common Space Num = 0`, jeśli pole występuje. Użyj dedykowanego DO SPACE_CLEAR oraz DI SPACE_ENTRY poza ramką v2. W `SPACE SETUP` wprowadź wierzchołek i rozmiar obszaru w zatwierdzonej UFRAME/UTOOL. Granicę sprawdź dla całej obwiedni chwytaka i ładunku, drogi hamowania oraz wpływu opóźnień. Space Function mierzy TCP. Po uruchomieniu sprawdź zachowanie HOLD przy zaniku i powrocie DI, również w T1/JOG. Funkcje bezpieczeństwa realizuje dedykowany układ. [FANUC Basic Function B-83284EN/10, §§3.4, 3.10, 3.14](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf).

| Kanał | Wiązanie i oczekiwane działanie |
|---|---|
| SPACE_CLEAR | `Output Signal = 185`, `DO[185]` na `89/1/513` → `EipInWords[32].0` → `GVL_IO_RAW.di.ind_robot_mould_space_clear`. ON oznacza wolną strefę. Brak lub niewiarygodność odbiera KF201/KF202. |
| SPACE_ENTRY | `Input Signal = 249`, `EipOutWords[36].0` → `DI[249]` na `89/1/577`. PLC wystawia zgodę po odebraniu KF202 co najmniej o skan wcześniej, pełnym otwarciu i potwierdzeniu blokady Krauss. |
| Blokada zamykania i wynik wtrysku | Potwierdzenia Krauss do `GVL_IO_RAW.di.ind_imm_mould_closing_blocked` i `GVL_IO_RAW.di.ind_imm_reject_result_valid`. DI171 niesie odrębny status komendy PLC. |
| KF201 / KF202 | KEC11/Q0 (%QX4.0) oraz KEC11/Q1 (%QX4.1) według mapy. Potwierdź przewody, polaryzację i reakcję Krauss. `spaceConfigured`, `spaceValid`, `immOutputsVerified` wymagają weryfikacji i diagnostyki. |
| KF203–KF210 | Potwierdź faktycznego właściciela, wspólne zasilanie KF204–KF210 przez KF203:14 i warunki podtrzymania do końca rozpoczętego cyklu. |

Przed włączeniem strefy odbierz wymianę obu bitów i potwierdź reakcję przy utracie i powrocie komunikacji, ponieważ powrót DI do ON może zwolnić HOLD Space Function. Przed zdjęciem rezerwacji forma wymaga przebiegu strefy wolna → zajęta → wolna. Po utracie ważności lub niepotwierdzonym wyjeździe uzbrojenie wymaga ważnej wolnej strefy, HOME i świeżego fizycznego Startu. [Lista I/O](lista-io-plc-fanuc.md#forma-i-space-function) · [FANUC B-83284EN/09, §3.14](https://robochallenge.pl/wp-content/uploads/2021/10/R-30iB_Plus_basic_operator_manual_B-83284EN_09_Robo_Challenge.pdf#page=154) · [EUROMAP 67](https://www.euromap.org/media/recommendations/67/2015/EU%2067_Ver_1.11_May2015.pdf).

## Powiązania, serwis i odbiór

1. Potwierdź źródła AUTO/T1/T2, TP, SYSRDY, diagnostycznego E‑STOP, FAULT, symulacji I/O i HOME z [bindings.json](../fanuc-robot/BG/bindings.json). Sprawdź sygnał `SPACE_ENTRY` od bitu PLC przez `DI[249]` do `F[444]` i odczytaj `F[401]` po `BG_BIND`. Odbierz stany `MAIN_BOX` i `MAIN_TRAY` z `KRSTAT` podczas CALL/WAIT, HOLD/PAUSE, ABORT i po zakończeniu. `F[402]` ustaw po pozytywnych próbach powiązań. [Konfiguracja źródeł i monitor](../fanuc-robot/BG/README.md).
2. Przy zatrzymanych main, BG, monitorze i serwisie oraz uzgodnionym postoju wykonaj `PLC_INIT`. Potwierdź `F[736]` i `F[738]` OFF. W `SETUP → BG Logic` uruchom `BG_PLC`, `BG_STATUS` i `BG_GUARD` w trybie Normal. Uruchom monitor przez `SELECT → KRSTAT_ON` i sprawdź aktualność próbki `F[445]`. Przy odebranej mapie ustaw `F[738]`, wykonaj `PLC_LIVE` i potwierdź `F[736]` oraz zadanie `PLC_SVC`.
3. Zmierz cykl PLC, RPI i tick oraz zachowanie `$FAST_CLOCK` po zawinięciu. `R136–139` po INIT zawierają wartości próbne 64, 512, 256, 2048 w surowych tickach. Przy obu zakończonych main i pustym uzgodnionym stanowisku potwierdź wspólne `emptyConfirmed/initApproved`. Wybierz main, uzgodnij obie strony i wykonaj `PLC_REC` oraz odpowiednie lokalne komendy. [Obsługa main i recovery](../fanuc-robot/README.md#właściciel-i-recovery).

| Próba | Kryterium odbioru |
|---|---|
| Obraz i sesja | EtherNet/IP RUNNING, GI1/GO1 = 2 i zmienny heartbeat na GI2/GO2. Sprawdź zdrowie, świeżość i kolejność bitów obu stron wartościami 1, 32768 i 65535 w odizolowanym obrazie. Potwierdź puste rezerwy. |
| Forma | Sprawdź DO149 żądania pełnego otwarcia, KF202, odpowiedź Krauss i F444. Po rezerwacji KF202 opada przed zgodą wjazdu. SPACE_CLEAR przechodzi ON → OFF → ON. Przy zajęciu, nieważności wejścia i błędnym potwierdzeniu blokady wykonaj próby zamknięcia w Auto, Manual, Teach/JOG i pracy bez robota. |
| Utrata danych | Zanik EIP, restart, zatrzymanie serwisu i każdego BG, wymuszenie, HOLD/ABORT oraz SPACE_CLEAR zatrzymany na ON. Potwierdź rzeczywistą reakcję obu main podczas ruchu i WAIT, reakcję UALM[1] i adaptera, utrzymanie ładunku oraz konieczność uzgodnienia i nowego Startu. |
| Cykl i odbiór | Zweryfikuj import LS/BG/BOX, kolekcje i widoczność opisów, HOME, punkty i trajektorie, prawidłowe rozliczenie N/N+1 oraz odrębne przypadki próbek, odrzutów, Stop i recovery. Dopuść ruch, profil i reakcję alarmu dopiero po odpowiednich próbach. |

W `FILE → UTIL → Set Device` wybierz osobny katalog na MC: w VRC albo własny nośnik fizycznego kontrolera, następnie `BACKUP → All of above`. Zapisz osobno `DIOCFGSV.IO` z Digital i `SYSEIP.SV` z EtherNet/IP. Do porównania zachowaj `SUMMARY.DG`, `ETHERNET.DG`, dostępny `IOCONFIG.DG` oraz odczyty HOME, TCP, Space, IP i RPI. `.VA` z MD: służy do odczytu i porównania. Zachowaj mastering i systemowe ustawienia fizycznego robota. Przed transferem zweryfikuj zgodność modelu, wersji i opcji. Przenoś odebrane dane etapami i powtórz próby na docelowym urządzeniu. [FANUC Basic Function B-83284EN/10, rozdział 8](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf) · FANUC EtherNet/IP B-82854EN/03 §§3.2, 6.1–6.3 · FANUC ROBOGUIDE B-83234EN/03 §§2.3, 8.2.
