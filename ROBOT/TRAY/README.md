# Program tacek / Blistrów — FANUC

Stan: **źródła przygotowane i sprawdzone offline; brak importu V9.40 i odbioru stanowiska**. Program dotyczy M-20iD/25 z R-30iB Mate Plus. Źródła BOX są w [osobnym pakiecie](../BOX/README.md); PLC i fizyczny robot nie zostały przeprogramowane.

Punktem wejścia jest [MAIN_TRAY.LS](MAIN_TRAY.LS). Zawiera nastawy paletyzacji, punkt HOME i wywołania etapów. Podprogramy są dostępne w kolekcji TACKI w SELECT. Kroki pozostają jawne dla diagnostyki i recovery. [resources.json](resources.json) opisuje nastawy, stan i odpowiedzialność za pamięć, a [points.csv](points.csv) punkty wymagające nauczenia. Zmiany w źródłach wprowadzać przez generator tools/build_fanuc_tray.py.

## Zachowanie cyklu

1. Operator wybiera i uruchamia program na FANUC. Po sprawdzeniu konfiguracji program czeka na nowy startToken PLC, pochodzący z przyjętego fizycznego Startu. Zastany token nie uruchamia ani nie wznawia pracy.
2. Robot pobiera pustą tackę po przyznaniu dostępu do źródła. Szukanie odbywa się krokami z ograniczeniem zejścia i liczby prób. Nie używa ciągłego SKIP po opóźnionym sygnale PLC.
3. Po przyznaniu dostępu do windy odkłada tackę i rozlicza blisterPicked/blisterPlaced. Przedmuch wykonuje PLC; robot czeka na wynik, pełne ACK=0 i zanik potwierdzonej próżni.
4. Dla przydzielonego wtrysku zapamiętuje cycleId, batchCount i przeznaczenie. Na podejściu żąda pełnego otwarcia formy. Przed wejściem wymaga potwierdzenia otwartej formy, wyłączonego zezwolenia na zamknięcie i aktualnej zgody na wjazd z dedykowanego wejścia FANUC. Po wyjściu z formy zwalnia żądanie otwarcia i wysyła immPickupCompleted.
5. Odkłada cztery pary pojedynczo. Dojeżdża nad cel z siłownikami w położeniu przejazdu, przełącza wyłącznie siłownik przypisany do pary, czeka na potwierdzenie i opuszcza detal. Zwalnia tylko próżnię tej pary. Po zwolnieniu i pełnym REQ/ACK dla productsPlaced(count=2) zwiększa licznik pozycji i zmniejsza pozostałą ilość. Podnosi się pionowo nad ten sam cel i potwierdza powrót siłownika przed wyjazdem.
6. Pełna tacka daje blisterFinished, pełny stos stackFinished. Te zdarzenia nie doliczają ponownie sztuk. Po stosie robot czeka na nowy stackId PLC.
7. Próbki obejmują cały następny przypisany komplet; odrzuty mają pierwszeństwo i jadą tą samą drogą do miejsca próbek. Są rozliczane osobno, bez zapełniania pozycji tacki. Nie ma drugiego równocześnie przyjętego żądania próbek.

Zwykły Stop kończy rozpoczęte operacje, również rzeczywiście rozpoczęty N+1. Nie czeka na formę cyklu, który nie ruszył. Nie wysyła fałszywego blisterFinished dla niepełnej tacki. W stanie 710 zachowuje częściową tackę i wymaga nowego Startu do normalnego wznowienia. Późno zgłoszona rozpoczęta operacja nadal jest kończona przy finishPermit.

Koniec zlecenia kończy operacje robota; opróżnianie całej stacji realizuje PLC. Zamknięcie zlecenia unieważnia możliwość ponownego użycia starego kontekstu. Sekcja NEW wymaga zamkniętego zlecenia i jawnego potwierdzenia pustego stanowiska. Otwartych zleceń nie zeruje się tą procedurą.

## Parametry operatora i profil chwytaka

R1–26 to obszar nastaw do zastosowania. R13/R14 są wycofane z użycia. Program pracuje z zatwierdzoną kopią aktywną opisaną w resources.json.

