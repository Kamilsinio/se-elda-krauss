# Uruchomienie PLC ↔ FANUC na Teach Pendancie

Instrukcja dla stanowiska Krauss, FANUC R‑30iB Mate Plus i PLC Schneider M241. FANUC wymienia dane procesowe wyłącznie z PLC przez EtherNet/IP. Fizyczne I/O procesowe FANUC jest niepodłączone. **Kroki 1–4 możesz wykonać przed zamknięciem powiązań statusów.** Zakończysz je sprawdzeniem EtherNet/IP i heartbeat bez ruchu. Pełny odbiór obejmuje powiązania BG, sygnały w Machine Expert i próby strefy `IMM` na docelowym kontrolerze. [Lista I/O](lista-io-plc-fanuc.md) · [Konfiguracja projektu](fanuc-konfiguracja-komunikacji.md)

## 1. Przygotuj kontroler do prób bez ruchu

1. Zabezpiecz stanowisko do prób bez ruchu robota, zamknięcia formy i załączenia napędów technologicznych. Sterowniki mają pozostać dostępne do diagnostyki. Zakończ zadania `MAIN_TRAY` i `MAIN_BOX`, również jeśli któreś jest w pauzie.
2. Na Teach Pendancie wybierz `MENU → STATUS → F1 [TYPE] → Version ID`. Zapisz model grupy G1, wersję i opcje sterownika. Sprawdź dostępność EtherNet/IP Adapter, KAREL i ASCII Program Loader (`R796`). Na VRC potwierdzono import LS. Dostępność opcji na fizycznym kontrolerze sprawdź w jego `Version ID`.
3. Wybierz `MENU → FILE → F5 [UTIL] → Set Device`. Wybierz nośnik backupu, np. `UD1:` dla USB kontrolera. Wybierz `BACKUP → All of above`. Zachowaj też `DIOCFGSV.IO` i `SYSEIP.SV` oraz kopię aktualnego projektu PLC i retencji. [FANUC, obsługa plików](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=514)
4. Wejdź w `MENU → SETUP → F1 [TYPE] → BG Logic`. Zapisz obsadę i stany wierszy. Zatrzymaj wpisy projektu przez `F3 STOP`. Jeśli widzisz `BG_BIND`, zatrzymaj wiersz i usuń jego **wpis z listy BG** przez `F5 CLEAR`. W backupie VRC z 2 grudnia `BG_BIND` był uruchomiony cyklicznie. Podczas odbioru uruchomisz go raz przez `SELECT`. Programy główne również wywołują `BG_BIND` przy swoim starcie. Na postoju zakończ działające zadanie `PLC_SVC` przez ustawienie `F[736]` na OFF w `MENU → I/O → F1 [TYPE] → Flag`. W `MENU → STATUS → F1 [TYPE] → Program` sprawdź, że `PLC_SVC` się zakończył. Jeżeli pozostał w pauzie, na uzgodnionym postoju zakończ samo to zadanie z `SELECT → MONITOR → PLC_SVC → ABORT`, gdy ekran `MONITOR` jest dostępny. [FANUC, BG Logic](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=651) · [FANUC, sterowanie zadaniami](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=667) · [Sterowanie `PLC_SVC`](../fanuc-robot/COMM/PLC_SVC.LS)
5. W `MENU → NEXT → SYSTEM → F1 [TYPE] → Config` odczytaj `Remote/Local setup` i potwierdź tryb `LOCAL`. Operator uruchamia program główny lokalnie. PLC obsługuje przycisk Start procesu i wysyła token przez EtherNet/IP. [Konfiguracja projektu](fanuc-konfiguracja-komunikacji.md#przygotowanie)

**Wykonanie programu serwisowego od początku w T1.** Naciśnij `SELECT`, wskaż program, naciśnij `ENTER`, ustaw kursor w pierwszej linii i sprawdź, że lampka `STEP` jest zgaszona. Przy włączonym TP, trzymając przełącznik zezwalający zgodnie z procedurą stanowiska, przytrzymaj `SHIFT`, naciśnij i zwolnij `FWD`. Trzymaj `SHIFT` do końca jednorazowego programu. Ta sekwencja dotyczy m.in. `KRIO_CHK`, `PLC_INIT` i `BG_BIND`. [FANUC, test ciągły z Teach Pendanta](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=432)

## 2. Ustaw adapter EtherNet/IP i skaner PLC

1. **Teach Pendant.** `MENU → SETUP → F1 [TYPE] → Host Comm → TCP/IP → DETAIL`. Potwierdź FANUC `10.0.1.21/16`, PLC `10.0.1.1` i bramę `10.0.0.200`. Celi ROBOGUIDE podłączonej do sieci przypisz własny wolny adres. [Pełna adresacja stanowiska](../README.md#adresacja-ip-stanowiska)
2. **Teach Pendant.** `MENU → I/O → F1 [TYPE] → EtherNet/IP`. Odszukaj połączenie typu `ADP` z `Slot = 1`. Jeśli rozmiary wymagają zmiany, ustaw `Enable = FALSE`, przejdź do `CONFIG`, ustaw `Input size = 40 words` i `Output size = 40 words`. Wróć do listy, ustaw `Enable = TRUE` i wykonaj uzgodniony restart, jeśli ekran pokazuje `PENDING`. Bez skanera oczekuj `ONLINE`. Po zestawieniu połączenia ze skanerem oczekuj `RUNNING`. W `SYSTEM → F1 [TYPE] → Variables` sprawdź `$EIP_CFG.$KEEP_IO_ADP`. Projekt zakłada `FALSE`, a reakcję adaptera na utratę połączenia potwierdź podczas testu.
3. **Machine Expert.** Otwórz `Devices → Industrial Ethernet Manager → FANUC_Robot_R30iB_Plus → Connections`. Ustaw wymianę cykliczną i parametry z tabeli. `32 ms` w obu kierunkach jest wartością wyjściową z EDS do odizolowanej próby. Czasy robocze i timeouty ustal po pomiarze.

   | Pole | Assembly | Rozmiar | `I/O Mapping` w PLC |
   | --- | --- | --- | --- |
   | Configuration | `100` | `0 B` | — |
   | Originator → Target (`O→T`, PLC → FANUC) | `151` | `80 B` | `GVL_Robot.EipOutWords[0..39]` |
   | Target → Originator (`T→O`, FANUC → PLC) | `101` | `80 B` | `GVL_Robot.EipInWords[0..39]` |

4. **Machine Expert.** Powiąż `GVL_Robot.ScannerHealthy` i `GVL_Robot.ImageFresh` z rzeczywistym stanem i aktualnością połączenia FANUC. Numer połączenia `257` z projektu dotyczy ATV320. W `GVL_Robot.Cfg.link` przewidź `0 < heartbeatPeriod < peerTimeout < syncTimeout` i potwierdź `configured` po odbiorze konfiguracji łącza. Potwierdź, że w zadaniu cyklicznym działa `PRG_Main`, który wywołuje `PRG_IO_Read` i `PRG_IO_Write`. Wykonaj `Generate Code` na aktualnym projekcie i załaduj odebraną konfigurację PLC w trybie przewidzianym do prób. [Instancje i diagnostyka projektu](fanuc-konfiguracja-komunikacji.md#ethernetip) · [Warunki ważności łącza](../MachineExpert/Modules/RobotLink/FB_RobotLink.st) · [Schneider, diagnostyka skanera EtherNet/IP](https://www.schneider-electric.cn/zh/faqs/FA500099/)

## 3. Sprawdź mapę cyfrową i grupową

1. W `MENU → I/O → F1 [TYPE] → Digital` użyj `F3 IN/OUT` do przełączania DI/DO i `F2 CONFIG` do wyświetlenia przypisań. Analogicznie przejdź przez `F1 [TYPE] → Group` dla GI i GO. Są to sygnały logiczne adaptera EtherNet/IP. Porównaj przypisania z tabelą. W przypadku ręcznego uzupełniania wprowadź wartości w `RANGE`, `RACK`, `SLOT`, `START` oraz szerokość grupy. [FANUC, przypisania i statusy I/O](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=65)

   | Typ | Zakres | Rack / Slot | `START` | Szerokość |
   | --- | --- | --- | --- | --- |
   | DI | `121–248` | `89 / 1` | `1` | 128 bitów w zakresie |
   | DO | `121–184` | `89 / 1` | `1` | 64 bity w zakresie |
   | GI | `1–28` | `89 / 1` | `129 + 16 × (nr GI − 1)` | 16 bitów na grupę |
   | GO | `1–28` | `89 / 1` | `65 + 16 × (nr GO − 1)` | 16 bitów na grupę |
   | DI | `249` | `89 / 1` | `577` | 1 bit, SPACE_ENTRY |
   | DO | `185` | `89 / 1` | `513` | 1 bit, SPACE_CLEAR |

2. W odizolowanej celi wykonaj próbę wczytania `DIOCFGSV.IO` zgodnie z [procedurą z backupu](../fanuc-robot/SETUP/backup-20261216-vrc/README.md#wczytanie-i-odbiór). Przy zmianie ręcznej użyj `I/O → Digital / Group → CONFIG`. Przed zapisem wyjaśnij konflikty, wymuszenia oraz dodatkowych właścicieli portów. Jeśli autoprzydział zajmuje bloki grup, sprawdź `$IO_AUTO_CFG` i zależności istniejącej mapy.
3. Po wczytaniu pliku i restarcie wyeksportuj `SUMMARY.DG` i porównaj `I/O Configuration Information` z tabelą powyżej. Sprawdź 250 logicznych adresów `89/1`, stan `ACTIV`, zachowanie przypisań UOP, brak nadmiarowych pozycji `89/1` i brak symulacji. Podczas próby na stanowisku potwierdź przejście adaptera do `RUNNING` oraz oba bity strefy. [Konfiguracja FANUC–PLC](fanuc-konfiguracja-komunikacji.md#mapa-io-i-kraussio)

## 4. Uruchom pierwszą próbę komunikacji bez ruchu

1. Jeśli brakuje programów LIVE, przy zatrzymanych main, `PLC_SVC` i BG wczytaj spójny pakiet przez `FILE → DIR → LOAD` jak w kroku 3. Przy `R796` użyj zweryfikowanych `.LS`. Przy braku opcji potrzebujesz zgodnych `.TP` zbudowanych dla tej wersji, modelu i opcji. Pakiet `TEST/COMM` ma te same nazwy i jest przeznaczony do odrębnej kopii celi. [FANUC, wczytywanie programów ASCII](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=539) · [LIVE i TEST](../fanuc-robot/README.md#komunikacja-i-bg)
2. Na pierwszym **pustym i rozliczonym** postoju rozruchowym, przy zakończonych main, `PLC_SVC` i zatrzymanym BG, wybierz `SELECT → PLC_INIT` i wykonaj od pierwszej linii. W `MENU → I/O → F1 [TYPE] → Flag` odczytaj `F[736]` i `F[738]`. Obie mają być OFF po `PLC_INIT`. Do uzgodnienia po przerwanym cyklu służy procedura recovery. [Program PLC_INIT](../fanuc-robot/COMM/PLC_INIT.LS) · [FANUC, ekran Flag](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=652)
3. Wróć do `SETUP → BG Logic`. Zarejestruj `BG_PLC`, `BG_STATUS`, `BG_GUARD`, ustaw każdemu `MODE = Normal` i wybierz `F2 RUN` na każdym wierszu. Wszystkie trzy powinny pokazywać `Running`. Na ekranie `I/O → Flag` ustaw `F[738]` (`MapaOdebr`) na ON po pozytywnym audycie z kroku 3.
4. Wybierz `PLC_LIVE` przez `SELECT → ENTER`, od pierwszej linii. Do ciągłej pracy serwisu przy zabezpieczonym stanowisku użyj fizycznego przycisku `START` na pulpicie FANUC w `AUTO/LOCAL`, z wyłączonym TP. Próba w T1 z Teach Pendanta zależy od trzymania `SHIFT` i przełącznika zezwalającego. Zakończenie tej próby może zatrzymać także zadanie uruchomione przez `RUN`. W `MENU → STATUS → F1 [TYPE] → Program` potwierdź działające zadanie `PLC_SVC` i w `I/O → Flag` potwierdź `F[736] = ON`. [FANUC, ciągły test i start z pulpitu](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=432) · [FANUC, wielozadaniowość](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=667)
5. Otwórz `MENU → I/O → F1 [TYPE] → Group` i porównaj z widokiem online w PLC. Oba main pozostają zatrzymane. Natywne statusy mogą być wciąż nieważne (`F[403] = OFF`) podczas tej próby.

   | Sprawdź | Teach Pendant | Watch w Machine Expert |
   | --- | --- | --- |
   | Wersja PLC → FANUC | `GI[1] = 2` | `GVL_Robot.EipOutWords[8] = 2` |
   | Heartbeat PLC → FANUC | `GI[2]` zmienia się | `GVL_Robot.EipOutWords[9]` zmienia się |
   | Wersja FANUC → PLC | `GO[1] = 2` | `GVL_Robot.EipInWords[4] = 2` |
   | Heartbeat FANUC → PLC | `GO[2]` zmienia się | `GVL_Robot.EipInWords[5]` zmienia się |

   Jeżeli `RUNNING` jest widoczne, a `GI[1]` lub `GO[1]` mają złą wartość, wróć do przypisania obu tablic i grup oraz sprawdź wykonanie `PRG_Main` i `PLC_SVC`. Jeśli `GO[1] = 2`, a `GO[2]` stoi, sprawdź `BG_PLC`, `F[736]`, `F[738]` i aktualność skanu `PLC_SVC`. `DI[185]` i `DO[150]` oznaczają gotowość aplikacji po synchronizacji i uzgodnieniu. [Logika heartbeat FANUC](../fanuc-robot/COMM/BG_PLC.LS) · [Start serwisu](../fanuc-robot/COMM/PLC_LIVE.LS)
6. W odizolowanej próbie zatrzymaj i przywróć połączenie skanera. Obserwuj zmianę `RUNNING`, zatrzymanie odbieranego heartbeat i spadek diagnostyki zdrowia oraz świeżości w PLC. Po powrocie połączenia odczytaj nowe wartości pakietów. Oba main pozostają zatrzymane.

## 5. Ustaw i sprawdź HOME

1. W uprawnionej próbie T1 potwierdź docelową pozycję HOME oraz TCP i narzędzie. Porównaj pozycję z `P[1:HOME]` w obu programach głównych.
2. Wybierz `MENU → SETUP → F1 [TYPE] → Ref Position → G1 → wiersz 1 → F3 DETAIL`. Jeśli trzeba zapisać zweryfikowaną pozycję, ustaw kursor w polu osi i wybierz `SHIFT + F5 RECORD`. Wpisz zatwierdzone tolerancje J1–J6. Wróć do listy i użyj `F4 ENABLE` dla wiersza 1. `DO[156]` jest zapisywane przez aplikację `PLC_TX`, więc pole dodatkowego wyjścia w Reference Position pozostaw zgodne z istniejącą konfiguracją.
3. Przy działającym `BG_STATUS` obserwuj `@Pos` i w `I/O → Flag` odczytaj `F[425]`. Oczekuj ON wewnątrz tolerancji i OFF poza tolerancją. Publikację `DO[156] → EipInWords[2]` bit 3 sprawdzisz po zamknięciu powiązań i uzyskaniu `F[403] = ON`. [FANUC, Reference Position](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=147) · [BG_STATUS](../fanuc-robot/BG/BG_STATUS.LS)

## 6. Zbierz i zweryfikuj źródła statusów

Na tym etapie zapisuj **rzeczywisty operand wejściowy** dla każdego statusu. Flagi `F[416]–F[425]` i `F[428]–F[431]` w tabeli są wynikami odczytu w `BG_STATUS`. Porównuj wskazania i stany przy zabezpieczonym stanowisku, bez startu produkcji. Zmianę sygnału `SYSRDY` przy załączaniu serw sprawdź w uprawnionej próbie stacjonarnej.

| Pole `bindings.json` i flaga | Co otworzyć na Teach Pendancie | Co potwierdzić |
| --- | --- | --- |
| `autoMode`, `t1Mode`, `t2Mode` → `F[416–418]` | `MENU → I/O → F1 [TYPE] → SOP`. Obserwuj `SI[8]` i `SI[9]`, zmieniając fizyczny selektor. | Zapisz parę bitów dla każdej dostępnej pozycji AUTO/T1/T2 i porównaj ze wskazaniem trybu. Instrukcja podaje `SI[8] = ON` i `SI[9] = ON` w AUTO. Kombinacje dla T1/T2 odczytaj na docelowej jednostce. Wyniki powinny być wzajemnie wyłączne. |
| `tpEnabled` → `F[419]` | Porównaj `DO[108]`, `UO[8]`, `SO[7]` i pole `TP Enable` na ekranie `Stop Signal`. | `DO[108]` i `F[419]` przełączają się zgodnie z przełącznikiem włączenia TP. |
| `systemReady`, `fault` → `F[420]`, `F[422]` | Porównaj `DO[102]` z `UO[2] SYSRDY` i `DO[106]` z `UO[6] FAULT`. Obserwuj ekran alarmów i gotowość napędów. | Pary i flagi BG mają zgodne przejścia ON/OFF. Po odbiorze statusy są wysyłane do PLC przez EtherNet/IP. |
| `estopActive`, `inputSimulated`, `outputSimulated` → `F[421]`, `F[423]`, `F[424]` | `MENU → NEXT → SYSTEM → F1 [TYPE] → Config`. Odszukaj `Signal to set if E-STOP`, `Set if INPUT SIMULATED`, `Set if OUTPUT SIMULATED`. E‑STOP porównaj z `STATUS → Stop Signal`. | Przy braku innego potwierdzonego odczytu użyj procedury z osobnymi wewnętrznymi DO poniżej. Sprawdź osobno symulację DI i DO w kopii testowej oraz przywrócenie obu stanów OFF. |
| `KRSTAT` → `F[428–431]` | `MENU → STATUS → F1 [TYPE] → Program`. Porównaj `Task name`, `Program` i `Status` z `DATA → KAREL Vars → KRSTAT`. | Sprawdź każdy main podczas `CALL`, `WAIT`, `HOLD/PAUSE`, `ABORT` i po zakończeniu. Przy samym `PLC_SVC` potwierdź oba nieaktywne main. Jeśli odczyt zwraca odebrany kod braku zadania dla obu załadowanych main, wpisz go w `absent_status`. [Odbiór KRSTAT](../fanuc-robot/BG/README.md#monitor-krstat). |

Jeśli T2 nie jest dostępny na fizycznym selektorze, zapisz to w odbiorze. Sposób obsługi tego przypadku wymaga uzgodnienia z konfiguracją kontrolera i logiką projektu. [FANUC, System Config](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=168) · [FANUC, Program i Stop Signal](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=475) · [FANUC, sygnały SOP](https://www.mroelectric.com/static/app/product/pdfs/A05B-2518-C204-EMH.pdf#page=285) · [FANUC, wyjścia logiczne UOP](https://www.mroelectric.com/static/app/product/pdfs/A05B-2518-C204-EMH.pdf#page=292)

### Jeśli potrzebujesz osobnego DO jako źródła systemowego

1. Na kopii celi wybierz **wolne i niezależne** `DO[n]` i `F[k]` dla każdego brakującego statusu. Sprawdź wykorzystanie w programach, BG, makrach i mapie urządzenia. Wyjścia `DO[121–184]` należą do ramki v2. Flagi aplikacyjne z tabeli są już zajęte.
2. `MENU → I/O → Digital → Out → F2 CONFIG`. Dla wybranego pojedynczego DO ustaw `Rack = 34`, `Slot = 1`, `Start = k`. W `SYSTEM → Config` wpisz `n` w odpowiednim polu statusu. Po wymaganym restarcie potwierdź, że DO i `F[k]` zmieniają się zgodnie z rzeczywistym stanem. Powtórz dla pozostałych źródeł. Ten wariant jest udokumentowany jako sposób alokacji wewnętrznej flagi i wymaga próby na docelowej wersji.
3. Backup `1732` potwierdza `DO[201–206]` w `SYSTEM → Config`, sześć przypisań `34/1/432–437` w stanie `ACTIV` oraz próbkę T1 na `F[433]` i `F[417]`. Sprawdź pozostałe przejścia na `F[432–437]`. Gotowość, alarm i włączenie TP generator odczytuje z `DO[102]`, `DO[106]` i `DO[108]`. [Tabela sześciu przypisań](../fanuc-robot/BG/README.md#odczyt-backupu-fizycznego-z-16122026)

### Źródła `running/paused` dla obu main

Ekran `STATUS → Program` służy do porównania z odczytem w programie. Obecny pakiet wymaga czterech sygnałów programowych i ma te pola puste. Jeżeli kontroler nie ma zweryfikowanego osobnego źródła dla obu main, na komputerze trzeba dodać monitor zadań, np. KAREL `GET_TSK_INFO` według nazwy zadania i atrybutu `TSK_STATUS`. Sprawdź rozróżnienie `PG_RUNNING` i `PG_PAUSED`, stan po zakończeniu lub ABORT oraz reakcję na błąd odczytu i zatrzymanie monitora. W przypadku osobnego zadania ważność `BG_STATUS` musi uwzględniać świeżość jego danych. Dopiero odebrane źródła wpisz do obu par `running/paused`. [FANUC, GET_TSK_INFO](https://www.mroelectric.com/static/app/product/pdfs/A05B-2518-C204-EMH.pdf#page=488) · [Wymagania powiązań BG](../fanuc-robot/BG/README.md#uzupełnienie-bindingsjson)

## 7. Powiąż kanały Space Function

1. Dla strefy `IMM` mapa EtherNet/IP przewiduje dwa dodatkowe bity. Przed włączeniem strefy potwierdź oba przypisania w `I/O → Digital → CONFIG`. [Status wdrożenia](lista-io-plc-fanuc.md#forma-i-space-function)

   | Funkcja | Kandydat FANUC | Powiązanie w PLC |
   | --- | --- | --- |
   | `SPACE_ENTRY`, zgoda PLC na wjazd | `DI[249]` (`89/1/577`) | Assembly `151`, `EipOutWords[36].0` |
   | `SPACE_CLEAR`, strefa wolna | `DO[185]` (`89/1/513`) | Assembly `101`, `EipInWords[32].0` |

2. Sprawdź przepływ obu bitów w projekcie PLC. Powiąż rzeczywiste potwierdzenie `GVL_IO_RAW.di.ind_imm_mould_closing_blocked`. Ustal również źródło ważności wyniku odrzutu `ind_imm_reject_result_valid` oraz diagnostykę `spaceConfigured`, `spaceValid`, `LocalIoHealthy` i `immOutputsVerified`. Te powiązania w PLC warunkują odbiór strefy i procesu.
3. W `MENU → SETUP → F1 [TYPE] → Space fnct` wybierz grupę `G1`, wiersz `IMM`, `F3 DETAIL`. Ustaw `DISABLE` na czas edycji. Dla powyższej mapy ustaw `Inside/Outside = Inside`, `Priority = High`, `Input Signal = 249`, `Output Signal = 185`. W `F3 SPACE` ustaw odebraną geometrię strefy. Włącz `ENABLE` po weryfikacji sygnałów, granicy, TCP, obwiedni chwytaka i ładunku oraz drogi zatrzymania.
4. `space_entry_di` w `bindings.json` wskazuje `249`. Odczyty `DI[178]`/`F[558]` i `DI[176]`/`F[556]` służą do potwierdzenia położenia formy. Odczyt `DI[249] → F[444]` sprawdzisz po wgraniu BG. Pełny przebieg strefy i zgody PLC sprawdzisz w kroku 9, po odbiorze powiązań i uzyskaniu gotowości aplikacji. [Lista I/O](lista-io-plc-fanuc.md#forma-i-space-function) · [FANUC, Space Function](https://robochallenge.pl/wp-content/uploads/2021/10/R-30iB_Plus_basic_operator_manual_B-83284EN_09_Robo_Challenge.pdf#page=154)

## 8. Wygeneruj, wgraj i odbierz powiązania

1. Na komputerze porównaj przygotowane źródła i przypisania `F[432–437]` oraz `DI[249]` z docelowym kontrolerem. Po zmianie powiązań odtwórz pakiet poleceniem `python -B tools/build_fanuc_tray.py` i sprawdź go przez `python -B tools/check_plc_release.py`. Przygotuj `krstat.pc` i `KRSTAT_ON` do wczytania razem z BG i oboma main. [Źródła i kompilacja KRSTAT](../fanuc-robot/BG/README.md).
2. Na Teach Pendancie zatrzymaj main i serwis do wymiany pakietu. W `SETUP → BG Logic` zatrzymaj odpowiednie wpisy przez `F3 STOP` i wyzeruj `F[402]` przed zmianą powiązań. Wgraj spójny pakiet z `FILE → DIR → LOAD` tak jak w kroku 4. Uruchom `BG_BIND` **raz** z `SELECT`, od pierwszej linii. Odczytaj `I/O → Flag → F[401]`. ON jest wynikiem kompletnego `BG_BIND`. Jeśli pozostaje OFF, sprawdź, który plik został wgrany i które pole wejściowe pozostało puste.
3. Rozpocznij odbiór z `F[402]=OFF`. Uruchom trzy BG w `Normal`, wykonaj `SELECT → KRSTAT_ON` raz i przywróć serwis LIVE jak w punktach 4.3–4.5. Potwierdź zmianę `R[361]` i świeżość `F[445]`. Porównaj źródła z flagami w `I/O → Flag`, w tym `F[444]` z dedykowanym DI. Po odbiorze zasobów (`R1–400`, PR do `115`, F do `759`, `UALM[1]`, zajętość banków i zadań) ustaw `F[404]` na ON. Po pozytywnych próbach powiązań ustaw `F[402]` na ON. `BG_STATUS` wystawi `F[403]`, gdy `F[401]`, `F[402]`, `F[404]` i `F[445]` są ON.
4. Zweryfikuj pełny tor do PLC. HOME `DO[156] → W2.3`, AUTO `DO[153] → W2.0`, T1 `DO[164] → W2.11`, T2 `DO[165] → W2.12`, alarm `DO[155] → W2.2`. `W2` oznacza `GVL_Robot.EipInWords[2]`. Porównaj również odpowiednio `DO[154]`, `DO[157]`, `DO[160]`, `DO[163]`, `DO[166]` i status wybranego main z [listą I/O](lista-io-plc-fanuc.md#statusy-robota-do-konfiguracji). [Odbiór powiązań BG](../fanuc-robot/BG/README.md)

## 9. Przejdź do prób procesu po odbiorze powiązań

1. W odizolowanym teście sprawdź zanik i powrót EtherNet/IP, utratę ważności statusów i reakcję na zatrzymanie serwisu lub BG. Zmierz cykl PLC, RPI i jednostkę `$FAST_CLOCK`. Dobierz watchdog oraz timeout synchronizacji po pomiarze. Po `PLC_INIT` `R[136–139]` zawierają wartości próbne w surowych tickach. Po powrocie komunikacji aplikacja ma wymagać uzgodnienia i kolejnego fizycznego Startu. [Próby połączenia i timingi](fanuc-konfiguracja-komunikacji.md#powiązania-serwis-i-odbiór)
2. Przed ruchem odbierz obwody bezpieczeństwa, alarmy, geometrię, tory procesu oraz osobny fizyczny Stop. Uzgodnij fizyczny ładunek i kontekst obu stron przy postoju. Przy pierwszym rozruchu pustej i rozliczonej stacji, z robotem w HOME, oboma main zakończonymi i ważnymi danymi, wejdź w `I/O → Flag`. Ustaw `F[407]` jako potwierdzenie pustego postoju, następnie `F[406]` jako żądanie inicjalizacji i sprawdź, czy `F[405]` potwierdza inicjalizację. W PLC potwierdź uzgodniony stan. Przy `R[126] = 30` (RECOVERY) i uzgodnionych kanałach wykonaj `SELECT → PLC_REC` od pierwszej linii. `R[126] = 40` oznacza stan READY łącza po stronie robota, a `F[745] = ON` ważną sesję obu stron. `RUNNING` adaptera i heartbeat potwierdzają transport. [Inicjalizacja w BG_STATUS](../fanuc-robot/BG/BG_STATUS.LS#L61) · [PLC_REC](../fanuc-robot/COMM/PLC_REC.LS) · [Uzgodnienie na HMI](hmi-instructions.md)
3. Wybierz i uruchom lokalnie jeden program przez `SELECT → F1 [TYPE] → Collections → PRODUKCJA`, `MAIN_TRAY` albo `MAIN_BOX`, zgodny ze zleceniem PLC. Zastosuj procedurę INIT lub recovery właściwą dla stanu stanowiska i sprawdź gotowość programu do przyjęcia Startu. Na pierwszą kontrolowaną próbę procesu podaj świeży fizyczny Start `S5`. PLC przekaże nowy licznik na `GI[28]`. [INIT, receptury i recovery](../fanuc-robot/README.md#właściciel-i-recovery)
4. W ramach kontrolowanej próby z zabezpieczoną formą sprawdź kolejność `KF202 OFF → potwierdzenie blokady zamknięcia i pełne otwarcie → SPACE_ENTRY ON → SPACE_CLEAR ON/OFF/ON`. `KF202` ma opaść przynajmniej skan PLC wcześniej niż zgoda wjazdu. Potwierdź reakcję na zanik i powrót zgody, utratę ważności strefy oraz żądanie zamknięcia przy zajętej strefie w przewidzianych trybach. [Próby odbiorcze formy](fanuc-konfiguracja-komunikacji.md#powiązania-serwis-i-odbiór)
