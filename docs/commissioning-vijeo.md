# Commissioning Vijeo 6.3 po przeglądzie PLC

**Krauss · HMIG2U_HMIDT351 · KEB1 · 18.12.2026**

Użyj kompletu z jednej wersji. [Projekt PLC po poprawkach](../outputs/plc-manual-frame-ack/plc_krauss_manual_ack.project) i [eksport symboli](../outputs/plc-manual-frame-ack/plc_krauss_manual_ack.KEB1.Application.xml) współpracują z [akcjami do wklejenia](../outputs/vijeo-fix/akcje.html) oraz [mapą wskazań](../outputs/vijeo-fix/wskazania.csv). **Kopia zachowuje osadzone HMI z projektu roboczego użytkownika.** Aktualizuj akcje zgodnie z wykazem i wykonaj Validate oraz Build Target. Dla projektu v2 już uruchomionego na stanowisku wystarczy [aktualizacja Manual](../outputs/plc-manual-frame-ack/INSTRUKCJA-HMI.md).

## 1. Przygotowanie

1. Zachowaj kopię PLC i HMI oraz retencji. Zmiany dotyczą działającej konfiguracji `_SoM.KEB1.Application.`. Zachowaj driver i adresy. W kopii Vijeo odśwież zmienne z eksportu Machine Expert. W **Variables → Import Variables From SoMachine…** sprawdź nazwy, typy i powiązania. [Wykaz 1808 pól](hmi-vijeo-symbols.md) rozróżnia ich role. `diManualFrame` jest zapisywalny, `diManualReply` i `diManualFrameAck` tylko do odczytu. Wszystkie mają typ DINT.
2. Otwórz lokalnie [akcje](../outputs/vijeo-fix/akcje.html). Pierwsza pozycja wyświetla wszystkie lokalne zmienne Internal DINT. Utwórz brakujące, każda zaczyna od 0, bez retencji. Udostępnij zmienną systemową `_CurPanelID`. Usuń nieużywane `ManualGroup` i `ManualBase` dopiero po sprawdzeniu odwołań.
3. Pozostaw jeden oryginalny **Heartbeat**, Periodic 1 s, Word Add 1 dla `GVL_HMI.hmiV2.link.uiHmiHeartbeat`. Zastąp wszystkie pięć skryptów ze starej próby HOME, czyli On Open, `Manual_100ms` i trzy zdarzenia C01. Wybierz na liście „Akcje globalne”. Skonfiguruj każdą dokładnie raz jako **Periodic 0.1 s**, HMI Runtime. Użyj Validate dla każdego skryptu.
4. Przy każdym przycisku zastąp akcje When Touch, While Touch (0,1 s) i When Release. Puste pole oznacza usunięcie poprzednich akcji zdarzenia. Usuń wcześniejsze zapisy bitowe, w szczególności Momentary ON i Toggle. Pozostaw nawigację Panel → Change Panel. `Manual_100ms` jest jedynym nadawcą ramki i numeru aktywnego panelu.
5. [Mapa wskazań CSV](../outputs/vijeo-fix/wskazania.csv) zawiera identyfikatory obiektów, zmienne docelowe i warunki wyświetlania. Wymagaj aktualnego heartbeat i dobrej jakości wszystkich użytych tagów. Przy nieważnym kanale pokaż „Brak danych” i ukryj stan. Widoczność komendy jest niezależna od potwierdzenia położenia. Pozostaw pola rewizji i pięć czasów chwytaka tylko do odczytu. Na 122 pokazuj Hz z jedną cyfrą po przecinku.

## 2. Wspólna akcja Manual

Ramka DINT zawiera numer 1…255 w bitach 23…30, grupę w bitach 20…22 i kod w bitach 0…19. Po 255 następuje 1. PLC dopuszcza jeden kanał, przytrzymanie wymaga kolejnej próbki. Neutralna próbka może przeskoczyć do 127 numerów w przód. Po wygaśnięciu nadzoru synchronizacja wymaga nowej neutralnej próbki. Obowiązuje osobny nadzór przytrzymania i heartbeat. Nie odświeżaj komendy bez nowego zdarzenia While Touch.