W sekcji RECEPTURA w MAIN_TRAY są wartości dla staging. Załadować je jawnie przez F485 na pustym postoju, następnie użyć APPLY. Zatwierdzone wartości można utrwalić w pliku `ROBOT/TRAY/recipe.json` z kompletem kluczy z sekcji staging manifestu. Generator przenosi je wtedy do MAIN po każdym odtworzeniu LS.

| Nastawa | Rejestry edytowane | Znaczenie |
|---|---|---|
| mask1…mask5 | R1–5 | Bity 0…4 odpowiadają obwodom próżni 1…5 |
| qty1…qty5 | R6–10 | Dwie sztuki w każdej z czterech par. R10 ma wartość zero |
| pairCylinderMap | R11 | Cztery cyfry 2–5 w kolejności par 1–4. Cyfra wskazuje końcówkę V502–V505 i może wystąpić raz |
| productClearance | R12 | Dodatnie podniesienie w Z, w mm, od każdego celu pary. Zatwierdzić dla tacki i próbek |
| trayHeight/traysPerStack | R15/R16 | Wysokość tacki i liczba tacek w stosie; krok szukania nie przekracza wysokości tacki |
| searchStep/searchLimit/maxAttempts | R17–19 | Krok, maksymalne zejście i liczba kroków szukania |
| speed/timeout | R20/R21 | Wspólny limit 1…100: procent dla J, mm/s dla L; timeout w surowych tickach zegara |
| tool/frame | R22/R23 | Zatwierdzone numery UTOOL/UFRAME istniejące na kontrolerze |
| cylFold/cylStraight | R24/R25 | Zakodowane cele siłowników w drogach tacki/odkładania i IMM |
| trayMask | R26 | Obwody pobierania pustej tacki; niezależne od grup detali |

W kodach położenia bity 0–4 oznaczają HOME V501–V505, a 5–9 WORK V501–V505. Każdy siłownik musi mieć dokładnie jeden cel dla przejazdu i jeden dla pobrania. V501 ma przeciwny cel w tych dwóch fazach. Przy odłożeniu siłownik pary przechodzi na pozycję przeciwną do położenia przejazdu. Nastawy muszą odpowiadać potwierdzonej funkcji zaworów i krańcówek. Symulacja zakłada profil z czterema niezależnymi siłownikami F‑2844. Przed dopuszczeniem profilu zatwierdzić rzeczywiste narzędzie i przypisanie obwodów. F‑2680 ze schematu grupuje siłowniki.

Każda para ma własny obwód, a tacka piąty. Piąta grupa detali ma ilość i maskę równą zero. Robot przyjmuje wyłącznie partię z ośmioma detalami. Pojedynczą tackę wypełnia pięć dobrych wtrysków. Po czterech odłożonych parach każdego wtrysku pozycja wskazuje początek następnego zestawu. Po dwudziestej parze i wyjeździe robot wysyła jedno blisterFinished.

Sekcja APPLY wymaga zamkniętego zlecenia, ważnej sesji i statusów, HOME, znanego pustego chwytaka, rozliczonych wtrysków, braku przygotowanej tacki i jawnego stationIdleConfirmed. Edycja nastaw podczas pracy nie zmienia kopii aktywnej. Nie edytować aktywnych rejestrów ani kontekstu przez HMI lub pendant poza opisaną procedurą recovery.

Wszystkie nastawy inicjalizują się zerami i blokują uruchomienie. Wartości z testów są syntetyczne. Czasów, prędkości i geometrii nie traktować jako zatwierdzonych nastaw maszyny.

## Punkty do nauczenia i blokada ruchów

TRAY wymaga dostępności PR96–115 i pozostałych pozycji z manifestu. Współrzędne uczyć dla zatwierdzonego UF/UT w celi krauss-robot-test.

