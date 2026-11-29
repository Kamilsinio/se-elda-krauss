# Weryfikacja modułów stacji

Wersję badanych źródeł identyfikuje [manifest SHA-256](station-source-manifest.json). Polecenie: `C:/Users/KamilPelczar/.local/bin/python3.15.exe -B tools/check_plc_release.py` z katalogu se-elda-krauss. Testy nie łączą się z urządzeniami.

## Poprawka importu BG — 2026-11-29

Loader zgłosił ASBN-092 na fizycznym wierszu 129 pliku `BG_GUARD.LS` i wierszu 144 pliku `BG_STATUS.LS`. W obu miejscach `UALM[1]` było akcją jednoliniowego IF Mixed Logic. Generator emituje osobne UALM za warunkowym skokiem do przodu. W modelu sprawdzono oba watchdogi, zachowanie na granicy timeout i blokadę ruchu także przy pominięciu zgłoszenia alarmu. Dwa poprawione LS są w `Exports/Krauss_BG_2026-11-29` celi `krauss-robot-test`. Potwierdzenie importu poprawionej wersji na kontrolerze pozostaje otwarte. [FANUC B-83284EN/10, §§4.19 i 9.12.2](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf).

## Poprawka importu BOX — 2026-11-29

Loader wskazał ASBN-092 w `BX_DROP.LS` w wierszu 208 oraz ASBN-040 w `BX_FULL.LS` w wierszu 477. Generator obejmuje teraz całe wyrażenia X/Y dla sekcji P1–P3 i Z dla obu ruchów przekładki nawiasem przypisania Mixed Logic. Przeszły 24 scenariusze BOX i 7 testów czytelności oraz struktury. Dwa poprawione LS są w `Exports/Krauss_BX_2026-11-29` celi `krauss-robot-test`. Potwierdzenie importu poprawionej wersji pozostaje otwarte. [FANUC B-83284EN/10, §4.19](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf).

## Czytelność na Teach Pendancie — 2026-11-28

W 48 programach LIVE liczba wierszy komentarzy spadła z 25 029 do 90. Każdy main ma 12 komentarzy. Porównanie wszystkich 66 LS z wariantami TEST potwierdziło identyczne instrukcje, atrybuty i dane pozycji po pominięciu komentarzy i numerów wierszy. Pełny zestaw ponownie przeszedł 13/13 kontroli i 222 testy. Aktualny pakiet do importu znajduje się w `Exports/Krauss_LS_2026-11-28_zwiezle` celi `krauss-robot-test`. [Katalog programów i słowniki](../ROBOT/README.md).

## Space Function, TRAY i podprogramy FANUC — 2026-11-28

Aktualny zestaw `tools/check_plc_release.py` przeszedł **13/13 kontroli i 222 testy**. Obejmuje 47 testów PLC–robot, 40 testów stacji, 41 testów integracji, 21 regresji PLC, 27 testów TRAY, 24 BOX, 16 komunikacji i 6 czytelności. Sprawdzono źródła obu generatorów, zgodność v2/80 B i manifest. Scenariusze wykonują logikę ST i LS z modelami urządzeń, w tym 20 kolejnych par, Stop N/N+1, późny odrzut, utratę potwierdzenia strefy, ponowny Start i osobne pozwolenie na wjazd.

Pakiet 48 źródeł LIVE LS i dwa manifesty umieszczono w `Exports/Krauss_LS_2026-11-28` celi `krauss-robot-test`. Import TP, kolekcje SELECT, nauczone punkty, konfiguracja Space Function i próby ruchowe są do odbioru w ROBOGUIDE. Źródła pozostawiają niewiązane wejście zgody, aplikacyjne zatwierdzenia i dane uczenia w stanie blokującym produkcję.