19.12.2026 w PLC zaobserwowano cofnięcie numeru próbki z 12 do 7 (`advance=250`), mimo poprawnego kodu i niewygasłych watchdogów. `Manual_100ms` czeka na dokładne echo bieżącej próbki w `diManualFrameAck` przed publikacją kolejnego numeru. Zwolnienie aktywnego przycisku może natychmiast wysłać próbkę neutralną. Po braku echa przez pięć cykli aktywny gest jest anulowany, a próbka neutralna może być ponowiona z tym samym numerem. Potwierdzenie odbioru jest niezależne od zaakceptowania komendy przez PLC. Nadzór PLC pozostaje 500 ms. Odbierz rzeczywisty czas transmisji i odświeżania tych zmiennych na docelowym HMI.

Zwolnienie tego samego przycisku z aktualnymi danymi przełącza nadawcę na świeżą ramkę neutralną w najbliższym cyklu. **Nigdy nie zeruj całego DINT w When Release.** Anulowanie po błędzie, zmianie panelu lub konflikcie przerywa ważność. Po konflikcie trzeba zwolnić wszystkie przyciski. Zmierz w runtime czas od puszczenia do odbioru przez PLC i sprawdź go z wymaganiami urządzeń. Utrata jakości może uniemożliwić zapis zera. W PLC pozostaje niezależny watchdog.

Wynik grupy 7 pokaż w polu `ManualResult`. Kod 1 oznacza przyjęcie, 30 blokadę, 50 błąd rewizji lub zakresu. Przy `ManualWait > 0` pokaż oczekiwanie. Wartość −1 oznacza brak potwierdzenia, także gdy dotyk był krótszy od odstępu publikacji i nie wysłano polecenia. Nie ponawiaj automatycznie. Sprawdź stan procesu. PLC koduje odpowiedź jako `licznik * 65536 + numer_pierwszej_próbki * 256 + wynik`. Stary `uiSetupResult` nie identyfikuje gestu. Dla ruchu pokazuj faktyczną zgodę, `sManualReason`, osobno komendę i potwierdzenie.

## 3. Mapa przycisków

[66 kodów gestów](../tools/vijeo_controls.csv) zawiera również cztery gesty przełączania zezwoleń 201. O tym, które mają czynne akcje, decyduje [generator](../tools/build_vijeo.py). Wybierz panel i obiekt w [wykazie skryptów](../outputs/vijeo-fix/akcje.html).

| Ekran | Wiązania i ograniczenia |
|---|---|
| 1 i 3 | HOME C01 Manual, C04 Reset alarmów, pod C04 nowy przycisk `ResetStanu` (Wymuś uzgodnienie stanu). Alarmy C03 Reset, baza 20 i kod 22. ACK alarmów pozostaje oddzielny. Globalny Reset wymaga potwierdzonego postoju wraz z robotem. |
| 2 | C05 Pauza, C06 Wznów. Usuń bezpośrednie wiązania `xReq` (w tym Toggle/Momentary ON) obu przycisków. Wstaw skrypty When Touch i akcje globalne `Manual_pause`, `Manual_resume` oraz aktualny `Manual_Session`. |
| 111 | C05 oznacza HOME pary V103/V104. Usuń wcześniejszy zapis Auto. |
| 112 | Kierunki osi uwzględniają B201/B204, blokady krańcowe i ważny OL. KF601 ma osobną transakcję. Potwierdzenie trybu serwisowego nie daje zgody ruchu. |
| 113 | C11 pozostaje bez akcji do potwierdzenia drugiego kierunku taśmy. |
| 114 | Podgląd. |
| 201 | C02 KF202, C01 KF203, C04 KF205, C05 KF206. Zastąp stare operacje trzema skryptami gestu. Każdy świeży nacisk przełącza zezwolenie PLC (zwolnienie nie kasuje go). Pokaż stan komendy i valid. Wyrzutniki tylko przy KF103. Zezwolenia zamknięcia i wyrzutnika są rozłączne. PLC kasuje zezwolenia po wyjściu z ekranu, utracie warunków lub przejściu w Auto. Operator steruje ruchem na wtryskarce. |
| 115 | Osobne komendy próżni i przedmuchu. Przedmuchy pozostaw niedostępne dla operatora do zatwierdzenia reakcji po zwolnieniu i utracie zgody. PLC dodatkowo sprawdza konfigurację, ważność i politykę zaniku. |
| 121–124 | Najpierw Wczytaj, następnie edycja i Zastosuj na tym samym panelu. Nowe Wczytaj po przerwie, przełączeniu ekranu lub zastosowaniu. Na 123 C09 oznacza Wczytaj ST.3, C02 Zastosuj ST.3. Usuń C03 ze wszystkich czterech ekranów. |
| 125 | C09 Wczytaj, C02 Zastosuj. Usuń C03. Zmiana liczby detali wymaga zamkniętego zlecenia. |