- P[1:HOME] w MAIN_TRAY, zgodny z zatwierdzoną Reference Position.
- PR2–7: dojazd do źródła, początek i dolna granica szukania, podniesienie oraz wyjazd.
- PR8–11 i PR35: wjazd, podejście, odłożenie tacki, podniesienie i wyjazd z windy.
- PR12–17: dojazd, oczekiwanie, wejście, pobranie, wycofanie i opuszczenie formy. PR12 i PR13 wraz z dojazdem leżą poza strefą.
- PR23: przejazd nad obszarem produktów. PR24–27: cele czterech par w miejscu próbek i odrzutów.
- PR29–31: pamięć robocza podejścia, szukania i odłożenia. PR32–34: drogi próbek oraz dojścia do HOME.
- PR96–99: niebieska kolumna od dołu do góry. PR100–103: czerwona kolumna od dołu do góry. PR104–107: pomarańczowa kolumna od dołu do góry. PR108–111: zielona kolumna od dołu do góry. PR112–115: żółty rząd od prawej do lewej, z nauczoną orientacją dla górnego rzędu.

Cele par PR24–27 i PR96–115 zapisać jako pozycje kartezjańskie we wspólnym zatwierdzonym UF/UT. Oś Z ramy musi odpowiadać pionowemu podniesieniu obu rodzajów odkładania. Szukanie zakłada zejście po Z zatwierdzonego UFRAME, z dolną granicą w PR5. Sprawdzić drogi dojścia z tacką i detalami, mastering, payload, TCP, kinematykę i kolizje.

Każdy ruch poprzedza sekcja SAFE i sprawdzenie flagi taught danego punktu. motionApproved, profileApproved, alarmApproved i bindingsVerified są domyślnie OFF. Nie ustawiać ich zbiorczo do testu na rzeczywistym robocie. Nauka przez ręczne pozycjonowanie nie jest odbiorem sekwencji AUTO; wykonywanie programu produkcyjnego wymaga aktualnego AUTO, wyłączonego TP i właściwych pozwoleń.

## Inicjalizacja, zwykłe wznowienie i recovery

Nie wykonywać żadnego INIT przy niesionym ładunku lub nierozliczonych zdarzeniach. INIT zeruje pamięć; recovery zachowuje kontekst.

Przy pierwszym przygotowaniu pustego stanowiska zweryfikować R1–400, flagi w tym F301–320 dla par, PR do 115, pamięć programów, natywne powiązania, dedykowaną zgodę na wjazd i trzy BG. Wykonać wspólną inicjalizację pustej stacji przy obu zakończonych main. Potem ręcznie uruchomić MAIN_TRAY przy zamkniętym zleceniu. BG przyznaje TRAY=2. Prywatne INIT, NEW, APPLY i RECOVERY wymagają wybranego właściciela. Przed NEW i APPLY zakończyć świeżą obustronną synchronizację do recovery.

Po przyznaniu wykonać jawne sekcja NEW (newApproved), zastosować nastawy przez sekcja APPLY przy stationIdleConfirmed i zatwierdzić profil, punkty oraz reakcję alarmu. Otworzyć zlecenie dopiero po gotowości sesji. Wymagany jest nowy fizyczny Start PLC. BOOT nie uzbraja i nie przyjmuje zastanego startToken. Nie konfigurować automatycznego startu main ani UOP START.

INIT zeruje tylko prywatny bank tacek, przy zamkniętym zleceniu i potwierdzonym pustym postoju wybranego, nieuzbrojonego main. Bindingi, natywne statusy i właściciel należą teraz do COMMON; stare F9–11/F47–58 nie są źródłami statusów; F47/F48 służą teraz do APPLY/EXIT. Zmiana wymaga spójnego importu wszystkich aktualnych pakietów.

Zwykły Stop pozostawia main w stanie 710. Nie wykonywać INIT ani sekcji NEW; kolejny fizyczny Start wznawia zachowany kontekst.

Po ABORT, utracie sesji, krytycznej blokadzie lub ręcznym przemieszczeniu:

