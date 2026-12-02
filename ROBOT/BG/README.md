# Logiki BG i powiązania statusów kontrolera

Stan: źródła przygotowane offline, z odczytem HOME do odbioru na V9.40. **Nieuzupełnione powiązania native w bindings.json blokują pracę.** Nie zastępować ich stałymi TRUE ani ogólnym sygnałem pracy PLC_SVC.

## Programy uruchamiane jako BG Logic

| Program | Lokalizacja | Odpowiedzialność |
|---|---|---|
| BG_PLC | [komunikacja LIVE](../COMM/BG_PLC.LS) | heartbeat PLC/robot, watchdog partnera i serwisu, aktualność BG_STATUS/BG_GUARD |
| BG_STATUS | [BG_STATUS.LS](BG_STATUS.LS) | natywne statusy, arbiter NONE/BOX/TRAY, rzeczywiste HOME, program i zwolnienie obszarów |
| BG_GUARD | [BG_GUARD.LS](BG_GUARD.LS) | dopuszczenie produkcji i zatrzask krytycznego przerwania |

Rejestrować dokładnie te trzy programy. BG_BIND jest inicjalizatorem powiązań wywoływanym jawnie, a nie czwartym BG. PLC_SVC jest osobnym zwykłym zadaniem TP. BG nie uruchamiają produkcji, nie wykonują ruchów, nie mają CALL/WAIT i nie sterują cewkami.

BG_PLC jest jedynym writerem heartbeat GO. PLC_TX zapisuje pozostałe DO/GO. BG_STATUS i BG_GUARD operują lokalnym interfejsem R/F; PLC jest właścicielem rzeczywistych wyjść chwytaka i EUROMAP.

BG_STATUS oraz BG_GUARD zapisują własne znaczniki $FAST_CLOCK. W LIVE używają dwóch rejestrów, które w odizolowanym TEST służą jako mockClock/testResult; aliasy są jawne w [manifeście tacek](../TRAY/resources.json). Pakietów nie łączyć. Cofnięcie zegara lub nieaktualny skan odbiera ważność. Jednostkę zegara i timeouty należy zmierzyć na V9.40.

## Uzupełnienie bindings.json

Dla każdego pola podać udokumentowany odczyt kontrolera lub wyrażenie boolowskie, potwierdzone na fizycznej wersji. Generator dopuszcza źródła systemowe i wskazane wewnętrzne I/O; odrzuca samą stałą bez źródła. Nie zapisuje zmiennych systemowych ani przypisań I/O.

| Pole | Wymagane znaczenie |
|---|---|
| autoMode/t1Mode/t2Mode | rzeczywiste położenie selektora; sprawdzić wzajemną wyłączność |
| tpEnabled | rzeczywisty stan włączenia pendanta |
| systemReady | gotowość kontrolera, niezależna od gotowości procesu |
| estopActive | zbiorczy diagnostyczny E-STOP; nie zastępuje funkcji bezpieczeństwa |
| fault | faktyczny alarm kontrolera |
| inputSimulated/outputSimulated | stan symulowania wejść/wyjść; blokuje odbiór produkcyjny |
| home | aktualna, włączona i nauczona Reference Position grupy 1 |
| programs.tray.running/paused | osobne źródła zadania MAIN_TRAY, również podczas CALL/WAIT/PAUSE/ABORT |
| programs.box.running/paused | osobne źródła zadania MAIN_BOX; niezależne od TRAY i PLC_SVC |
| space_entry_di | numer zweryfikowanego standardowego DI z PLC poza zakresem DI121–248. ON oznacza pozwolenie wejścia po pełnym otwarciu i odebraniu KF202 |

`BG_STATUS` zapisuje `F[425:W_HOME]` z pól `$REFPOS1[1].$ENABLED` i `$REFPOS1[1].$ATPERCH`. Na docelowej rewizji FANUC potwierdź import Mixed Logic i zmianę `F[425]` po wejściu w tolerancję oraz wyjściu poza nią. Publikacja HOME do PLC wymaga ważności `F[403]`. `PLC_TX` zapisuje `DO[156]` na podstawie przygotowanej ramki v2.