Zastosuj ST.1–4 wymaga ważnego zestawu bazowego, zakresów, zgodnej rewizji, potwierdzonego postoju i braku trwającej operacji. Wyjątkiem od zakazu zapisu przy uzgodnieniu jest pierwsze przygotowanie z rewizją 0, bez zlecenia, przy niepotwierdzonej retencji i spełnionych warunkach PLC. Zatwierdzenie Proposal zachowuje przyjęte nastawy i ich rewizje. Po zapisie porównaj odczyt aktywny i numer rewizji.

## 4. Funkcje wymagające sesji

Dodaj na HOME przycisk **ARM** z akcją When Touch z wykazu. Użyj świadomie po ustaleniu aktualnego stanu. `Manual_Session` przy inicjalizacji sprawdza zmianę heartbeat PLC, wersję 4 oraz jakość. Wycofuje własne żądania i ARM, czeka na zanik ACK. Po restarcie i przerwie wymaga nowego ARM. Pozostałe kanały muszą zostać zwolnione przez ich nadawców. PLC wymaga neutralności wszystkich kanałów.

| Panel i obiekt | Transakcja |
|---|---|
| 1 / Commutateur03 | `robotDisable` |
| 1 / Commutateur09 | `modeAuto` |
| 112 / Commutateur13 | `elevatorMaintenanceToggle` |
| 125 / Commutateur09 | `station5ParamReload` |
| 125 / Commutateur02 | `station5ParamApply` |
| 1 / ResetStanu | `station1ResetState` po potwierdzeniu, wspólne uzgodnienie |
| 2 / Commutateur05 | `pause` |
| 2 / Commutateur06 | `resume` |

19.12.2026 przy próbie ARM stwierdzono jednocześnie `cmd.pause.xReq=TRUE` i `cmd.resume.xReq=TRUE` z zerowymi identyfikatorami. PLC odrzucił żądania (uiReason=10) i utrzymywał ACK. Przy zatrzymanym stanowisku wycofaj oba żądania zapisem FALSE i sprawdź samoczynne skasowanie ACK przez PLC przed ARM. Zaktualizowany `Manual_Session` wycofuje te dwa kanały podczas inicjalizacji i po utracie sesji, a nowe akcje przesyłają identyfikator sesji i żądania oraz zamykają transakcję po ACK.

### Wymuś uzgodnienie stanu na HOME

Na panelu 1 (HOME) dodaj jeden Switch `ResetStanu` z etykietą „Wymuś uzgodnienie stanu”, bezpośrednio pod `Commutateur04` (Reset alarmów). W projekcie referencyjnym C04 kończy się na y=249, dlatego można zacząć od położenia x=650, y=260 i wymiarów 145 × 40 px, sprawdzając układ sąsiednich obiektów. Ustaw skrypt When Touch z wykazu.

