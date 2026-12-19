# Przegląd PLC i Vijeo przed uruchomieniem Manual

> **Stan przed poprawkami** z 18 grudnia. Fragmenty instrukcji i numery wierszy odnoszą się do wersji `8ffb0fd`. [Zmiany po przeglądzie i aktualne testy](../plc-review-fix/README.md) · [Nowe akcje Vijeo](../vijeo-fix/akcje.html)

**Krauss · M241 KEB1 · HMIG2U_HMIDT351 · 18 grudnia 2026**

**Wstrzymałbym wgranie zmian i próby ruchu według obecnej instrukcji.** Kody 66 przycisków są poprawne. Najpierw trzeba poprawić wspólną obsługę zwolnienia, kontrolę ramki w PLC i blokady ST.2. Przyjęcie instrukcji bez tych zmian powieliłoby ten sam problem na kolejnych ekranach.

[Lista poprawek w Vijeo](ekrany.md) · [37 brakujących symboli](symbole.md) · [Wyniki i odtworzenie prób](wyniki.md)

| Etap | Decyzja | Warunek przejścia dalej |
|---|---|---|
| Kopia projektu, analiza symboli i przygotowanie grafiki | Można kontynuować offline | Punktem wyjścia jest zapisany `plc_soft.project` z 13.10. Nie zastępuj go starszą kopią commissioning. |
| HOME i ALARMY | Poprawić przed użyciem Resetu | Rozróżnić zwolnienie i utratę ramki, potwierdzić zakres globalnego Resetu oraz warunki resetu klamki. |
| 112, pierwsza próba V203 | Wstrzymać ruch | Poprawić odbiór ramki i ważność ATV w tym samym skanie. Potwierdzić rzeczywiste źródła blokad i reakcje zaworu. |
| 111, 113, 114, 115 i 201 | Przygotować wskazania, pozostałe ruchy wstrzymać | Poprawić lampki i ich ważność. Odebrać polityki urządzeń. 114 i 201 pozostawić w podglądzie. |
| 121–124 oraz sesja ARM | Wstrzymać zapisy z HMI | Nie dopuścić do cofnięcia nastaw. Zapewnić powrót do stanu neutralnego po restarcie i spójne potwierdzenia. |
| Produkcja i opróżnianie | Wstrzymać odbiór | Wykazać rozliczenie P3→P4 i brak nowego wydania S7 przy aktywnym S4. |

## Co już jest poprawne

