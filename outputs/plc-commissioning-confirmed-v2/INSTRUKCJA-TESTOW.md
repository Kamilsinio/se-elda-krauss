# Krauss — odbiór konfiguracji uruchomieniowej v2

19.12.2026 · Machine Expert V2.3 · M241

Projekt [plc_krauss_commissioning_v2.project](plc_krauss_commissioning_v2.project) skompilowano z 0 błędami i 1 istniejącym ostrzeżeniem Industrial Ethernet Manager. Zachowano układ i uprawnienia symboli opublikowanych dla Vijeo. Kontrola offline przeszła (18/18 kontroli, 289 testów). [Generate Code](generate-code.txt)

## 1. Aktualizacja i sprawdzenie startu

1. Zachowaj kopię bieżącego projektu i danych retencyjnych. Ustaw stanowisko w potwierdzonym postoju, zgodnie z procedurą uruchomienia. Strefa robota i transportu powinna być wolna od osób i przypadkowych ładunków.
2. Otwórz projekt v2, zaloguj się do właściwego M241 i pobierz aplikację na postoju. Uruchom ją zgodnie z procedurą stanowiska.
3. Zweryfikuj, że są aktywne osłony i przewidziane funkcje bezpieczeństwa. Próby ruchowe wykonuj z HMI, z zachowaniem blokad maszyny. Zmienne diagnostyczne odczytuj online, bez wymuszania stanów wejść, wyjść i pozwoleń.

Oczekiwane wartości po ustabilizowaniu komunikacji i przy gotowym stanowisku:

| Zmienna | Oczekiwanie |
|---|---|
| `GVL_Station.Inputs.mappingVerified` | TRUE, zapisane w konfiguracji |
| `GVL_Station.Inputs.gatewayHealthy` | TRUE |
| `GVL_Station.Inputs.imageFresh` | TRUE |
| `GVL_Station.Inputs.moduleHealthy[1..11]` | TRUE |
| `GVL_Station.Inputs.moduleHealthy[12]` | FALSE, rezerwa BAT401 |
| `GVL_Festo.StorageOutputsHealthy` | TRUE |
| `GVL_Festo.VacuumModuleHealthy[1..5]` | TRUE |
| `GVL_Robot.stationIoBound` | TRUE, zapisane w konfiguracji |
| `GVL_Station.LocalIoHealthy` | TRUE |
| `GVL_Robot.Plant.safetyValid`, `safetyOK` | TRUE przy rzeczywistym potwierdzeniu gotowości układu bezpieczeństwa |
| `GVL_Station.PhysicalStopValid` | TRUE |
| `GVL_Station.DriveFrequencyValid` | TRUE |
| `GVL_Robot.Plant.retentionVerified` | TRUE, zapisane po potwierdzonym teście retencji |
| `GVL_Station.IoCfg.configured`, `GVL_Station.AlarmCfg.policyVerified` | TRUE |
| `GVL_Station.IoCfg.stable` | T#50ms |
| `GVL_Station.ElevatorCfg.rMaxSpeed_Hz`, `rStopSpeedThreshold_Hz` | 15 Hz, 0,1 Hz |
| `GVL_RobotRetain.Context.stationParameters[1..4].verified` | TRUE po inicjalizacji pustej konfiguracji; zapisane nastawy zachowują swoje rewizje |
| Parametry ST.2 `slowHz`, `fastHz` | 5 Hz, 15 Hz przy zatwierdzonej konfiguracji początkowej |
| `GVL_Robot.Cfg.gripper` | 50 ms, 3 s, 2 s, 200 ms, 2 s |

W HMI alarmy Festo 41–51 mają zgasnąć przy prawidłowej diagnostyce. Alarm 52 jest rezerwą. Ostrzeżenia 26 (nieuzgodnione ładunki), 29 (sesja HMI) i 30 (EUROMAP) mogą wystąpić podczas początkowego uzgodnienia. Krytyczne alarmy, np. 12, 14 i 25, wymagają usunięcia przyczyny przed próbą regularnego Manual.

## 2. Uzbrojenie HMI i wybór Manual