Próba uruchomienia kompilacji kopii `plc_soft.project` przez LogicBuilderShell V2.3 została zatrzymana przez błąd usługi licencyjnej przed otwarciem projektu. Kompilacja natywna i próby na rzeczywistym stanowisku pozostają do weryfikacji. [Powiązania i kryteria odbioru](station-integration.md#strefa-formy-i-wjazd-robota).

## Wcześniejsza weryfikacja z 2026-11-15

| Rodzaj kontroli | Wynik / dowód |
|---|---|
| Generator PLC --check | PASS; layout v2, 227 pól/80 B bez zmian |
| Generatory FANUC --check | PASS; źródła COMM/TRAY/BOX/BG zgodne z generatorami |
| Audyt kontraktu i migracji | PASS |
| Audyt symboli, pól i wywołań PLC | PASS; obejmuje wszystkie typowane porty, Controller, adapter i PRG_Main |
| Dotychczasowe testy ST i wspólne ST–LS | PASS, 40 testów |
| Testy modułów stacji | PASS, 32 testy |
| Regresje integracji całego kontrolera | PASS, 22 testy, w tym scenariusze ST–LS obu produkcji |
| FANUC COMM/TRAY/BOX/czytelność | PASS, 16+21+24+4 = 65 testów |
| Regresje po review PLC | PASS, 20 testów; obejmują końcowe wyjścia, Reset, recovery, Apply i signed RFR |
| Cały zestaw | **13/13 kontroli, 179 testów zachowania/czytelności** |
| git diff --check | PASS |
| Kompilacja Machine Expert, biblioteki i konfiguracja M241 | NIE WYKONANO |
| Import/natywne wykonanie FANUC | NIE WYKONANO |
| Fizyczne EIP/Festo/ATV320/EUROMAP, ekrany i komunikacja Vijeo | NIE WYKONANO |
| FAT/SAT i funkcje bezpieczeństwa | NIE WYKONANO |

Test opróżniania sprawdza 128 kombinacji P1–P7 dla każdej produkcji, czyli 256 podprzypadków w jednym teście. Wykonuje rzeczywiste OrderManager, StationDrain, StationTransport i StationMaterial; przejazd/odbiór są syntetyczne. Osobne scenariusze wykonują ST.1 i ST.3, w tym B304 stale 0/1, pojedyncze wydanie i ostrzeżenia bez wtórnej eskalacji.

Dodatkowo sprawdzono Stop/Start/Manual i ostatni odbiór, brak wznowienia po restarcie, utratę ważności, zachowanie ładunku między czujnikami oraz commit zarejestrowany podczas ruchu. Testy Manual obejmują niezależne watchdogi, zmianę strony, konflikty i wymóg ponownego naciśnięcia. Testy HMI obejmują zamrożony payload, wynik semantyczny, duplikaty i atomowość parametrów. Wykonywany jest też PRG_Main z niepowiązanymi I/O, z jawnym fixture GIATV; nie jest to kompilacja biblioteki Schneider ani model fizyki napędu.

Regresja obejmuje HOME jako warunek Start, bez odbierania pozwolenia na dokończenie operacji, gdy robot wyjeżdża z HOME. Końcowe cewki i wywołanie napędu są rozstrzygane po aktualnej agregacji alarmów. Krytyczna reakcja na fizycznych urządzeniach nadal wymaga potwierdzonej macierzy i prób.

Otwarte GAP i warunki uruchomienia opisuje [implementacja stacji](station-plc-implementation.md). PASS offline nie zamyka sprzętowych AT ani nie zatwierdza reakcji pneumatyki przy zaniku zasilania.


Nowa symulacja `plc_station_cosim.StationCell` wykonuje rzeczywisty FB_StationController, urządzenia i MAIN_TRAY/MAIN_BOX przez kodek 80 B. Mechanika, czujniki i statusy native są jawnie syntetyczne. Nie wpisuje potwierdzeń wykonania do kontekstu PLC. Wykonano dwa pełne stosy dla każdej produkcji, w tym warstwy/przekładki BOX; po dwa wtryski N/N+1 zakończone po Stop; Drain z fizycznymi wykonawcami, pauzą, świeżym Start i końcowym odbiorem; zakończenie zlecenia przed pierwszą produkcją; Manual i lokalne uzgodnienie.

Regresje odtwarzają siedem usterek: komendę ruchu stopera po timeout, znikające HOME wyłączonego cylindra, zgubione zwolnienie Manual, zgubione żądanie dolnego transportera, błędny powrót zajętej windy, timeout STOPPING uznany za postój oraz recovery zależne od logicznego owner. Dodatkowo sprawdzono atomowe zdarzenia materiałowe i duplikaty, stary wynik operacji, zachowanie monotonicznych ID, rozdzielenie taśmy i B304, niezatwierdzony adapter, bieżącą blokadę krytyczną, powrót I/O i pomiaru napędu bez wznowienia oraz indywidualny watchdog i stronę ręcznego EUROMAP.

Nie potwierdzono czasów skanu, opóźnień sieci, bezwładności rzeczywistej osi/taśm ani reakcji sprzętu. Parametry i verified w fixture są danymi próby. [Integracja i migracja v4](station-integration.md) opisuje pozostałe kroki odbioru.

## Poprawki po review — 2026-11-15

Dodano tools/check_plc_review.py do zestawu wydania. Testy wykonują rzeczywiste ST i StationController z syntetycznymi urządzeniami oraz LS. Obejmują końcowe cewki po timeout, brak wznowienia od Reset, konflikty Manual na granicy skanów, odebranie kierunku, błędne polityki, zgodność applied, recovery po odrzuconym zdarzeniu, Apply przy ruchu chwytaka, alarmy odmowy i signed RFR. [Kontrakty i migracja](plc-review-fixes.md). Odbiór natywny, fizyczny i FAT/SAT pozostają NIE WYKONANO.

Wynik końcowy po poprawkach: **13/13 kontroli, 179 testów zachowania/czytelności — PASS**. Sprawdzono także składnię zmienionych modułów testowych, manifest 284 plików i git diff --check. Zestaw uruchomiono lokalnie; workflow GitHub Actions przygotowano, ale nie wykonano go na GitHub w tym zadaniu.