- W kopii właściwego projektu wykonałem **Generate Code w Machine Expert V2.3. Wynik to 0 błędów i 1 ostrzeżenie** dotyczące ustawień portu Ethernet. Porównanie 220 źródeł ST wykazało zgodny kod po pominięciu komentarzy, formatowania i wielkości liter jednostek czasu. Wymienione w [instrukcji, w. 19](../../docs/commissioning-vijeo.md#L19) `FB_VijeoRead` i `FB_StationController` są już aktualne. Ponowny import tych samych dwóch bloków niczego nie poprawi.
- Osadzony projekt HMI zawiera pięć zapisanych skryptów, w tym `Manual_100ms` i obsługę przycisku Manual na HOME. [Opis stanu edytora, w. 5](../../docs/commissioning-vijeo.md#L5) jest już nieaktualny. Zapisany projekt i wygenerowany runtime z poprzedniego dnia są na różnych etapach.
- Zachowałbym **jedną ramkę DINT**, oddzielny heartbeat i nadzór przytrzymania, sprawdzanie numeru panelu oraz osobną sesję dla operacji transakcyjnych. Dekoder rozpoznał 66/66 sekwencji neutralna → nacisk → przytrzymanie → neutralna. Próba objęła też przejście licznika 255 → 1 oraz jednokrotne impulsy grupy 7. To sprawdza przypisanie kanału. Zachowanie samego Release sprawdziłem oddzielnie.
- W eksporcie jest komplet 36 ścieżek z kodu skryptów. **18 pól używanych na istniejących ekranach** oraz 19 dalszych z pełnego wykazu jest nieobecnych. Trzy osobne zmienne diagnostyczne mają nadmiarowy zapis. [Wykaz i typy](symbole.md)

## Co blokuje pierwszą próbę Manual

### 1. Puszczenie przycisku uruchamia reakcję na utratę ramki

[When Release, w. 94–102](../../docs/commissioning-vijeo.md#L94) wysyła `diManualFrame=0`. [Dekoder, w. 82–85](../../MachineExpert/Modules/Vijeo/FB_VijeoRead.st#L82) uznaje ramkę za nieważną. W Manual [sterownik stacji, w. 1577–1583](../../MachineExpert/Modules/StationController/FB_StationController.st#L1577) podaje wtedy `Critical` do [FB_StationCoils, w. 35–53](../../MachineExpert/Modules/StationCoils/FB_StationCoils.st#L35). Wszystkie 10 grup stosuje `onLoss` i kasuje oczekującą reakcję na zwolnienie. Późniejsza neutralna próbka nie odtwarza `onRelease`.

W próbie z celowo odmiennymi reakcjami V203 po sekwencji WORK → zero → neutralna pozostało HOME. Po WORK → neutralna obie cewki były wyłączone. Zależy to od tego, czy PLC zdąży odczytać zero. Przy V509 wcześniejsze zero przerwało przedmuch i wywołało błąd 60. Z ważną neutralną ramką przedmuch zakończył się z ACK. [Podtrzymanie impulsu](../../MachineExpert/Modules/RobotManual/FB_RobotManual.st#L56) · [Błąd chwytaka](../../MachineExpert/Modules/RobotGripper/FB_RobotGripper.st#L195)

**Poprawka wspólna dla HMI i PLC.** Prawidłowe zwolnienie właściciela na tym samym panelu, przy aktualnych danych, powinno niezwłocznie wysłać nową ważną próbkę neutralną z numerem sekwencji, grupą i właściwą bazą. Ustal jedno miejsce nadające numer i zapisujące DINT. Opuszczenie panelu, konflikt, Stop i utrata jakości muszą nadal prowadzić do zablokowania żądania. Zwolnienie obcego przycisku nie może anulować blokady po konflikcie. Nie maskuj utraty łączności sztucznym odświeżaniem ostatniej komendy. Reakcje rzeczywistych cewek i kończenie lub przerywanie przedmuchu wymagają odbioru GAP-08.

### 2. Stara lub złożona próbka przechodzi przez PLC

[FB_VijeoRead, w. 49–59 i 117–145](../../MachineExpert/Modules/Vijeo/FB_VijeoRead.st#L49) traktuje każdy różny, niezerowy numer jak nowy. Sekwencja 17 WORK → 18 neutralna → ponownie 17 WORK ponownie włączyła V203 w modelu. Kod 272 na 112 włączył V201 i V203 jednocześnie. [FB_StationManual, w. 31–44](../../MachineExpert/Modules/StationManual/FB_StationManual.st#L31) sprawdza tylko wybrane konflikty. Są to próby z wymuszoną kolejnością danych w modelu, bez dowodu, że prawidłowo działający panel sam wysyła te kombinacje.

**Poprawka.** W PLC zweryfikuj pełny kod względem listy dozwolonych gestów panelu i dopuszczaj pojedynczego właściciela. Zachowaj prawidłowe kody przedmuchu, które obejmują dwa bity jednego kanału. Określ dopuszczalny skok sekwencji, zawinięcie i ponowną synchronizację po restarcie. Cofnięcie, przerwa i niejednoznaczna próbka mają wymagać nowej neutralnej próbki oraz nowego naciśnięcia. Sprawdź również krótki dotyk pomiędzy wywołaniami akcji 100 ms. Może zniknąć przed wysyłką, a stary `uiSetupResult=1` nie potwierdza nowego gestu.

### 3. V203 może dostać WORK w pierwszym skanie utraty ATV320

[PRG_IO_Read, w. 188–192](../../MachineExpert/Programs/PRG_IO_Read.st#L188) ma już aktualny stan połączenia. [PRG_Main, w. 337–362](../../MachineExpert/Programs/PRG_Main.st#L337) przekazuje do stacji poprzednią odpowiedź adaptera, a nową oblicza po wywołaniu stacji. [Warunek postoju, w. 367–371](../../MachineExpert/Modules/StationController/FB_StationController.st#L367) opiera się na tej poprzedniej odpowiedzi.

Przy niekrytycznej klasie alarmu 14 i świeżym WORK w chwili utraty komunikacji zasymulowane `GVL_Festo.EipOutWords[1]`, bit 12, miało przebieg **1, 0, 0, 0, 0** dla stanu łącza **0, 0, 1, 1, 1**. Klasa alarmu 14 pozostaje otwarta w [katalogu](../../docs/station-alarm-catalog.csv#L15).

**Poprawka.** Przed decyzją stacji uwzględnij aktualne zdrowie połączenia, ważność pomiaru i aktualną częstotliwość. Zachowaj jeden zapis adaptera. Odebranie zgody musi zadziałać od pierwszego skanu, niezależnie od klasy alarmu. Powrót łącza przy trzymanym przycisku nie może wznowić ruchu.

### 4. Źródła zezwoleń i reset klamki wymagają wyjaśnienia

W odczytanych źródłach projektu nie znalazłem przypisań zapewniających rzeczywiste `GVL_Robot.stationIoBound`, `GVL_Station.Inputs.mappingVerified`, `Inputs.beltsStopped[1..3]`, `ManualInterlocks.allowPositive/allowNegative` i parę zezwoleń serwisowych windy. [PRG_Main, w. 23–47](../../MachineExpert/Programs/PRG_Main.st#L23) je konsumuje. Sprawdź źródła w mapowaniu urządzeń oraz aktualność dla każdego kanału. `ManualFrameReady` potwierdza tylko odbiór danych. Nie wymuszaj zgód w Watch.

Przy aktualnej informacji FANUC o pracy poza HOME, `manualStandstill=FALSE`, zatrzymanych taśmach i osi oraz błędzie klamki [Reset na panelu 3](../../MachineExpert/Modules/StationController/FB_StationController.st#L342) ustawił `xResetAll`, a w następnym skanie [impuls resetu klamki](../../MachineExpert/Modules/StationController/FB_StationController.st#L209) dotarł do obrazu RAW. **Przyjąłem, że globalny Reset na postoju obejmuje też robota.** Jeżeli lokalny reset klamki ma być dozwolony w innych warunkach, oddziel go od globalnego i opisz warunki. Sam impuls nie stanowi dowodu ruchu ani działania układu bezpieczeństwa.

## Pozostałe warunki odbioru

| Obszar | Wynik próby i konsekwencja | Co zmienić |
|---|---|---|
| **S4 i S7** | W Auto z aktywnym zleceniem i zajętym P6, S7 w skanie 2 przy stale aktywnym S4 wywołał żądanie. W skanach 7–9 była komenda dolnej taśmy. [Gotowość S7, w. 900–904](../../MachineExpert/Modules/StationController/FB_StationController.st#L900) i [arbitraż](../../MachineExpert/Modules/StationTransport/FB_StationTransport.st#L67) nie odrzuciły nowego wydania. | Zablokuj nowe przyjęcia przy aktywnym lub nieważnym Stopie i zużyj odrzucone zbocze. Zachowaj rozliczenie rozpoczętej operacji oraz uzgodnione wydanie podczas pauzy HMI. [DEC-02–05](../../docs/station-integration.md#L17) |
| **BOX, Stop lub Pauza** | Podczas P3→P4 w obu próbach model miał P3 puste i P4 zajęte. HMI pokazywało odwrotnie z ważnymi danymi. `settled` i `canStart` były prawdziwe. TopFlow pozostał w kroku 50, ID przyjęte/zakończone 1/0. [transferBusy](../../MachineExpert/Modules/StationController/FB_StationController.st#L206) spada po zatrzymaniu taśm. [OrderManager](../../MachineExpert/Modules/OrderManager/FB_OrderManager.st#L135) odbiera wykonanie przed [aktualizacją materiału](../../MachineExpert/Modules/StationController/FB_StationController.st#L1228). | Rozdziel fizyczny postój od zakończenia zaakceptowanej operacji. Czekaj na zgodne ID i zdarzenie materiałowe albo wymagaj uzgodnienia z nieważnym stanem materiału. Sprawdź BOX i TRAY. |
| **112, normalny jog** | Przy zewnętrznej zgodzie kierunku Góra zablokowana przez B201 zaczęła działać po zaniku B201, mimo ciągłego trzymania. Z kolei Dół przy 5 Hz odebrał sobie zgodę przez `transferBusy`. [Blokady kierunku](../../MachineExpert/Modules/StationController/FB_StationController.st#L862) · [manualSafe](../../MachineExpert/Modules/StationController/FB_StationController.st#L360) | Uwzględnij ograniczenia kierunkowe przed zapamiętaniem zwolnienia także poza serwisem. Oddziel własny aktywny jog od obcego transferu. Potwierdź źródła `xLS_Top/Bottom` i B201/B204. |
| **112, KF601** | Bez ważnego OL, przy pozytywnych pozostałych warunkach testu, KF601 i zgoda HMI były aktywne, lecz GIATV nie dostał jazdy. Z ważnym OL jazda była aktywna. W obu wariantach tekst wskazywał postój robota i alarmy. [Klamka](../../MachineExpert/Modules/StationController/FB_StationController.st#L211) · [wejście windy](../../MachineExpert/Modules/StationController/FB_StationController.st#L578) · [zgody](../../MachineExpert/Modules/StationController/FB_StationController.st#L1534) | Oprzyj zgodę kierunku i przyczynę odmowy na rzeczywistych warunkach napędu. Oddziel tryb serwisowy od zgody jazdy. Nie zastępuj OL stałą ani sygnałem błędu OI. |
| **201, EUROMAP** | Gesty KF202/203/205/206 dały logicznie 1/1/0/0, wszystkie z powodem 0. [FB_ImmInterface](../../MachineExpert/Modules/ImmInterface/FB_ImmInterface.st#L123) wymaga `mouldFullOpen` w tym samym skanie. Jeden właściciel nie wystawia jednocześnie KF203 i wyrzutnika. [Zapis RAW](../../MachineExpert/Programs/PRG_IO_Write.st#L41) nie obejmuje KF203/205/206. | Zostaw podgląd. Uzgodnij warunki elektryczne, sekwencję PLC i jawny powód odmowy. Nie łącz masek na panelu w celu obejścia blokady. |
| **121–124, uzgodnienie** | Przy rewizji 0 udało się zastosować nastawy bez Wczytaj w recovery. Po zapisie `xAllowed=TRUE` przy `canApply=FALSE`. W osobnej próbie bloku zatwierdzenie starszego Proposal cofnęło przyjęty czas 22→10 ms i rewizję 1→0. [Apply](../../MachineExpert/Modules/StationController/FB_StationController.st#L1385) · [zezwolenie HMI](../../MachineExpert/Modules/StationController/FB_StationController.st#L1622) · [recovery](../../MachineExpert/Modules/RobotRecovery/FB_RobotRecovery.st#L97) | Zachowaj zatwierdzone parametry i rewizje albo odrzuć stare Proposal. Użyj tego samego wyniku walidacji dla przycisku i wykonania. Rozdziel pierwsze przygotowanie nastaw od późniejszej edycji. [Test](../../tools/check_plc_review.py#L496) celowo dopuszcza przygotowanie przed recovery, [opis](../../docs/hmi-instructions.md#L54) tego zabrania. |
| **Restart HMI i ARM** | Po restarcie z `xReq=xAck=1` panel traci lokalny `ComTx`. [Akcje z rozdziału 4](../../docs/commissioning-vijeo.md#L2311) nie sprzątają żądania. [PLC](../../MachineExpert/Modules/RobotHmi/FB_RobotHmi.st#L113) czeka na stan neutralny. Powtórzone dla Auto, robotDisable oraz KF601. | Przy starcie i po utracie sesji przejdź w stan inicjalizacji. Po powrocie jakości wycofaj własne żądania i ARM, zaczekaj na zanik ACK, odczytaj stan procesu. Dopiero potem dopuść ręczne ARM. Nie ponawiaj przerwanej operacji. |
| **Dwa sposoby wysłania tej samej komendy** | Starsze [klucze 3 i 7](../../MachineExpert/Modules/RobotHmi/FB_RobotHmi.st#L191) z poprawnymi ID dostały ACK i wynik 1, mimo że tryb Manual i `xResetAll` pozostały nieaktywne. Starsze klucze 12–19 dostają [odmowę 30](../../MachineExpert/Modules/StationController/FB_StationController.st#L1435). | Na czas migracji zwracaj jednoznaczną odmowę dla wycofanych kluczy. Usuń ich obsługę dopiero po weryfikacji odwołań. Przy nowych gestach rozróżnij przyjęcie, odmowę i brak odpowiedzi, powiązane z konkretnym żądaniem. |

## Jak uprościć projekt

**Najpierw uprościłbym utrzymanie wiązań i komend.** Kompilator pokazał 85% wolnego ciągłego obszaru danych i kodu w obszarze 4. Nie mierzyłem czasu skanu ani obciążenia sieci. Poniższe zmiany zmniejszą liczbę miejsc do edycji. Wpływ na wykonanie wymaga pomiaru.

1. **Vijeo.** Jedna tabela panel, obiekt, funkcja, kod, status i ważność. Z niej generować powtarzalne skrypty i sprawdzenie dekodera. Zachować rzeczywiste zdarzenia While Touch oraz niezależny nadzór PLC. Usunąć zbędne zapisy `ManualGroup` i `ManualBase` po przeglądzie odwołań, jeżeli wysyłka nadal wylicza je z panelu. Dla trzech transakcji utrzymać jeden wzorzec stanów z obsługą inicjalizacji, ID, ACK i timeoutu.
2. **Machine Expert.** [FB_StationController](../../MachineExpert/Modules/StationController/FB_StationController.st#L1754) ma 2108 z 12 374 wierszy ST. Wśród 319 przypisań `value/valid` jest 179 prostych kopii tych samych pól. Rozważyć dwie kopie struktur `ST_StationIoValues` z jawnymi wyjątkami dla ważności i wyjść po arbitrażu. 318 przypisań nazw Vijeo w [FB_VijeoPublish](../../MachineExpert/Modules/Vijeo/FB_VijeoPublish.st#L180) można generować z tej samej mapy. Porównać pole po polu, łącznie z polami dotychczas stale nieważnymi.
3. **Zapis końcowy.** Skonsolidować obliczenia andonu i stanów napędów w jednym miejscu po rozstrzygnięciu komend. Teraz następują nadpisania m.in. w wierszach 1211–1216, 1603–1607, 1745–1752 i 2099–2106 kontrolera. Oddzielić status ruchu od komendy. Zweryfikować nieczytane `localRestart`, `xAutoActive`, `xBottomRecoveryRequired` i `xBottomStepTakeoverActive`.
4. **Porządki na końcu.** W natywnym projekcie znalazłem pięć dodatkowych typów bez użyć w odczytanym ST, `ST_HmiAlarm`, `ST_HmiCommands`, `ST_VijeoRobotManual`, `ST_VijeoStationManual` i `ST_VijeoImmManual`. Sprawdzić Cross Reference, eksport i zależności HMI przed usunięciem. Pozostawić systemowe `CheckBounds`, zachować warstwy RAW, normalizację, logikę procesu, arbitraż, niezależne blokady i pojedynczy zapis fizyczny.

## Warunki powrotu do prób

Najpierw poprawić wspólny mechanizm i sprawdzić w kopii HOME, Alarmy oraz jeden kanał 112. Powtórzyć próby z [załączonych skryptów](wyniki.md). Następnie wykonać pełne Validate i Build Vijeo, sprawdzić czasy While Touch i Watchdog na docelowym runtime oraz zweryfikować neutralną ramkę przy zmianie panelu, konflikcie, restarcie i przerwie danych. Dopiero po potwierdzeniu rzeczywistych źródeł, reakcji i warunków odbioru przejść do odpowiednich prób stanowiskowych z [planu integracji](../../docs/station-integration.md).

Przegląd obejmuje kod i symulację z modelami urządzeń. Nie wykonywałem zmian w PLC ani HMI, wgrania, importu FANUC, walidacji nowego runtime Vijeo, odbioru funkcji bezpieczeństwa ani prób fizycznych.