Dla statusów zadań nie używać ogólnego „program działa”, jeżeli może oznaczać PLC_SVC. Trzeba sprawdzić oddzielnie MAIN_TRAY i MAIN_BOX podczas pracy, WAIT, PAUSE, ABORT i po zakończeniu. Jeśli natywny odczyt nie jest dostępny w potwierdzonej formie, pozostawić pole nieuzupełnione; odbiór ruchu pozostaje zablokowany.

Po zmianie bindings.json odtworzyć źródła i przeprowadzić import właściwy dla V9.40. BG_BIND wymaga 10 sygnałów wspólnych, dwóch par stanów main i zgody `space_entry_di`. `bindingsVerified` potwierdza wykonanie prób. Wyjście zajęcia strefy jest własnością Space Function i trafia do PLC. `space_entry_di` jest osobnym wejściem zezwolenia na ruch do formy.

## Reakcje i ograniczenia

[Właściciel i recovery](../README.md#właściciel-i-recovery) opisuje właściciela R331 i procedurę inicjalizacji/zmiany trybu. Właściciela zapisuje wyłącznie BG_STATUS. Po przyznaniu main i jego etapy korzystają z prywatnych banków. Oba natywnie aktywne/paused main lub oba żądania powodują konflikt, blokadę appArm/productionPermit i konieczność jawnego uzgodnienia.

BG_GUARD sprawdza sesję, aktualność BG, tryb i status kontrolera, wybrany program, zlecenie, ważność używanych obwodów, ładunek i potwierdzenia siłowników oraz dostęp do zajętych obszarów. Celowe zwalnianie grupy jest odróżnione od utraty pozostałych niesionych detali.

Przy przerwaniu blokuje appArm/productionPermit, zatrzaskuje recovery i unieważnia aktualną pewność ładunku. Zachowuje maskę i kontekst do uzgodnienia. Nie zrzuca próżni przez reset rejestrów ani nie wystawia bezpośrednich poleceń cewek.

UALM[1] jest osobną instrukcją zgłoszenia procesu. Warunki alarmu sterują skokami wyłącznie do przodu. Loader V9.40 zgłaszał ASBN-092, gdy UALM znajdowało się w jednoliniowym IF Mixed Logic. Przed alarmApproved trzeba potwierdzić na kontrolerze reakcję MAIN_TRAY i MAIN_BOX podczas ruchu i WAIT oraz sposób ponownego dopuszczenia. Potwierdzić także alarm zaniku adaptera i zachowanie po zatrzymaniu PLC_SVC, BG_PLC i każdego BG. Do tego czasu alarmApproved/motionApproved są OFF.

recoveryApproved umożliwia operatorowi skasowanie alarmu i przeprowadzenie uzgodnienia bez ponawiania zgłoszenia w każdej próbie resetu; nie kasuje blokady procesu ani nie daje komendy ruchu. Do wznowienia potrzebne są spójny kontekst, gotowa sesja oraz nowy fizyczny Start.

Zwolnienie obszaru jest ważne także po zwykłym Stop, nawet bez newOperationPermit/finishPermit. Potwierdzenie z drogi programu jest unieważniane przy zmianie trybu, nieznanej pozycji lub przerwaniu; po zakończeniu programu nie dowodzi miejsca robota po ręcznym jogu. HOME, clear i granted są sygnałami procesowymi, nie safety.

## Odbiór przed ruchem

Sprawdzić dostępność R1–400, F do 759 i PR do 115 przed potwierdzeniem `capacityVerified`. Sprawdzić zasoby R/F/PR i kolizje z makrami/BG, wykonać import LS oraz zatwierdzić składnię na V9.40P/80. Domyślny tryb skanowania BG to Normal. Czasy skanu i obciążenie wymagają pomiaru. BG mogą wracać po zasileniu zgodnie z ustawieniem kontrolera, a produkcja wymaga jawnej inicjalizacji i uzgodnienia.

Źródła odniesienia: dostarczony HandlingTool 8.30, PDF 908–909 i 973–976, oraz manual zmiennych Rev.G, PDF 690–694. Są starszym odniesieniem; nie potwierdzają działania wszystkich źródeł na V9.40. Lokalizacje i rewizje zawiera [rejestr materiałów](../../docs/sources/README.md). Import oraz fizyczne próby opisane powyżej pozostają NIEWYKONANE.