Na tym samym panelu dodaj tekst „Wymusić uzgodnienie całego stanowiska?” oraz dwa przyciski **Potwierdź** (`PotwierdzReset`) i **Anuluj** (`AnulujReset`). Ustaw widoczność tych trzech obiektów na warunek `ComConfirmPanel = 1`. Zastosuj skrypty When Touch z panelu 1. Pozostałe zdarzenia pozostaw puste. Potwierdzenie jest ważne do 10 s i wygasa po zmianie panelu lub utracie sesji.

Utwórz Internal DINT `ComConfirmPanel` i `ComConfirmTicks` (wartość początkowa 0, bez retencji), jeżeli jeszcze ich nie ma. Użyj aktualnych `Manual_100ms` i `Manual_Session` oraz jednej okresowej akcji `Manual_station1ResetState`. Usuń ewentualne dawne akcje `Manual_station2ResetState` … `Manual_station5ResetState`. Na panelach 121–125 usuń przyciski C03 oraz dodane wcześniej lokalne obiekty potwierdzenia. Pozostałe skrypty zachowaj.

Przycisk wykorzystuje istniejący kanał `station1ResetState`. PLC przetwarza wszystkie pięć dotychczasowych resetów tak samo, więc jeden kanał wystarcza do wymuszenia uzgodnienia całego stanowiska. Wymaga uzbrojonej sesji, Manual i potwierdzonego postoju. Ładunki, liczniki i zobowiązania pozostają w PLC. Po przyjęciu przejdź do uzgodnienia. `Manual_Session` nadal wycofuje ewentualne stare żądania pozostałych resetów podczas inicjalizacji sesji.

Pokaż `ComReady`, stan sesji, `ComTx`, `ComResult` i `ComReason`. Po zapisie identyfikatorów skrypt czeka na ich odczyt, potem wystawia REQ. ACK musi zawierać te same ID. Wynik 1 oznacza przyjęcie, 2 odmowę z powodem, −1 brak potwierdzenia. Po utracie sesji sprawdź stan procesu przed nowym ARM. Klucze 3, 7 i 12…19 są wycofane, PLC zwraca przyczynę 130.

## 5. Kolejność odbioru

1. Pełne Validate i Build w kopii. Sprawdź Cross Reference, brak dawnych zapisów i błędów tagów. Zweryfikuj czasy akcji, kolejność i jakość na docelowym runtime.
2. Bez ruchu sprawdź zmianę panelu, za krótki dotyk, konflikt dwóch nacisków, wymuszoną utratę danych w symulacji, restart przy REQ=ACK=1 oraz brak powtórzenia polecenia. Odbierz Manual i oba Resety z potwierdzeniem wyniku.
3. Potwierdź źródła sprzętowe według [planu integracji](station-integration.md). Nie zastępuj nieznanych sygnałów stałymi. Dla każdej dopuszczonej funkcji sprawdź zachowanie po Stopie, zaniku i powrocie danych, zwolnieniu i świeżym nacisku.
4. Dla V203 rozróżnij onRelease i onLoss. Dla V509 sprawdź zakończenie z blowAck oraz niezależnie przerwanie przy utracie warunków. Dla BOX i TRAY sprawdź rozliczenie P3→P4 przy Stopie i Pauzie, również z ostrzeżeniem wymagającym uzgodnienia. Zachowaj wyniki osobno dla każdego urządzenia.

Pliki `actions.json` i `akcje.html` odtwarza `python -B tools/build_vijeo.py`. Plik CSV odtwarza `python -B tools/build_vijeo_indicators.py` z kopii źródłowych klas paneli z 17.12. Wykonaj to przed nadpisaniem katalogu symulacji nową kompilacją. [Opis paneli](hmi-instructions.md) · [Testy i zakres](station-integration.md) · [Ograniczony eksport symboli](../outputs/plc-hmi-compact/INSTRUKCJA.md)
