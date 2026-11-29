# Zasoby wspólne i obsługa dwóch main

Źródła offline. [MAIN_TRAY](../TRAY/MAIN_TRAY.LS) i [MAIN_BOX](../BOX/MAIN_BOX.LS) zawierają nastawy, lokalny HOME i przebieg operatora. [Katalog programów FANUC](../README.md) opisuje odpowiedzialność wszystkich programów produkcji, komunikacji i nadzoru.

## Co otrzymuje robot

- MAIN_TRAY wywołuje etapy `TR_*` dla pustej tacki, IMM, odkładania, próbek, stosu, postoju i uzgodnienia stanu.
- MAIN_BOX wywołuje etapy `BX_*` dla pojemnika, IMM, sekcji P1–P3, warstw, przekładek, próbek i postoju.
- PLC_*: komunikacja i walidacja logicznych żądań do PLC.
- BG_PLC, BG_STATUS, BG_GUARD: niezależne monitorowanie. BG_BIND sprawdza komplet powiązań natywnych.

Zaimportować main razem z odpowiadającymi im podprogramami etapów. Każdy etap wymaga argumentu `CALL`, właściciela R331 i natywnego statusu wykonywania właściwego main. Wybór samego etapu nie wykonuje ruchu ani zapisu I/O. W stanie PAUSE wybór produkcji pozostaje przypisany do nadrzędnego main. Po ABORT wymagane jest uzgodnienie stanu.

## SELECT i punkt HOME

Utworzyć kolekcje typu `CO` według [manifestu](collections.json). `SELECT → TYPE → Collections → PRODUKCJA` pokazuje oba main. `TACKI`, `POJEMNIKI`, `WSPOLNE` i `DIAGNOSTYKA` grupują programy używane w uruchomieniu. Odtworzenie z backupu sprawdza się po wczytaniu programów członkowskich i zapisanych kolekcji `.TP`.

Punkt `P[1:HOME]` jest lokalny w każdym main. Przy starcie z potwierdzonego HOME pierwszy dojazd wykonuje się po uzbrojeniu i odebraniu pozwolenia na komendy. Powrót prowadzi przez osobno uczony punkt wejściowy, a jego ostatni ruch używa lokalnego `P[1]`. Nauczony punkt musi odpowiadać natywnej Reference Position.

Jeżeli kompilator wymaga współrzędnych przy imporcie, w kopii uruchomieniowej utworzyć i nauczyć lokalny `P[1]` dla właściwego modelu i Reference Position, następnie wyeksportować LS. Do `ROBOT/TRAY/home.pos` i `ROBOT/BOX/home.pos` przenieść odrębny, osiowy rekord `P[1]` wyłącznie z odpowiedniej sekcji `/POS`. Uruchomić generator i ponownie sprawdzić komplet LS. Rekord podlega odbiorowi, a przypisane flagi zatwierdzenia są niezależne od obecności danych w pliku. Bez rekordu `/POS` pozostaje pusty.

## Komentarze i zmienne

LS zawierają krótkie komentarze potrzebne przy czytaniu przebiegu na Teach Pendancie. Pełne opisy zasobów znajdują się w słownikach. Adres zasobu z pendanta można wyszukać w CSV lub JSON.

Słownik obejmuje znaczenie ON/OFF, kierunek sygnałów, jednostki, maski i wartości kodów. Przykładowo S w nazwie nastawy oznacza staging do edycji, A aktywną kopię po APPLY; T/B oznacza odpowiednio TRAY/BOX. Rx to snapshot z PLC, Cmd lokalne żądanie/status, Tx zwalidowany bufor wyjścia, ACK zamrożone dane zdarzenia. M występuje wyłącznie w izolowanym TEST i oznacza wejście modelowe.

[descriptions.csv](descriptions.csv) i [descriptions.json](descriptions.json) obejmują produkcję i nadzór BG. Osobne eksporty ma [komunikacja LIVE](../COMM/descriptions.csv) i [TEST](../TEST/COMM/descriptions.csv). Słownik powstaje z `tools/fanuc_meanings.csv`, katalogu sygnałów v2 i definicji punktów w `tools/fanuc_descriptions.py`. Generator wymaga opisów również dla operandów bez osobnego komentarza w LS. Komentarze LS są po polsku bez znaków diakrytycznych.

Eksport CSV służy też do porównania z natywnymi tabelami FANUC. Poprawność wyświetlania na V9.40 należy sprawdzić na kontrolerze.

## Jeden właściciel

R331 zapisuje wyłącznie BG_STATUS: 0 brak, 1 MAIN_BOX, 2 MAIN_TRAY. Lokalnie uruchomiony main zgłasza żądanie; przed przyznaniem wyboru nie wydaje komend procesu.

Przyznanie wymaga zamkniętego zlecenia, zweryfikowanych native i zasobów, HOME, znanego pustego chwytaka, rozliczonych wtrysków i bezczynnych REQ/ACK. Tylko jeden natywny main może być aktywny/paused i zgłaszać wybór. Oba aktywne zadania lub oba żądania zatrzaskują konflikt. PLC expectedProgram i praca PLC_SVC nie zastępują identyfikacji main.

Po rozliczonym zakończeniu zlecenia w HOME oba programy przechodzą do kroku 720 z zachowaną sesją PLC. Operator potwierdza pusty postój przez stationIdleConfirmed i wybiera NEW. Po przyjęciu NEW panel udostępnia otwarcie kolejnego zlecenia, a wznowienie produkcji wymaga nowego fizycznego Startu.

