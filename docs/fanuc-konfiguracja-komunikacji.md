# Uruchomienie FANUC i połączenia z PLC

Najnowszy backup `bcp-rob-20261217-1025` zawiera raport V9.40P/80 i dotychczasowe programy. Przed wgraniem zweryfikuj model, aktualny stan I/O i zachowanie statusów w próbach. [Odczyt backupu](../fanuc-robot/BG/README.md#najnowszy-backup-fizyczny)

## Przygotowanie

1. W `MENU → STATUS → Version ID` odczytaj wersję, opcje i model G1. Sprawdź model, TCP i ramy przed próbą geometrii. Zapisz kopie celi, sterownika FANUC, projektu PLC z mapą i kontekstu retencji. Próby zaczynaj przy odebranej możliwości zamknięcia formy i uruchomienia napędów.
2. W kontrolowanym rozruchu użyj `MENU → NEXT → PROGRAM SETUP`. Sprawdź minimum R400, PR115, F759, dostępność `UALM[1]`, miejsce na pakiet i zajętość zasobów przez pozostałe programy, makra i BG. Konfiguracja celi zakłada 4 User Tasks, 10 User Alarms, 512 portów cyfrowych, 10 UTOOL i 9 UFRAME. Wróć przez `FCTN → START (COLD)`.
3. W `SYSTEM → Config` potwierdź tryb LOCAL. Operator uruchamia MAIN lokalnie. PLC obsługuje S5 i przekazuje `startToken` przez EtherNet/IP. Procedura wymiany dotychczasowego pakietu i obsady BG jest w instrukcji TP. [Instrukcja Teach Pendanta](instrukcja-uruchomienia-plc-fanuc.md)

## EtherNet/IP

Na stanowisku FANUC ma `10.0.1.21/16`, PLC M241 ma `10.0.1.1`, a brama to `10.0.0.200`. W projekcie M241 sprawdź adres celu skanera, a na FANUC stan adaptera `RUNNING`. [Pełna adresacja stanowiska](../README.md#adresacja-ip-stanowiska) · [Ethernet backupu](../fanuc-robot/bcp/bcp-rob-20261217-1025/ethernet.dg)

1. FANUC `I/O → TYPE → EtherNet/IP`. Wybierz właściwe połączenie ADP, wyłącz je na czas zmiany i wejdź w `CONFIG`. Ustaw Input i Output po **40 WORD**. Po włączeniu i wymaganym restarcie sprawdź `ONLINE` bez skanera oraz `RUNNING` po połączeniu. W `SYSTEM → Variables` sprawdź `$EIP_CFG.$KEEP_IO_ADP = FALSE` i rzeczywistą reakcję alarmu oraz sygnałów na zanik. Sprawdź także `$IO_AUTO_CFG` i `$IO_AUTO_UOP` pod kątem wpływu na istniejące przypisania.
2. W Machine Expert `Devices → Industrial Ethernet Manager → FANUC_Robot_R30iB_Plus → Connections` ustaw cyclic, configuration assembly **100/0 B**, scanner→target **151/80 B**, target→scanner **101/80 B**. Uzgodnij instancje z opcjami FANUC i EDS. Dostarczony `fanucrobot_eip_v900.eds` ma Vendor 356, Type 12, Code 4, Revision 3.1 i rozmiar domyślny 8 B. `32 ms` w obu kierunkach jest punktem wyjścia EDS do odizolowanej próby. RPI i timeouty ustal po pomiarze.
3. W `I/O Mapping` przypisz 101 do `GVL_Robot.EipInWords[0..39]` i 151 do `GVL_Robot.EipOutWords[0..39]`. `PRG_IO_Read/Write` przenoszą WORD ↔ BYTE little endian. Przypisz identyfikator połączenia adaptera FANUC do `GVL_Robot.FanucConnectionId`. `PRG_IO_Read` wylicza kondycję z `EIPSC.EipGetHealth` i świeżość obrazu z heartbeat v2 z limitem `Cfg.link.peerTimeout`. Po odtworzeniu połączenia wymagana jest kolejna zmiana heartbeat. Numer 257 jest zarezerwowany dla ATV320. [Schneider Machine Expert](https://product-help.schneider-electric.com/Machine%20Expert/V2.0/en/ESMEEtherNetIP/ESMEEtherNetIP/D-SE-0056942.html) · [Kodek PLC](plc-robot-wire.json).

## Mapa I/O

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

Przed zmianami zapisz `DIOCFGSV.IO` danej jednostki. Porównaj przypisania w `I/O → Digital / Group → CONFIG` z tabelą, w tym brak nakładania zakresów rack 89 oraz obecność niezależnych mapowań UOP i rack 34. Wczytanie całego pliku I/O może zastąpić również te wpisy. [Raport backupu](../fanuc-robot/bcp/bcp-rob-20261217-1025/summary.dg)

## HOME i strefa formy

- W `SETUP → Ref Position → G1 → 1 → DETAIL` naucz odebrany HOME i zatwierdzone tolerancje J1–J6, ustaw `ENABLE`. Porównaj `@Pos`, UO7 ATPERCH i `P[1:HOME]` obu main. `BG_PLC` zapisuje F425 z `$REFPOS1[1].$ENABLED` i `$REFPOS1[1].$ATPERCH`. Potwierdź import Mixed Logic i zmianę flagi po przekroczeniu tolerancji na docelowej rewizji. Przy ważnym F403 sprawdź DO156 zapisywane przez `BG_PLC` i odczyt HOME w PLC. Dodatkowy DO dla Reference Position wymaga osobnego, wolnego kanału.
- W `SETUP → Space fnct → G1 → DETAIL` skonfiguruj `IMM`, `Priority = High`, `Inside/Outside = Inside`, a dla samodzielnej strefy `Common Space Num = 0`, jeśli pole występuje. Użyj dedykowanego DO SPACE_CLEAR oraz DI SPACE_ENTRY poza ramką v2. W `SPACE SETUP` wprowadź wierzchołek i rozmiar obszaru w zatwierdzonej UFRAME/UTOOL. Granicę sprawdź dla całej obwiedni chwytaka i ładunku, drogi hamowania oraz wpływu opóźnień. Space Function mierzy TCP. Po uruchomieniu sprawdź zachowanie HOLD przy zaniku i powrocie DI, również w T1/JOG. Funkcje bezpieczeństwa realizuje dedykowany układ. [FANUC Basic Function B-83284EN/10, §§3.4, 3.10, 3.14](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf).

| Kanał | Wiązanie i oczekiwane działanie |
|---|---|
| SPACE_CLEAR | `Output Signal = 185`, `DO[185]` na `89/1/513` → `EipInWords[32].0` → `GVL_IO_RAW.di.ind_robot_mould_space_clear`. ON oznacza wolną strefę. Brak lub niewiarygodność odbiera KF201/KF202. |
| SPACE_ENTRY | `Input Signal = 249`, `EipOutWords[36].0` → `DI[249]` na `89/1/577`. PLC wystawia zgodę po odebraniu KF202 co najmniej o skan wcześniej, pełnym otwarciu KF103 i potwierdzonej reakcji interfejsu. |
| Blokada zamykania i wynik wtrysku | Brak osobnych DI. Blokada procesowa wynika z KF103 i wycofanego KF202 w poprzednim skanie. Wynik KF101 odczytać po KF103. DI171 niesie status komendy PLC. |
| KF201 / KF202 | KEC11/Q0 (%QX4.0) oraz KEC11/Q1 (%QX4.1) według mapy. Okablowanie, polaryzację i reakcję Krauss potwierdził uruchamiający w zakresie BOX. `spaceValid` wymaga bieżącego obrazu skanera. |
| KF203–KF210 | Odebrana mapa niezależnych styków, KF204 HIGH = bez robota. Sekwencja BOX: KF203 do KF103, wyrzutniki po KF103. KF207–KF210 bez zezwoleń. Blistry oczekują na uzgodnienie. |

Przed włączeniem strefy odbierz wymianę obu bitów i potwierdź reakcję przy utracie i powrocie komunikacji, ponieważ powrót DI do ON może zwolnić HOLD Space Function. Przed zdjęciem rezerwacji forma wymaga przebiegu strefy wolna → zajęta → wolna. Po utracie ważności lub niepotwierdzonym wyjeździe uzbrojenie wymaga ważnej wolnej strefy, HOME i świeżego fizycznego Startu. [Lista I/O](lista-io-plc-fanuc.md#forma-i-space-function) · [FANUC B-83284EN/09, §3.14](https://robochallenge.pl/wp-content/uploads/2021/10/R-30iB_Plus_basic_operator_manual_B-83284EN_09_Robo_Challenge.pdf#page=154) · [EUROMAP 67](https://www.euromap.org/media/recommendations/67/2015/EU%2067_Ver_1.11_May2015.pdf).

## Odbiór komunikacji

Uruchom `BG_PLC` i `BG_GUARD` w trybie `Normal`. Zmierz cykl PLC, RPI, częstotliwość `$FAST_CLOCK` i czasy obu BG. Sprawdź wartości `R[136–139]` w tickach, opóźnienie reakcji po zaniku i zachowanie zegara po zawinięciu. Przejście do gotowości wymaga dwustronnej synchronizacji, neutralnych ACK i uzgodnienia po stronie PLC. [Konfiguracja BG](../fanuc-robot/BG/README.md)

| Próba | Kryterium odbioru |
|---|---|
| Obraz i sesja | EtherNet/IP RUNNING, GI1/GO1 = 2 i zmienny heartbeat na GI2/GO2. Sprawdź zdrowie, świeżość i kolejność bitów obu stron wartościami 1, 32768 i 65535 w odizolowanym obrazie. Potwierdź puste rezerwy. |
| Forma | Sprawdź DO149 żądania pełnego otwarcia, KF202, odpowiedź Krauss i F444. Po rezerwacji KF202 opada przed zgodą wjazdu. SPACE_CLEAR przechodzi ON → OFF → ON. Przy zajęciu, nieważności wejścia i błędnym potwierdzeniu blokady wykonaj próby zamknięcia w Auto, Manual, Teach/JOG i pracy bez robota. |
| Utrata danych | Zanik EIP, restart, zatrzymanie każdego BG, wymuszenie, HOLD/ABORT oraz SPACE_CLEAR zatrzymany na ON. Potwierdź rzeczywistą reakcję obu main podczas ruchu i WAIT, reakcję UALM[1] i adaptera, utrzymanie ładunku oraz konieczność uzgodnienia i nowego Startu. |
| Cykl i odbiór | Zweryfikuj import LS/BG/BOX, kolekcje i widoczność opisów, HOME, punkty i trajektorie, prawidłowe rozliczenie N/N+1 oraz odrębne przypadki próbek, odrzutów, Stop i recovery. Dopuść ruch, profil i reakcję alarmu dopiero po odpowiednich próbach. |

W `FILE → UTIL → Set Device` wybierz osobny katalog na MC: w VRC albo własny nośnik fizycznego kontrolera, następnie `BACKUP → All of above`. Zapisz osobno `DIOCFGSV.IO` z Digital i `SYSEIP.SV` z EtherNet/IP. Do porównania zachowaj `SUMMARY.DG`, `ETHERNET.DG`, dostępny `IOCONFIG.DG` oraz odczyty HOME, TCP, Space, IP i RPI. `.VA` z MD: służy do odczytu i porównania. Zachowaj mastering i systemowe ustawienia fizycznego robota. Przed transferem zweryfikuj zgodność modelu, wersji i opcji. Przenoś odebrane dane etapami i powtórz próby na docelowym urządzeniu. [FANUC Basic Function B-83284EN/10, rozdział 8](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf) · FANUC EtherNet/IP B-82854EN/03 §§3.2, 6.1–6.3 · FANUC ROBOGUIDE B-83234EN/03 §§2.3, 8.2.

## Diagnostyka przedmuchu

`R[369]` pokazuje ostatni obsłużony lub odrzucony `startToken`. `R[368]` rozróżnia oczekiwanie (0), przedmuch w toku (10), wynik gotowy do przyjęcia przez MAIN (20) i wykorzystanie wyniku (40). `R[372]` przechowuje przyczynę przerwania i zeruje się po udanym przedmuchu.

| Kod | Znaczenie |
|---|---|
| 1811 | Utrata warunków lub zmiana tokenu podczas oczekiwania na wynik. |
| 1812 | Przekroczony limit oczekiwania FANUC na odpowiedź. |
| 1813 | ACK lub kanał nieneutralny na wejściu, brak ważności obwodu lub załączone ssanie przed startem. |
| 1814 | Odmowa lub błąd odpowiedzi PLC podczas przedmuchu. |
| 1815 | Po powrocie ACK do stanu neutralnego co najmniej jeden obwód miał nieprawidłowy odczyt, próżnię lub załączone ssanie. |

`blowTime` w PLC steruje fizyczną długością przedmuchu, a `releaseTimeout` ogranicza czas potwierdzenia po stronie PLC. Limit oczekiwania FANUC jest oddzielny i wymaga pomiaru na docelowym kontrolerze. [Logika przedmuchu PLC](../MachineExpert/Modules/RobotGripper/FB_RobotGripper.st)
