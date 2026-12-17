# Uruchomienie FANUC na Teach Pendancie

Pakiet LIVE dla FANUC ARC Mate 120iD używa ramki EtherNet/IP v2. Wersja źródłowa jest sprawdzana offline. Przed próbami ruchu sprawdź konfigurację DCS i obwód HBK na stanowisku. [Odczyt backupu](../fanuc-robot/BG/README.md#najnowszy-backup-fizyczny)

## 1. Przygotuj pakiet i zabezpiecz postój

1. Na komputerze wygeneruj pakiet z katalogu repozytorium poleceniami `python -B tools/build_fanuc_comm.py` i `python -B tools/build_fanuc_tray.py`. Przygotuj pliki TP w środowisku zgodnym z docelową wersją V9.40. Punkty lokalne `P[1:HOME]` i wszystkie używane PR wymagają zgodności z odebraną geometrią robota, narzędziem i konfiguracją osi.
2. Na uzgodnionym postoju wykonaj i oznacz backup `All of Above` z `MENU → FILE → [TYPE] → File`. Zapisz bieżącą obsadę BG, zadania oraz przypisania makr. Zakończ programy ruchowe i sprawdź ich status w `MENU → STATUS → [TYPE] → Program`.
3. Wejdź w `MENU → SETUP → [TYPE] → BG Logic`. Zatrzymaj dotychczasowe wpisy projektu przez `STOP`. Wyczyść wiersz starego `BG_STATUS` oraz `BG_BIND`, jeśli występuje. Przy migracji zakończ zadania `PLC_SVC` i `KRSTAT`, jeśli są aktywne. Dopiero po potwierdzeniu zatrzymania wymień cały pakiet projektu. [Instrukcja FANUC, BG Logic](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=651)
4. W `MENU → FILE` wybierz nośnik, otwórz katalog przez `DIR` i wczytaj `LOAD` oba MAIN z ich podprogramami, `BG_PLC`, `BG_GUARD`, `MC_HOME`, `MC_AXIS7` i `MC_VAC4`. Pakiet testowy `TEST/COMM` jest przeznaczony dla izolowanego modelu. Po migracji sprawdź w `SELECT` nazwy oraz odwołania. [Programy i kolekcje](../fanuc-robot/COMMON/collections.json)

## 2. Sprawdź EtherNet/IP i przypisania I/O

1. W `MENU → I/O → [TYPE] → EtherNet/IP` odszukaj adapter na slocie 1. Porównaj assembly `100` konfiguracji, `151` z PLC do robota oraz `101` z robota do PLC. Obie strony używają po 80 bajtów. Wiersz połączenia ma pokazywać `RUNNING`.
2. W `I/O → [TYPE] → Digital → CONFIG` porównaj `DI[121–248]` i `DO[121–184]` na racku 89, slocie 1, od portu 1. Sprawdź też `DI[249]` na porcie 577 i `DO[185]` na porcie 513.
3. W `I/O → [TYPE] → Group → CONFIG` porównaj `GI[1–28]` oraz `GO[1–28]` z ustawieniami v2. Dla każdej grupy sprawdź rack, slot, port początkowy i szerokość. W `I/O → [TYPE] → UOP` zestaw `SYSRDY`, `PROGRUN`, `PAUSED`, `FAULT`, `TPENBL` z `DO[102/103/104/106/108]`. [Mapa ramki](../fanuc-robot/COMM/mapping.csv) · [Kanały strefy i UOP](lista-io-plc-fanuc.md)

## 3. Uruchom dwa wpisy BG

1. Otwórz `MENU → SETUP → [TYPE] → BG Logic`. W pierwszym wierszu wprowadź `BG_PLC`, w drugim `BG_GUARD`. Każdemu ustaw `Normal` i wybierz `RUN`. Sprawdź, czy oba wiersze pokazują `Running`.
2. W `MENU → DATA → [TYPE] → Registers` sprawdź, czy `R[142]` i `R[146]` zmieniają się. W `I/O → Group` sprawdź wersję 2 w `GI[1]` oraz `GO[1]`, a następnie zmieniające się liczniki `GI[2]` i `GO[2]`. W `DATA → Registers` odczytaj `R[126]`. `30` oznacza oczekiwanie na uzgodnienie, `40` stan gotowości. W `I/O → Flag` sprawdź `F[745]` jako potwierdzenie ważnej sesji obu stron.
3. Jeżeli heartbeat stoi, sprawdź oba wiersze BG, adapter i przebieg liczników po obu stronach. Jeżeli liczniki się zmieniają, a `R[126]=30`, sprawdź uzgodnienie HMI, neutralne REQ/ACK oraz potwierdzenia PLC. `R[361]` należy do poprzedniego pakietu. Do diagnostyki skanów nowego pakietu służą `R[142]` i `R[146]`. [Opis BG i źródeł](../fanuc-robot/BG/README.md)

## 4. Potwierdź HOME, źródła i stan chwytaka

1. W `SETUP → Ref Position → G1 → 1 → DETAIL` porównaj `@Pos`, `ENABLE`, tolerancje J1–J6 oraz odebrane punkty HOME obu MAIN i makra. Na uprawnionej próbie pozycjonowania sprawdź, czy przy wejściu w tolerancję i wyjściu zmieniają się `F[425]`, `DO[156]` i HOME w PLC. [Instrukcja FANUC, Reference Position](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=147)
2. Sprawdź źródła AUTO/T1/T2, TPENBL, SYSRDY, E‑STOP diagnostycznego, FAULT oraz symulacji I/O z tabeli BG. Dla każdego MAIN porównaj `STATUS → Program`, `DO[103/104]` i status w PLC podczas CALL, WAIT, pauzy, zakończenia i ABORT. Zweryfikuj, że po zakończeniu poprzedniego MAIN makro nie jest publikowane jako program produkcyjny.
3. Przy pierwszym rozruchu doprowadź urządzenie do potwierdzonego postoju w HOME. Operator fizycznie sprawdza, że chwytak jest pusty. Do zgłoszenia postoju wybierz T1 i włącz Teach Pendant. Naciśnij `SELECT`, ustaw kursor na właściwym MAIN, naciśnij `ENTER` i przejdź do pierwszej linii. Sprawdź, czy `STEP` jest wyłączony. Zgodnie z procedurą stanowiska trzymaj przełącznik zezwalający w położeniu roboczym, przytrzymaj `SHIFT` i naciśnij `FWD`. MAIN kończy się po potwierdzeniu postoju przez BG. Sprawdź `F[405]`, status HOME i `loadKnown` po stronie PLC. Jeżeli zachował się nierozliczony detal albo cykl, uzgodnij stan obu stron według procedury recovery. [Instrukcja FANUC, start w T1](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=432)
4. Na HMI zakończ procedurę uzgodnienia z rzeczywistymi potwierdzeniami stacji, ładunku i cykli. Sprawdź `R[126]=40` oraz `F[745]=ON`. [Obsługa HMI](hmi-instructions.md) · [Recovery FANUC](../fanuc-robot/README.md#właściciel-i-recovery)

## 5. Próby Manual na HMI

1. Potwierdź HOME, ważną sesję, znany stan chwytaka i zamknięte zlecenie. Wybierz na HMI Manual zgodnie z opisem stanowiska. Sprawdź, które urządzenie jest wskazane oraz czy jego stany wejściowe, gotowość i zezwolenie mają sens przed poleceniem.
2. Na odbieranym stanowisku testuj pojedyncze polecenie naraz. Porównaj zmianę wyjścia, fizyczną reakcję i właściwy sygnał zwrotny przed przejściem do następnego urządzenia. Reakcja na Stop i utratę zezwolenia jest częścią odbioru. `MC_AXIS7` i `MC_VAC4` korzystają z odrębnego przekazania chwytaka do TP w obecnym PLC. [Obsługa HMI](hmi-instructions.md) · [Makra FANUC](../fanuc-robot/README.md#makra-chwytaka-pod-user-key)

## 6. Pierwszy Start produkcyjny

1. Po odbiorze geometrii, pneumatyki i zabezpieczeń operator ponownie sprawdza fizycznie pusty chwytak. Naciśnij `SELECT`, wskaż właściwy MAIN, naciśnij `ENTER` i ustaw kursor na pierwszej linii. W odebranym trybie AUTO/LOCAL z wyłączonym TP uruchom program przyciskiem `START` lokalnego pulpitu FANUC. Potwierdź wybraną nazwę i `RUNNING` w `STATUS → Program`, następnie przygotuj zlecenie zgodnie z HMI.
2. Naciśnij fizyczny S5. Po przyjęciu przez PLC zmienia się `startToken`. `R[368]=10` oznacza przedmuch startowy na V509–V513. Czas wynika ze wspólnej nastawy `blowTime` w PLC. Obserwuj pięć żądań `blowReq`, pięć odpowiedzi `blowAck/blowResult` i ich powrót do stanu neutralnego. Przy sprawnych czujnikach i braku próżni `F[449]` przejdzie na ON. Dopiero wtedy MAIN może wykonać pierwszy ruch i wysterować siłowniki.
3. Na postoju sprawdź zachowanie przy braku startu, utracie zezwolenia, odmowie lub braku potwierdzenia z jednego obwodu. Sprawdź `R[372]` i stan żądań. Przywrócenie warunków wymaga nowego fizycznego S5. [Diagnostyka przedmuchu](fanuc-konfiguracja-komunikacji.md#diagnostyka-przedmuchu)