Sekcja EXIT zgłasza zwolnienie. BG przyjmuje je w stanie 710, 720 lub 900, przy zamkniętym zleceniu, HOME, stationIdleConfirmed, znanym pustym chwytaku, braku partii, remaining=0 oraz rozliczonych kanałach/wtryskach. Main kończy pętlę po zwolnieniu. Przed drugim main trzeba zakończyć stare zadanie, także PAUSE. Konflikt wymaga jawnej wspólnej inicjalizacji przy obu zakończonych zadaniach i pustej uzgodnionej stacji.

Nie ma mailboxu ani kopiowania danych między bankami produkcyjnymi. Każdy main używa bezpośrednio własnych nastaw i kontekstu oraz interfejsu COMM.

## Komendy operatora wewnątrz main

| Komenda / potwierdzenie | TRAY | BOX |
|---|---|---|
| INIT: jawne wyzerowanie prywatnych danych | F1 | F101 |
| NEW: nowy pusty kontekst | F2 | F102 |
| RECOVERY: zgoda na uzgodnienie | F3 | F103 |
| Sprawdzono kontekst z PLC | F4 | F104 |
| Potwierdzony pusty postój stacji | F5 | F105 |
| Wczytanie receptury z main do staging | F485 | F486 |
| APPLY: jednorazowe zastosowanie staging | F47 | F151 |
| EXIT: jednorazowe zwolnienie wyboru | F48 | F152 |

To lokalne komendy, bez nowych pól w protokole PLC. INIT działa w wybranym, nieuzbrojonym main przy pustym postoju potwierdzonym przez operatora i BG; nie zeruje native, drugiego banku ani właściciela. Zatwierdzenia profilu, trajektorii i punktów po INIT są wyłączone. INIT nie zostanie przyjęty przy zachowanej przypisanej partii lub remaining większym od zera; najpierw trzeba uzgodnić jej rozliczenie. NEW i RECOVERY obsługuje sekcja stanu 900. APPLY/EXIT są konsumowane po próbie wykonania. Nie ustawiać potwierdzeń z wyprzedzeniem ani zbiorczo.

Sekcja `RECEPTURA` w każdym main zawiera wartości staging. F485 lub F486 kopiuje je wyłącznie przy zamkniętym zleceniu, ważnej sesji i potwierdzonym pustym postoju. Po wczytaniu ponownie zlecić APPLY. Początkowe wartości `0` czekają na odbiór nastaw i nie są ładowane przy starcie. Uzgodnione wartości można zapisać w `ROBOT/TRAY/recipe.json` lub `ROBOT/BOX/recipe.json` jako mapę wszystkich kluczy `staging` z odpowiedniego manifestu. Generator umieszcza je w sekcji programu głównego.

## Zasoby i pierwsze przygotowanie

| Bank | Rezerwacja |
|---|---|
| R1–200 | Dotychczasowe COMM/TRAY, numery bez zmian |
| R201–330 | BOX: staging R201–241, aktywne R242–282, kontekst R283–307 |
| R331–360 | Wspólny wybór main; R332–349 po usunięciu mailboxu nieużywane |
| R361–400 | Rezerwa |
| F1–98 / F101–300 | Prywatne TRAY / BOX; nowe APPLY/EXIT w F47/F48 i F151/F152 |
| F301–320 | Potwierdzenia uczenia 20 celów par TRAY |
| F401–480 | Native i wspólne blokady |
| F481–486 | Potwierdzenia etapu, ruchu startowego HOME i wczytania receptury obu main |
| F501–759 | COMM |
| PR2–40 / PR41–95 / PR96–115 | TRAY / BOX / cele poszczególnych par TRAY |

1. Zachować backup. Sprawdzić pojemność co najmniej R400, PR115 i wymagany zakres flag z manifestu oraz pamięć programów, model i geometrie celi `krauss-robot-test`.
2. Przy zakończonych main, zatrzymanym serwisie i BG zaimportować spójny pakiet. Z poprzedniego pakietu usunąć wyłącznie programy wskazane w [migracji nazw](../program-migration.csv). TEST jest oddzielną alternatywą, nigdy dodatkiem do LIVE.
3. Wykonać PLC_INIT LIVE przy pustej stacji. Uzupełnić powiązania native i zweryfikowane standardowe DI zgody na wejście z PLC. Odtworzyć LS i zweryfikować BG_BIND, bindingsVerified oraz capacityVerified.
4. Uruchomić trzy BG, skonfigurować komunikację i lokalnie PLC_LIVE. Przy obu zakończonych main, zamkniętym zleceniu, HOME i wygaszonych kanałach potwierdzić wspólne emptyConfirmed/initApproved. BG ustala NONE i znany pusty chwytak.
5. Ręcznie uruchomić wybrany main. Po przyznaniu wyboru wykonać ewentualny prywatny INIT z potwierdzeniem pustego postoju. Wejście BOOT wymaga uzgodnienia; zakończyć świeżą obustronną synchronizację do recovery.
6. Przy rzeczywiście pustej stacji potwierdzić NEW w main, następnie APPLY po edycji staging i stationIdleConfirmed. Oddzielnie odebrać profil, punkty, trajektorie i reakcję alarmu. Znaczenie flag podają słowniki i manifesty.
7. Dopiero po gotowej sesji otworzyć właściwe zlecenie i przyjąć nowy fizyczny Start PLC. Nie używać UOP do wyboru/startu main.

Zwykły Stop zachowuje kontekst i nie wymaga INIT/NEW. Po krytycznym przerwaniu obowiązuje uzgodnienie ładunku oraz trwałych skutków z PLC, HOME, synchronizacja, jawne recovery i świeży Start. Import, wykonanie BG, alarmy, geometria i FAT/SAT pozostają NIEWYKONANE.
