# Uruchomienie FANUC i połączenia z PLC

Docelowy M‑20iD/25 z R‑30iB Mate Plus ma fizyczny backup V9.40P/80 z 20.10.2026. Raport `SUMMARY.DG` celi `krauss-robot-test` z 30.11.2026 identyfikuje VRC V9.40P/91 z modelem ARC Mate 120iD i potwierdza pełną mapę 89/1 bez dodatkowych zakresów rezerwowych. Backup zawiera TP obu main. Ponowny audyt `KRIO_CHK`, zgodność aktualnych LS z TP, wymiana ze skanerem, pełny cykl VRC i uruchomienie na docelowym robocie pozostają do potwierdzenia. [Raport VRC](../ROBOT/bcp/BACKUP-2026-11-30/SUMMARY.DG) · [Stan integracji PLC](station-integration.md#stan-integracji-i-warunki-odbioru)

## Przygotowanie

1. W `MENU → STATUS → Version ID` odczytaj wersję, opcje i model G1. Sprawdź model, TCP i ramy przed próbą geometrii. Zapisz kopie celi, sterownika FANUC, projektu PLC z mapą i kontekstu retencji. Próby zaczynaj przy odebranej możliwości zamknięcia formy i uruchomienia napędów.
2. W kontrolowanym rozruchu użyj `MENU → NEXT → PROGRAM SETUP`. Sprawdź minimum R400, PR115, F759, dostępność `UALM[1]`, miejsce na pakiet i zajętość zasobów przez pozostałe programy, makra i BG. Konfiguracja celi zakłada 4 User Tasks, 10 User Alarms, 512 portów cyfrowych, 10 UTOOL i 9 UFRAME. Wróć przez `FCTN → START (COLD)`. `F[404]` ustaw dopiero po weryfikacji zasobów.
3. W `SYSTEM → Config` potwierdź tryb LOCAL. Operator uruchamia main z SELECT, a PLC obsługuje fizyczny Start. Zachowaj przypisania UOP istniejących urządzeń. Zatrzymaj main, serwis i BG, zaimportuj spójne COMM, BG, TRAY i BOX oraz odtwórz kolekcje SELECT według [manifestu](../ROBOT/COMMON/collections.json). TEST używa kolidujących nazw i zasobów, więc wymaga osobnej kopii celi.

## EtherNet/IP

W `SETUP → Host Comm → TCP/IP → DETAIL` sprawdź port, IP i maskę względem projektu. Plan P0001 podaje FANUC `192.168.0.40`, PLC `192.168.0.1`, maskę `255.255.255.0`. Adresację potwierdź przed konfiguracją. Wirtualny kontroler w odizolowanej sieci testowej musi mieć wolny adres.

1. FANUC `I/O → TYPE → EtherNet/IP`. Wybierz właściwe połączenie ADP, wyłącz je na czas zmiany i wejdź w `CONFIG`. Ustaw Input i Output po **40 WORD**. Po włączeniu i wymaganym restarcie sprawdź `ONLINE` bez skanera oraz `RUNNING` po połączeniu. W `SYSTEM → Variables` sprawdź `$EIP_CFG.$KEEP_IO_ADP = FALSE` i rzeczywistą reakcję alarmu oraz sygnałów na zanik. Sprawdź także `$IO_AUTO_CFG` i `$IO_AUTO_UOP` pod kątem wpływu na istniejące przypisania.
2. W Machine Expert `Devices → Industrial Ethernet Manager → FANUC_Robot_R30iB_Plus → Connections` ustaw cyclic, configuration assembly **100/0 B**, scanner→target **151/80 B**, target→scanner **101/80 B**. Uzgodnij instancje z opcjami FANUC i EDS. Dostarczony `fanucrobot_eip_v900.eds` ma Vendor 356, Type 12, Code 4, Revision 3.1 i rozmiar domyślny 8 B. `32 ms` w obu kierunkach jest punktem wyjścia EDS do odizolowanej próby. RPI i timeouty ustal po pomiarze.
3. W `I/O Mapping` przypisz 101 do `GVL_Robot.EipInWords[0..39]` i 151 do `GVL_Robot.EipOutWords[0..39]`. `PRG_IO_Read/Write` przenoszą WORD ↔ BYTE little endian. Przywiąż `GVL_Robot.ScannerHealthy` i `GVL_Robot.ImageFresh` do rzeczywistej kondycji i aktualności połączenia FANUC. Numer połączenia 257 dotyczy ATV320. [Schneider Machine Expert](https://product-help.schneider-electric.com/Machine%20Expert/V2.0/en/ESMEEtherNetIP/ESMEEtherNetIP/D-SE-0056942.html) · [Kodek PLC](plc-robot-wire.json).

## Mapa I/O i KRAUSSIO

Wszystkie poniższe pozycje są w rack 89, slot 1. Porty liczą się od 1 oddzielnie dla wejść i wyjść. Ręczna konfiguracja jest w `I/O → Digital / Group → CONFIG`. Dla GI/GO każdy wiersz ma 16 bitów. Zachowaj przypisania przewodowe, w tym rack 48. `CLR_ASG` kasuje całą mapę. [Mapa sygnałów](../ROBOT/COMM/mapping.csv).

| Kierunek | FANUC | Słowa PLC od 0 | Port początkowy |
|---|---|---|---|
| PLC → FANUC | DI121–248, czynne DI121–227 | 0–7 | 1 |
| PLC → FANUC | GI1–28 | 8–35 | 129 + 16 × (nr GI − 1) |
| FANUC → PLC | DO121–184 | 0–3 | 1 |
| FANUC → PLC | GO1–28 | 4–31 | 65 + 16 × (nr GO − 1) |

Porty 577–640 do FANUC i 513–640 do PLC pozostają rezerwą. DI228–248 należą do przypisanego bloku cyfrowego, lecz nie mają aktywnych sygnałów v2. Pierwsze dwa słowa grupowe w obu kierunkach to wersja 2 i heartbeat.

1. Zapisz `DIOCFGSV.IO`. Załaduj [kraussio.pc](../ROBOT/SETUP/kraussio.pc) przed [KRIO_CHK](../ROBOT/SETUP/KRIO_CHK.LS) i [KRIO_APL](../ROBOT/SETUP/KRIO_APL.LS). Bez loadera ASCII utwórz jednowierszowe TP z maską grup `*,*,*,*,*`, wywołujące KRAUSSIO z całkowitym argumentem `0` dla audytu i `24089` dla zapisu.
2. W odizolowanej i zatrzymanej kopii wybierz `KRIO_CHK` i wykonaj od początku. Raport znajdziesz w `MENU → USER`. `AUDIT OK - MISSING n` oznacza brakujące wpisy. Przy istniejących DI/DO121–184 i pustych GI/GO oczekiwane jest 120, a przy pełnych DI/DO i pustych GI/GO 56. Konflikty, wymuszenia i dodatkowych właścicieli pozycji wyjaśnij przed zapisem.
3. Jeżeli autoprzydział zajął zakresy cyfrowe aż do 512, DI249 i DO185 zaczynają kolidować z GI1 i GO1. Po sprawdzeniu zależności wyłącz autoprzydział w kopii (`$IO_AUTO_CFG = FALSE`), ogranicz cyfrowe przypisania 89/1 do powyższych zakresów i uruchom kontroler ponownie. W VRC po restarcie pojawiły się także `DI249–312: 89/1/577` i `DO185–312: 89/1/513`. To zbędne przypisania rezerwy. Po potwierdzeniu braku ich wykorzystania zwolnij tylko te dodatkowe wiersze i powtórz odczyt.
4. Po zgodnym audycie uruchom `KRIO_APL`. Po `WRITTEN n - CYCLE POWER` wykonaj restart i ponów `KRIO_CHK`. Wynikiem odbiorowym jest `MAP OK - 248 ITEMS`, brak dodatkowych pozycji 89/1, stan `ACTIV` i brak wymuszeń. Pierwsze uruchomienie po zmianie przypisań może wyłączyć wyjścia. Po błędzie `SET FAILED` odczytaj numer pozycji i status, porównaj zapisy oczekujące i wykonaj ponowny audyt przed dokończeniem albo przywróć backup mapy z tej samej jednostki.

R4 toleruje nieprzypisane porty, brak komentarza i pustą grupę w dozwolonych przypadkach odczytu. Przy `CONFLICT`, `SLOT IN USE`, `SIM ACTIVE` lub `MODE` sprawdź właściciela, konfigurację i symulacje. Odtworzenie binarki w `ROBOT/SETUP` wykonuje KTRANS V9.40 poleceniem `ktrans.exe /ver V9.40-1 KRAUSSIO.KL`. [Źródło KAREL](../ROBOT/SETUP/KRAUSSIO.KL) · [FANUC KAREL Reference](https://www.mroelectric.com/static/app/product/pdfs/A05B-2518-C204-EMH.pdf).

## HOME i strefa formy

- W `SETUP → Ref Position → G1 → 1 → DETAIL` naucz odebrany HOME i zatwierdzone tolerancje J1–J6, ustaw `ENABLE`. Porównaj `@Pos`, UO7 ATPERCH i `P[1:HOME]` obu main. `BG_STATUS` zapisuje F425 z `$REFPOS1[1].$ENABLED` i `$REFPOS1[1].$ATPERCH`. Potwierdź import Mixed Logic i zmianę flagi po przekroczeniu tolerancji na docelowej rewizji. Przy ważnym F403 sprawdź DO156 zapisywane przez `PLC_TX` i odczyt HOME w PLC. Dodatkowy DO dla Reference Position wymaga osobnego, wolnego kanału.
- W `SETUP → Space fnct → G1 → DETAIL` skonfiguruj `IMM`, `Priority = High`, `Inside/Outside = Inside`, a dla samodzielnej strefy `Common Space Num = 0`, jeśli pole występuje. Użyj dedykowanego DO SPACE_CLEAR oraz DI SPACE_ENTRY poza ramką v2. W `SPACE SETUP` wprowadź wierzchołek i rozmiar obszaru w zatwierdzonej UFRAME/UTOOL. Granicę sprawdź dla całej obwiedni chwytaka i ładunku, drogi hamowania oraz wpływu opóźnień. Space Function mierzy TCP. Po uruchomieniu sprawdź zachowanie HOLD przy zaniku i powrocie DI, również w T1/JOG. Funkcje bezpieczeństwa realizuje dedykowany układ. [FANUC Basic Function B-83284EN/10, §§3.4, 3.10, 3.14](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf).

| Kanał | Wiązanie i oczekiwane działanie |
|---|---|
| SPACE_CLEAR | Wyjście Space Function do `GVL_IO_RAW.di.ind_robot_mould_space_clear`. ON oznacza wolną strefę. Brak lub niewiarygodność odbiera KF201/KF202. |
| SPACE_ENTRY | `GVL_IO_RAW.dout.ctrl_robot_mould_entry_permit` do DI FANUC przypisanego w `space_entry_di`. PLC wystawia zgodę po odebraniu KF202 co najmniej o skan wcześniej, pełnym otwarciu i potwierdzeniu blokady Krauss. |
| Blokada zamykania i wynik wtrysku | Potwierdzenia Krauss do `GVL_IO_RAW.di.ind_imm_mould_closing_blocked` i `GVL_IO_RAW.di.ind_imm_reject_result_valid`. DI171 niesie odrębny status komendy PLC. |
| KF201 / KF202 | KEC11/Q0 (%QX4.0) oraz KEC11/Q1 (%QX4.1) według mapy. Potwierdź przewody, polaryzację i reakcję Krauss. `spaceConfigured`, `spaceValid`, `immOutputsVerified` wymagają weryfikacji i diagnostyki. |
| KF203–KF210 | Potwierdź faktycznego właściciela, wspólne zasilanie KF204–KF210 przez KF203:14 i warunki podtrzymania do końca rozpoczętego cyklu. |

Ważne sygnały odczytuj z rzeczywistych źródeł. Przed zdjęciem rezerwacji forma wymaga przebiegu strefy wolna → zajęta → wolna. Po utracie ważności lub niepotwierdzonym wyjeździe uzbrojenie wymaga ważnej wolnej strefy, HOME i świeżego fizycznego Startu. [Wejścia PLC](../Modules/PRG_Main.st) · [Wyjścia PLC](../Modules/PRG_IO_Write.st) · [Mapa I/O](io-mapping-krauss.csv) · [EUROMAP 67](https://www.euromap.org/media/recommendations/67/2015/EU%2067_Ver_1.11_May2015.pdf).

## Powiązania, serwis i odbiór

1. W [bindings.json](../ROBOT/BG/bindings.json) potwierdź dziesięć aktualnych sygnałów kontrolera obejmujących pozycje AUTO/T1/T2, TP, system ready, E‑STOP diagnostyczny, fault, symulację wejścia i wyjścia oraz HOME z Reference Position. Powiąż oddzielne running/paused dla każdego main i dedykowane DI SPACE_ENTRY. W `I/O → UOP` kandydatami do porównania są UO2 SYSRDY, UO6 FAULT, UO7 ATPERCH i UO8 TPENBL. W `STATUS → Program` porównaj oba zadania w MAIN, CALL/WAIT, HOLD/PAUSE, ABORT oraz po zakończeniu. Źródło HOME jest wpisane w pliku, pozostałe wiązania są otwarte. Zaktualizuj opis operandów generatora przy dodaniu źródła, odtwórz LS, wykonaj `BG_BIND` i zweryfikuj F401. F402 ustaw po pozytywnych próbach powiązań.
2. Przy zatrzymanych main i BG, uzgodnionym postoju i wygaszonym serwisie wykonaj `PLC_INIT`; F736 i F738 powinny być OFF. Zarejestruj i uruchom dokładnie `BG_PLC`, `BG_STATUS`, `BG_GUARD` w `SETUP → BG Logic` w trybie Normal. Przy odebranej mapie ustaw F738, uruchom `PLC_LIVE` i potwierdź F736 oraz zadanie `PLC_SVC`.
3. Zmierz cykl PLC, RPI i tick oraz zachowanie `$FAST_CLOCK` po zawinięciu. `R136–139` po INIT zawierają wartości próbne 64, 512, 256, 2048 w surowych tickach. Przy obu zakończonych main i pustym uzgodnionym stanowisku potwierdź wspólne `emptyConfirmed/initApproved`. Wybierz main, uzgodnij obie strony i wykonaj `PLC_REC` oraz odpowiednie lokalne komendy. [Obsługa main i recovery](../ROBOT/README.md#właściciel-i-recovery).

| Próba | Kryterium odbioru |
|---|---|
| Obraz i sesja | EtherNet/IP RUNNING, GI1/GO1 = 2 i zmienny heartbeat na GI2/GO2. Sprawdź zdrowie, świeżość i kolejność bitów obu stron wartościami 1, 32768 i 65535 w odizolowanym obrazie. Potwierdź puste rezerwy. |
| Forma | Sprawdź DO149 żądania pełnego otwarcia, KF202, odpowiedź Krauss i F444. Po rezerwacji KF202 opada przed zgodą wjazdu. SPACE_CLEAR przechodzi ON → OFF → ON. Przy zajęciu, nieważności wejścia i błędnym potwierdzeniu blokady wykonaj próby zamknięcia w Auto, Manual, Teach/JOG i pracy bez robota. |
| Utrata danych | Zanik EIP, restart, zatrzymanie serwisu i każdego BG, wymuszenie, HOLD/ABORT oraz SPACE_CLEAR zatrzymany na ON. Potwierdź rzeczywistą reakcję obu main podczas ruchu i WAIT, reakcję UALM[1] i adaptera, utrzymanie ładunku oraz konieczność uzgodnienia i nowego Startu. |
| Cykl i odbiór | Zweryfikuj import LS/BG/BOX, kolekcje i widoczność opisów, HOME, punkty i trajektorie, prawidłowe rozliczenie N/N+1 oraz odrębne przypadki próbek, odrzutów, Stop i recovery. Dopuść ruch, profil i reakcję alarmu dopiero po odpowiednich próbach. |

W `FILE → UTIL → Set Device` wybierz osobny katalog na MC: w VRC albo własny nośnik fizycznego kontrolera, następnie `BACKUP → All of above`. Zapisz osobno `DIOCFGSV.IO` z Digital i `SYSEIP.SV` z EtherNet/IP. Do porównania zachowaj `SUMMARY.DG`, `ETHERNET.DG`, dostępny `IOCONFIG.DG` oraz odczyty HOME, TCP, Space, IP i RPI. `.VA` z MD: służy do odczytu i porównania. Zachowaj mastering i systemowe ustawienia fizycznego robota. Przed transferem zweryfikuj zgodność modelu, wersji i opcji. Przenoś odebrane dane etapami i powtórz próby na docelowym urządzeniu. [FANUC Basic Function B-83284EN/10, rozdział 8](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf) · FANUC EtherNet/IP B-82854EN/03 §§3.2, 6.1–6.3 · FANUC ROBOGUIDE B-83234EN/03 §§2.3, 8.2.