1. Sprawdź aktualne HOME i postój FANUC. Odczytaj `GVL_Robot.Sts.diagnosticValid=TRUE`, `GVL_Robot.Rx.production_home=TRUE`, `production_running=FALSE`, `production_stopping=FALSE`, `production_fault=FALSE`, `production_estopActive=FALSE` oraz `production_loadMask=0`.
2. Sprawdź brak aktywnego zlecenia i współpracy w `GVL_RobotRetain.Context.orderActive`, `withRobot`, `ending`. Wszelkie rzeczywiście istniejące zadania, ładunki i rezerwacje wymagają uzgodnienia.
3. Dla tej próby po fizycznym sprawdzeniu pustej stacji i pustego chwytaka oraz stanu kontekstu robota wpisz zwykłym **Write Value** `GVL_Robot.Plant.robotContextConfirmed=TRUE` i `loadsConfirmed=TRUE`. Są to potwierdzenia aktualnej sytuacji. Wykonaj je tylko wtedy, gdy rzeczywiste warunki są spełnione.
4. Zostaw zwolnione przyciski HMI, uzbrój sesję przyciskiem ARM i wybierz **Manual** na ekranie HOME. Sprawdź:

   - `GVL_HMI.hmiV2.link.xDataValid=TRUE` oraz po ARM `xArmed=TRUE`.
   - `GVL_Station.ManualFrameReady=TRUE` stabilnie.
   - `GVL_Robot.Sts.manualStandstill=TRUE` i `GVL_Robot.Sts.order.manual=TRUE`.
   - `GVL_HMI.hmiV2.state.uiMode=10`.
   - `GVL_Robot.Plant.manualGripperHandover=TRUE` po przyjęciu Manual i postoju.
   - `GVL_HMI.sManualReason` pokazuje ewentualny konkretny powód odmowy.

Przy pustej, uzgodnionej sytuacji lokalnej nieznany cykl EUROMAP 67 może pozostać `imm_cycleKnown=FALSE`, a sesja produkcyjna `GVL_Robot.Sts.session=FALSE`.

## 3. Transportery i winda

Przeprowadź pojedyncze próby z pustym stanowiskiem, przy ważnych blokadach, w przewidzianej strefie obsługi HMI. Po każdej próbie poczekaj na rzeczywisty postój urządzenia. Testuj po jednym poleceniu.

| Panel HMI | Próba | Oczekiwany wynik |
|---|---|---|
| 111 ST.1 | Górna taśma KF30 | `GVL_IO_RAW.dout.ctrl_turn_on_top_conveyor` TRUE podczas gestu i FALSE po zwolnieniu. |
| 112 ST.2 | Taśma windy KF34/KF33 | Tylko wybrany kierunek aktywny podczas gestu, oba wyłączone po zwolnieniu. |
| 112 ST.2 | Oś windy, wybrany dopuszczony kierunek | Ruch wyłącznie w dozwolonej stronie, zatrzymanie po zwolnieniu, blokada na rzeczywistym położeniu końcowym B201/B204. Odczyt `GVL_Station.DriveFrequencyValid` i rzeczywistej częstotliwości. |
| 113 ST.3 | Dolna taśma KF31 | `GVL_IO_RAW.dout.ctrl_turn_on_bottom_conveyor` TRUE podczas gestu i FALSE po zwolnieniu. |

Po wyłączeniu odpowiednich komend `GVL_Station.Inputs.beltsStopped[1..3]` ma wrócić do TRUE. Jest to stan procesowy z wysterowania PLC. Obserwacja fizycznego postoju i przewidziane zwłoki obowiązują przed kolejną próbą.

Sprawdź też pojedyncze siłowniki z paneli 111–113. Podczas gestu ma być aktywna jedna cewka wybranego urządzenia. Po zwolnieniu obie mają być wyłączone. Sprawdź właściwe krańcówki HP/WP. Panel 114 pozostaje przewidziany do podglądu osłon magazynu.

## 4. Chwytak i próżnia

Panel 115 ST.5. Najpierw wykonaj pojedynczą próbę siłownika, np. V501, przy pustym chwytaku i dopuszczonej pozycji robota. Odczytaj `GVL_Robot.Sts.cylinders[1].home`, `.work`, `.atHome`, `.atWork` oraz `.fault`. Po zwolnieniu przycisku obie komendy cewek mają być FALSE. Analogicznie sprawdź V502–V505.

