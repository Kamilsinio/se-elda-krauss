# SE-ELDA-Krauss

Aktualizacja 2026-11-28. Krótkie main FANUC z lokalnym P[1:HOME], paletyzacja czterech par w pięciu wtryskach i blokada procesowa formy z FANUC Space Function. Docelowa cela `krauss-robot-test`. [Integracja strefy i cele odbioru](docs/station-integration.md#strefa-formy-i-wjazd-robota).

[Katalog programów FANUC](ROBOT/README.md) opisuje main, podprogramy etapów, komunikację, BG i znaczenie zasobów. W LS są krótkie wskazówki dla operatora.

Aktualizacja 2026-11-19: **użytkownik potwierdził zbudowanie projektu w Machine Expert V2.3 bez błędów**. Przygotowano konwersję obrazu FANUC 40 WORD ↔ 80 BYTE, wydzielono DUT I/O RAW i poprawiono odtwarzanie zajętości transportu przez wejścia FB. Audyt statyczny i 98 testów offline przeszły poprawnie. [Zapis weryfikacji i zakres potwierdzenia](docs/robot-communication-verification.md#kompilacja-machine-expert--aktualizacja-2026-11-19).

Aktualizacja po review 2026-11-15: poprawiono blokady Manual, końcowe wyjścia, lokalne timeouty, recovery materiału, warunki Apply i signed RFR. Dodano jawne lokalne polityki usterek, testy regresji i CI. [Zmiany, nowe porty i migracja](docs/plc-review-fixes.md). Odbiór sprzętowy nadal niewykonany.

Integracja 2026-11-15: typowany StationController, cienki PRG_Main, adapter GIATV, lokalne recovery, rezerwacje zasobów oraz zdarzeniowy model materiału. Kontekst i HMI mają wersję 4, wire robota pozostaje v2. [Architektura, migracja i dalsze uruchomienie](docs/station-integration.md).

Aktualizacja modułów stacji 2026-11-15: zaimplementowano osiem nowych FB, pełny wykonawca Drain, pojedyncze wydanie ST.3, rozdzielenie V201/V202, alarmy, Manual, parametry i interfejs HMI. [Zakres, kontrakty i granice odbioru](docs/station-plc-implementation.md). Uruchomienie i odbiór urządzeń pozostają otwarte.

Adaptacja stanowiska paletyzacji do wtryskarki Krauss, robota **FANUC M-20iD/25 z R-30iB Mate Plus** oraz rozproszonych I/O **Festo AP**.

PLC Schneider Electric M241 pośredniczy między robotem a wtryskarką: robot i Festo komunikują się z PLC przez EtherNet/IP, a wtryskarka przez elektryczny interfejs EUROMAP 67. Stanowisko obejmuje załadunek, windę, rozładunek, magazyn przekładek i robota. Tryby produkcji na HMI: **Pojemniki** i **Blistry**.

## Stan projektu

**Komunikacja FANUC v2 i jej integracja w źródłach PLC są przygotowane i testowane offline. Konfiguracja urządzeń, import FANUC i uruchomienie pozostają do wykonania.**

Pakiet PLC obejmuje sesję, 227 pól/80 B w każdym kierunku, rejestr N/N+1, zdarzenia, cały chwytak, obszary, IMM, zlecenie/Stop, recovery oraz interfejs HMI v4. Opis symboli, importu, retencji i nieuzbrojonych bindingów: [implementacja PLC v2](docs/plc-robot-implementation.md). Pełne opróżnianie wykonuje FB_StationDrain przez wspólny scheduler zasobów i wykonawców transportu. Zmienione sekwencery odbierają zapisane zadania, a BOX utrzymuje nieruchomą windę podczas napełniania.

Źródła PLC i archiwalne programy FANUC są odziedziczoną bazą poprzedniego stanowiska. Dokumentacja opisuje uzgodnione zachowanie docelowe i wskazuje braki sprzętowe; nie potwierdza gotowości obecnego programu do pracy na nowej maszynie. W etapie dokumentacyjnym nie zmieniono plików ST, LS, VA ani DG. Następnie uporządkowano źródła PLC w `Modules/` i wydzielono typy do `DUTs/`, bez zmiany logiki sterowania.

Aktualizacja 2026-11-15: przygotowano [kontrakt komunikacji PLC–robot](docs/robot-plc-contract.md), pełną migrację symboliczną dostępnych I/O oraz analizę modernizacji obu programów. Dodano [pakiet komunikacji FANUC](ROBOT/COMM/README.md): 17 źródeł komunikacji LIVE, propozycję mapy 80 bajtów na kierunek oraz odizolowany pakiet TEST. [Program tacek i BG](ROBOT/TRAY/README.md) obejmuje częściowe odkładanie, próbki, odrzuty i Stop N+1. Punkty nie są nauczone, powiązania natywne BG są nieuzupełnione; ruch jest zablokowany. [Program BOX](ROBOT/BOX/README.md) obsługuje trzy sekcje, warstwy i przekładki. [COMMON](ROBOT/COMMON/README.md) zawiera opisy zasobów; BG pilnuje jednego aktywnego main. Logiczna strona PLC v2 jest przygotowana offline; konfiguracja urządzeń i projektu natywnego pozostaje do wykonania; [raport weryfikacji](docs/robot-communication-verification.md) rozróżnia wykonany przegląd od niewykonanych prób.

## Dokumentacja

| Dokument | Przeznaczenie |
|---|---|
| [Instrukcja dla człowieka](human-instructions.md) | Kolejność prac i przygotowanie integracji |
| [Ekrany i elementy HMI](docs/hmi-instructions.md) | 20 paneli Vijeo, typy obiektów, tryby działania, zmienne PLC, diagnostyka i próby odbiorcze |
| [Wykaz symboli do importu](docs/hmi-vijeo-symbols.txt) | Symbole i prawa zapisu w konfiguracji PLC/Vijeo |
| [Instrukcja dla agenta](AGENTS.md) | Zasady pracy, granice zapisów, architektura i konwencje programowania |
| [Założenia projektowe](docs/project-assumptions.md) | Uzgodniony proces, zlecenia, tryby, stacje, alarmy i HMI |
| [Interfejsy i mapowanie](docs/interfaces.md) | Podział I/O, kontrakty PLC–robot–Festo–wtryskarka oraz migracja oznaczeń |
| [Plan implementacji i odbioru](docs/implementation-plan.md) | Etapy, macierz wymagań, scenariusze testów i rejestr braków |
| [Kontrakt PLC–robot v2](docs/robot-plc-contract.md) | Żądania urządzeń, ACK zdarzeń, synchronizacja, Stop i EUROMAP; katalog JSON i migracja CSV |
| [Pakiet komunikacji FANUC](ROBOT/COMM/README.md) | Źródła LS, mapa 80 B/kierunek, API R/F, konfiguracja i granice testów |
| [Program BOX](ROBOT/BOX/README.md) | Kuwety/box, trzy sekcje, warstwy, przekładki i recovery |
| [COMMON](ROBOT/COMMON/README.md) | Opisy zmiennych, właściciel, komendy operatora i inicjalizacja |
| [Program tacek i BG](ROBOT/TRAY/README.md) | Źródła, parametry, punkty do nauczenia, recovery i warunki uruchomienia |
| [Modernizacja FANUC](docs/robot-modernization.md) | Programy główne i etapy, komentarze, zgodność instrukcji i zasoby |
| [Analiza materiałów współdzielonych](docs/workspace-analysis.md) | Pneumatyka, EUROMAP, kanały potwierdzeń, backupy, rozbieżności i parametr liczby detali |
| [Robot i kontroler — tabliczki](docs/robot-hardware.md) | Potwierdzone modele, typy, numery seryjne, daty, masy i zasilanie; odczyt 2026-11-14 |
| [Materiały źródłowe](docs/sources/README.md) | Dokumenty klienta, pochodzenie, rewizje, kopie i sumy kontrolne |

## Struktura

- `GVLs/` — obecne deklaracje I/O, robota i HMI.
- `Modules/` — każdy FB urządzenia lub sekwencer ma własny katalog z plikiem `FB_*.st` i podkatalogiem `DUTs/` (jeden typ danych na plik ST); programy `PRG_*.st` pozostają bezpośrednio w `Modules/`.
- `ROBOT/COMM/` — nowe źródła komunikacji FANUC, mapa i interfejs aplikacji. Archiwalne dwa main i eksporty danych użytkownik przeniósł do `../Robot M20iD/old/ROBOT` (tylko odczyt).
- `ROBOT/TRAY/`, `ROBOT/BOX/`, `ROBOT/COMMON/`, `ROBOT/BG/` — dwa main, podprogramy etapów, kolekcje SELECT, słownik zasobów i monitorowanie. Punkty i powiązania natywne wymagają zatwierdzenia.
- `ROBOT/TEST/` — izolowany test komunikacji, niedopuszczony do wspólnego importu z LIVE/produkcją.
- `tools/` — generatory komunikacji/produkcji, audyt kontraktu i testy offline rzeczywistych instrukcji LS.
- `agents/` — odsyłacze do aktualnych instrukcji oraz odziedziczony materiał Control_ATV.
- `docs/` — dokumentacja adaptacji.
- `irrelevant/` — materiał wyłączony z pracy agenta.

## Praca nad adaptacją

Najpierw zapoznaj się z założeniami, następnie wybierz etap z planu implementacji i sprawdź zależne wpisy GAP. Parametry sprzętowe wymagają potwierdzenia przed przypisaniem adresów lub uruchomieniem urządzeń.

Wszystkie zapisy, także tymczasowe, muszą pozostawać wewnątrz `se-elda-krauss`. Poprzednie repozytorium i zewnętrzne materiały wejściowe służą tylko do odczytu.

Zewnętrzne projekty PLC/HMI, fizyczny backup FANUC i przykład EDS są dostępne i zarejestrowane w analizie źródeł; nie zostały skopiowane do repozytorium ani zatwierdzone jako kompletne środowisko budowania. Odbiór urządzeń obejmuje weryfikację na FANUC i próby na stanowisku. Stan kompilacji PLC jest zapisany w raporcie weryfikacji.