- Sprawdzić rzeczywisty ładunek, maskę obwodów, pozostałą ilość, grupę, tackę, stos i rejestr wtrysków PLC. Maska jest zachowana; przy utracie pewności loadKnown jest unieważniane.
- Stan 900 sam nie ponawia ruchów ani zdarzeń. Pole resumeState i step wskazują miejsce przerwania.
- Niepewne odłożenie/ACK uzgodnić z PLC. Dopiero na tej podstawie operator koryguje kontekst i potwierdza contextChecked (F4). Nie uznawać utraty podciśnienia za dowód policzonego odłożenia.
- Powrócić ręcznie uzgodnioną drogą do rzeczywistego HOME. Wygasić stare REQ/ACK po obu stronach i zakończyć synchronizację do RECOVERY.
- Ustawić recoveryApproved (F3), usunąć przyczynę i skasować alarm. Ta flaga pozwala przeprowadzić uzgodnienie bez ciągłego ponawiania UALM; nadal nie daje pozwolenia ruchu.
- sekcja RECOVERY sprawdza HOME/AUTO, stan kanałów, pozostałą ilość i maskę. Po całkowicie rozliczonej partii usuwa jej przypisanie, aby nie pobrać jej drugi raz. Nie generuje zaległych zdarzeń. MAIN obsługuje ją w stanie 900 po obu potwierdzeniach operatora.
- Po przyjętym recovery ruch nadal jest zablokowany do nowego fizycznego Startu. Nie wznawiać starej instrukcji ruchowej z nieuzgodnionej pozycji.

Jeżeli przerwano pobieranie pustej tacki, najpierw ręcznie uzgodnić jej odłożenie i stan zdarzeń PLC; program nie podejmuje od nowa szukania z tacką w chwytaku. Przy pełnej tacce (slot równy pojemności) recovery jest blokowane kodem 1408 do ręcznego uzgodnienia końcowych zdarzeń i korekty kontekstu z PLC. Nie przesuwać indeksów na podstawie domysłu.

Sekcja EXIT zgłasza zwolnienie właściciela. BG przyjmuje je ze stanu 710, 720 lub 900 przy zamkniętym zleceniu, HOME, rozliczonych wtryskach/kanałach, remaining=0, braku partii, znanym pustym chwytaku oraz stationIdleConfirmed. Main kończy się po przyjęciu zwolnienia. Przed BOX trzeba zakończyć również natywne zadanie TRAY, w tym PAUSE. Pełna procedura i konflikt obu main: [COMMON](../COMMON/README.md).

## Diagnostyka i sprawdzenia

| Stan | Znaczenie |
|---|---|
| 10 | oczekiwanie / przypisanie partii |
| 200–295 | pobranie i odłożenie pustej tacki |
| 300–380 | pobranie z formy i ACK |
| 400–490 | częściowe odkładanie oraz rozliczenie grup |
| 500–620 | pełna tacka / stos / oczekiwanie na nowy stos |
| 700/710 | dojście do HOME / postój |
| 720 | zlecenie zamknięte w HOME, oczekiwanie na lokalne NEW i stationIdleConfirmed |
| 900 | uzgodnienie stanu |

1001 oznacza nastawy. 1100–1102 oznaczają dopuszczenie ruchu, punkt/granicę szukania lub nieznany stan. 1201 dotyczy przedmuchu, 1301–1303 przypisania partii, 1401–1409 recovery, 1501–1502 szukania i zastanej próżni, a 1601 niespójnego indeksu, siłownika lub braku zatwierdzonego celu pary. 1700+stan oznacza timeout, 1800 błąd BG i 1900 niespójność sekwencji.

Czekanie na dostęp do źródła/windy i nowy stos nie jest automatycznie eskalowane do krytycznego timeoutu ostrzeżeń stacji PLC. Czynności chwytaka, formy i ACK mają osobne kody miejsca oraz konfigurowany limit. Fizyczną klasyfikację i reakcje zatwierdza odbiór alarmów.

~~~powershell
python -B tools/build_fanuc_comm.py --check
python -B tools/build_fanuc_tray.py --check
python -B tools/check_robot_contract.py
python -B tools/check_fanuc_comm.py
python -B tools/check_fanuc_tray.py
python -B tools/check_fanuc_box.py
python -B tools/check_fanuc_readability.py
~~~

Testy wykonują wygenerowane LS z modelem wejść, PLC/Festo i ruchu. Obejmują dwie całe tacki, kolejność wszystkich 20 celów, cztery pary każdego wtrysku, zgodę na wejście do formy, potwierdzenia siłowników, wyjazd i niepewny ACK. Próby fizycznego IO, kinematyki, reakcji alarmów i odbiór stanowiska wymagają rzeczywistego sprzętu.