Przed próbą ssania przygotuj zabezpieczony detal testowy w przewidzianej pozycji. Wykonuj próbę z nieruchomym robotem, bez zawieszonego ładunku i z zachowaniem osłon. Uruchamiaj pojedynczy obwód.

| Obwód | Moduł AP | Bajty ciśnienia INT16 | Bajt statusu OUT B, bit 1 |
|---|---:|---|---:|
| V509 | 18 | 13–14 | 15 |
| V510 | 19 | 17–18 | 19 |
| V511 | 20 | 21–22 | 23 |
| V512 | 21 | 25–26 | 27 |
| V513 | 22 | 29–30 | 31 |

Wartości w `GVL_Festo.EipInBytes` są odczytywane od indeksu 0. Ciśnienie dekodowane jest jako podpisany INT16 w jednostkach 0,01 kPa, młodszy bajt pierwszy. OUT B jest potwierdzeniem chwytu z progiem 50 kPa podciśnienia i histerezą modułu Festo.

1. Potwierdź `GVL_Robot.Tx.vac_1_valid=TRUE`, `.vac_1_ok=FALSE` i `.vac_1_holdApplied=FALSE` w spoczynku.
2. Na HMI wybierz Załącz dla V509. Spodziewany stan `vac_1_holdApplied=TRUE`, po osiągnięciu podciśnienia `vac_1_ok=TRUE`, bit 1 bajtu 15 aktywny. Zanotuj surowe bajty 13–16.
3. Zwolnij przycisk Załącz. Ssanie powinno pozostać załączone.
4. Na HMI wybierz Wyłącz i sprawdź `vac_1_holdApplied=FALSE`. Po zwolnieniu OUT B wraca do 0, a ciśnienie osiąga co najmniej -5 kPa. Zanotuj bajty 13–16.
5. Jeżeli detal jest zabezpieczony przed przemieszczeniem, sprawdź Przedmuch. Potwierdź `GVL_Robot.Sts.vacuum[1].blow`, skończony impuls około 200 ms oraz `blowAck` i `blowResult=1`. Powtórz osobno dla V510–V513.

Parametr P20052 = 0 potwierdzony na AP18–22 oznacza zerowanie wyjść w błędzie komunikacji modułu. Uzgodniona polityka PLC podtrzymuje ssanie podczas procesowego Stopu i utraty komunikacji FANUC. [Instrukcja Festo VABX-A-S-VE, tabela 10](https://media.festo.com/assets/attachment-files/2c818fc0c37a65acb374921910354af123d669a622dc41fbf2b4910425db8dd2271cc60767863e9f0e4acb71549b10e2dbf4cd7eae600fbbabf7c37df65c8ba2/VABX-A-S-VE_operating-instr_2025-12b_8239830g1.pdf#page=23)

## 5. Reset, utrata zgody i ponowny start

Przy pustym stanowisku i w ramach zatwierdzonej procedury prób zweryfikuj procesowy S4 podczas krótkiego gestu Manual. Wyjście ruchu ma zgasnąć. Powrót zgody przy nadal przytrzymanym przycisku nie może wznowić ruchu. Zwolnij przycisk i wykonaj nowe naciśnięcie. W przypadku utraty aktualności ramki HMI oczekuj wygaśnięcia ruchu i przedmuchu przy zachowaniu uzgodnionej komendy ssania.

Po ustąpieniu przyczyny alarmu zatrzaśniętego, na potwierdzonym postoju użyj Reset na HOME lub Alarmach. Reset czyści usterkę po powrocie ważnego stanu, pozostawia nowe uruchomienie operatorowi. Alarmy gotowości i poszczególnych modułów AP wygasają automatycznie po przywróceniu zdrowego obrazu. Próby celowej utraty komunikacji lub zasilania pneumatyki przeprowadź osobno, bez podwieszonego ładunku i według procedury odbioru układu pneumatycznego.

**Pierwszy wynik do dalszej diagnostyki:** ekran `GVL_Station.Inputs`, `GVL_Robot.Plant`, `GVL_Robot.Sts.manualStandstill`, `GVL_HMI.sManualReason` i lista aktualnych alarmów po wykonaniu punktów 1–2. Dopiero po potwierdzeniu warunków przejdź do punktów ruchowych.
