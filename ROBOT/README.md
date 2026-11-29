# Programy FANUC stanowiska Krauss

Na Teach Pendancie operator korzysta z `SELECT → TYPE → Collections → PRODUKCJA`. Wybiera `MAIN_TRAY` dla tacek albo `MAIN_BOX` dla pojemników. Program główny prowadzi cykl, używa lokalnego punktu `P[1:HOME]` i wywołuje podprogram właściwego etapu. Robot wykonuje ruchy i wysyła żądania. PLC zarządza wtryskarką, windą, transportem i pneumatyką chwytaka.

Źródła są przeznaczone do uruchomienia w celi `krauss-robot-test`. Do odbioru ruchu potrzebne są potwierdzone punkty, narzędzie, powiązania natywne i fizyczne I/O. [Przygotowanie dwóch main](COMMON/README.md) · [Kolekcje SELECT](COMMON/collections.json) · [Integracja strefy formy](../docs/station-integration.md#strefa-formy-i-wjazd-robota)

## Produkcja i podprogramy etapów

| Program | Przebieg produkcji |
|---|---|
| [MAIN_TRAY](TRAY/MAIN_TRAY.LS) | Pobranie pustej tacki, pobranie wtrysku, odłożenie czterech par i rozliczenie. Pięć dobrych wtrysków wypełnia tackę. Próbki i odrzuty trafiają poza tackę. |
| [MAIN_BOX](BOX/MAIN_BOX.LS) | Oczekiwanie na pojemnik, pobranie wtrysku, odkładanie w sekcjach i warstwach oraz rozliczenie. Cała partia trafia do jednej sekcji. Przekładka rozdziela kolejne warstwy. |

Podprogramy etapów wymagają wywołania z właściwego main, aktywnego zadania i przyznanego właściciela `R331`. Wywołuje je main, który po każdym etapie aktualizuje stan i wybiera kolejny krok.

| TRAY | BOX | Odpowiedzialność |
|---|---|---|
| `TR_INIT` | `BX_INIT` | Inicjalizuje prywatną pamięć wybranego programu na pustym, uzgodnionym postoju. |
| `TR_APPLY` | `BX_APPLY` | Sprawdza recepturę i zatwierdza ją do cyklu, gdy stacja spełnia warunki postoju. |
| `TR_EXIT` | `BX_EXIT` | Zgłasza zakończenie wyboru. Zwolnienie właściciela zatwierdza `BG_STATUS`. |
| `TR_CHECK` | `BX_CHECK` | Sprawdza pozwolenia, zlecenie i świeży Start. Przygotowuje krok do wykonania. |
| `TR_READY` | `BX_READY` | Czeka na gotowy nośnik lub przydzielenie partii. Zachowuje identyfikatory wtrysku i ładunku. |
| `TR_PACK` | `BX_PACK` | TRAY pobiera i odkłada pustą tackę. BOX czeka na pojemnik podany przez PLC i zapamiętuje jego `stackId`. |
| `TR_IMM` | `BX_IMM` | Obsługuje podejście, zgodę na wjazd, chwytak i wyrzutnik. Po wyjeździe rozlicza `immPickupCompleted`. |
| `TR_DROP` | `BX_DROP` | Odkłada produkty, próbki i odrzuty. Sprawdza zwolnienie grupy i pełne REQ/ACK przed zmianą licznika. |
| `TR_FULL` | `BX_FULL` | TRAY rozlicza tackę i stos. BOX rozlicza warstwę, obsługuje przekładkę oraz zakończenie pojemnika. |
| `TR_STOP` | `BX_STOP` | Obsługuje postój, zamknięcie zlecenia i uzgodnienie kontekstu po przerwaniu. Powrót do lokalnego HOME wykonuje main. |
| `TR_REPORT` | `BX_REPORT` | Publikuje numer kroku i diagnostykę oraz pilnuje limitu czasu oczekiwania. |
| `TR_BADSTATE` | `BX_BADSTATE` | Zgłasza nieznany krok i kieruje sekwencję do uzgodnienia stanu. |
| `TR_GUARD` | `BX_GUARD` | Sprawdza pozwolenia przed ruchem HOME wykonywanym przez main. |

Szczegółowe opisy przebiegu, nastaw, punktów i kodów są w dokumentacji odpowiedniego trybu. [TRAY](TRAY/README.md) · [BOX](BOX/README.md)

## Komunikacja z PLC

Serwis uruchomiony przez `PLC_LIVE` cyklicznie wykonuje `PLC_SCAN`. Skan odczytuje obraz wejść, nadzoruje sesję, sprawdza żądania i publikuje wyjścia. Programy produkcji korzystają z rejestrów i flag interfejsu. Po wysłaniu żądania do PLC robot czeka na potwierdzenie wymagane do kolejnego ruchu.

| Program | Odpowiedzialność |
|---|---|
| `PLC_INIT` | Inicjalizuje lokalne dane komunikacji przy zatrzymanych zadaniach i rozliczonej stacji. |
| `PLC_LIVE` | Jawnie uruchamia zadanie `PLC_SVC` po przygotowaniu konfiguracji. |
| `PLC_SVC` | Wykonuje pętlę serwisu komunikacji i obsługuje jego zatrzymanie. |
| `PLC_SCAN` | Wywołuje kolejno odczyt wejść, obsługę sesji, walidację żądań i zapis wyjść. |
| `PLC_RX` | Odczytuje wejścia EtherNet/IP do wspólnego obrazu danych z PLC. |
| `PLC_TX` | Publikuje zwalidowane DO i GO kontraktu. Publikacja heartbeat należy do `BG_PLC`. |
| `PLC_LINK` | Sprawdza ważność łącza i wersję kontraktu. Prowadzi wymianę synchronizacji. |
| `PLC_LOST` | Przy utracie sesji odbiera uzbrojenie i ważność żądań. Zachowuje dane potrzebne do uzgodnienia ładunku i zdarzeń. |
| `PLC_REC` | Przyjmuje lokalne potwierdzenie uzgodnienia komunikacji po zsynchronizowaniu obu stron. |
| `PLC_CMD` | Zbiera i sprawdza żądania aplikacji. Wywołuje programy domenowe poniżej. |
| `PLC_AREA` | Obsługuje procesowe żądania i zwolnienia obszarów stacji. |
| `PLC_CYL` | Sprawdza żądane pozycje siłowników i przygotowuje je do wysłania do PLC. |
| `PLC_VAC` | Przygotowuje żądania podciśnienia dla poszczególnych obwodów. |
| `PLC_IMM` | Przygotowuje żądania do wtryskarki, w tym otwarcie, zamknięcie i ruch wyrzutnika. |
| `PLC_EVT` | Prowadzi kanały REQ/ACK zdarzeń procesu i przedmuchów. Zamraża dane zdarzenia do końca wymiany. |
| `PLC_SMPL` | Obsługuje odpowiedź robota na żądanie pobrania próbek. |

Rozliczenie odłożonych detali przekazuje identyfikator cyklu, identyfikator ładunku i liczbę sztuk. Pełna wymiana to `REQ=1 → ACK=1 → REQ=0 → ACK=0`. Po niepewnym odłożeniu lub przerwaniu wymiany porównuje się fizyczny ładunek z rozliczeniem PLC przed wznowieniem. Przed wejściem do formy robot wymaga potwierdzenia otwarcia, braku zastosowanej zgody na zamknięcie oraz dedykowanego DI zgody na wjazd. PLC ustala wolną strefę na podstawie wyjścia Space Function. [Instrukcja komunikacji](COMM/README.md) · [Kontrakt PLC–robot](../docs/robot-plc-contract.md)

## Nadzór w tle

| Program | Uruchomienie | Odpowiedzialność |
|---|---|---|
| `BG_BIND` | Jawnie przy uruchomieniu | Inicjalizuje źródła natywne na podstawie `bindings.json`. |
| `BG_PLC` | BG Logic | Publikuje heartbeat. Nadzoruje partnera, serwis i aktualność skanów pozostałych BG. |
| `BG_STATUS` | BG Logic | Czyta statusy natywne, potwierdza HOME i przydziela właściciela zapisując `R331`. |
| `BG_GUARD` | BG Logic | Nadzoruje warunki dopuszczenia produkcji. Zatrzaskuje stan wymagający uzgodnienia po krytycznym przerwaniu. |

Zwykły Stop pozwala dokończyć rozpoczęte operacje i zachowuje kontekst. Po utracie sesji, ABORT lub błędzie krytycznym obowiązuje uzgodnienie rzeczywistego ładunku i zdarzeń, powrót do HOME, synchronizacja oraz nowy Start. [Konfiguracja BG](BG/README.md) · [Komendy operatora](COMMON/README.md#komendy-operatora-wewnątrz-main)

## Gdzie szukać opisów

| Potrzeba | Źródło |
|---|---|
| Znaczenie rejestru, flagi lub punktu produkcji | [Słownik CSV](COMMON/descriptions.csv) · [Słownik JSON](COMMON/descriptions.json) |
| Znaczenie zmiennej komunikacji, jednostki, maski i wartości | [Słownik CSV COMM](COMM/descriptions.csv) · [Słownik JSON COMM](COMM/descriptions.json) |
| Kierunek i dokładna pozycja sygnału EtherNet/IP | [Mapa COMM](COMM/mapping.csv) · [Katalog sygnałów](../docs/robot-plc-signals.json) |
| Nastawy, banki pamięci i numery kroku | [TRAY](TRAY/resources.json) · [BOX](BOX/resources.json) · [Wspólne zasoby](COMMON/resources.json) |
| Punkt do nauczenia i jego zatwierdzenie | [Punkty TRAY](TRAY/points.csv) · [Punkty BOX](BOX/points.csv) |

W LS pozostają krótkie wskazówki potrzebne przy czytaniu programu na pendancie. Słowniki zawierają pełne opisy i można je przeszukiwać po adresie `R[n]`, `F[n]`, `PR[n]`, `DI[n]`, `DO[n]`, `GI[n]` albo `GO[n]`. Zmiany w kodzie i opisach prowadzi się w generatorach.

| Element LS | Znaczenie |
|---|---|
| `P[1]`, `PR[n]` | `P[1]` jest punktem HOME lokalnym dla main. `PR[n]` to rejestr pozycji kontrolera. |
| `AR[1]` | Argument wywołania podprogramu, używany do sprawdzenia trybu właściciela. |
| `UTOOL_NUM`, `UFRAME_NUM` | Wybór zatwierdzonego narzędzia i układu odniesienia dla ruchu. |
| `LPOS`, `LPOS-LPOS` | Bieżąca pozycja kartezjańska. Jej odjęcie od siebie inicjalizuje zerowe przesunięcie robocze z właściwą reprezentacją. |
| `$FAST_CLOCK` | Zegar kontrolera używany do znaczników i limitów czasu. Jednostkę i zachowanie po zawinięciu potwierdza się na docelowej wersji. |
| `UALM[1]` | Alarm procesu zatrzaskiwany przy utracie pozwolenia. Reakcję kontrolera na zgłoszenie sprawdza się podczas odbioru. |
