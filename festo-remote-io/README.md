# Festo CPX-AP-A-EP

W `plc_soft.project` w Machine Expert V2.3 połączenie z `CPX_AP_A_EP` pod `10.0.1.41` miało status `Running` i wartości online 23 listopada 2026. Połączenie tego projektu miało ID 260, RPI 10 ms w obu kierunkach i profil `Exact I/O size`. Przy synchronizacji lub zmianie projektu odczytaj aktualny ID w `Industrial_Ethernet_Manager → CPX_AP_A_EP → Connections`.

| Kierunek | Assembly | Obraz w PLC |
| --- | ---: | --- |
| Festo → PLC | 100 | 33 B, `GVL_Festo.EipInBytes[0..32]` |
| PLC → Festo | 101 | 16 B, `GVL_Festo.EipOutWords[0..7]` |

## Topologia

| Wyspa | Funkcja | Sloty AP | Moduły procesowe |
| --- | --- | --- | --- |
| BAT1 / BAT100 | ST.4 Magazyn przekładek | 1–3 | AP2 wejścia BAT101, AP3 zawory |
| BAT2 / BAT200 | ST.1 Załadunek, ST.3 Rozładunek | 4–11 | AP5–9 wejścia BAT201–205, AP10–11 zawory |
| BAT3 / BAT300 | ST.2 Winda | 12–14 | AP13 wejścia BAT301, AP14 zawory |
| BAT4 / BAT400 | ST.5 Robot i chwytak | 15–22 | AP16–17 zawory, AP16 wejścia krańcówek V501, AP18–22 próżnia |

Topologię potwierdzono na maszynie 23 listopada 2026. BAT4 nie ma osobnego modułu BAT401. V501 HOME (oś prosta) i WORK (oś złamana) zajmują AP16, bajt 11, bity 0 i 1. B205 jest przewodowy, KEC2/I12, a polaryzacje B205 i B301 wymagają próby. [Mapa I/O Krauss](../docs/io-mapping-krauss.csv)

## Zgodność konfiguracji

- Źródłem offsetów są [eksport wejść Assembly 100](<Assembly View - AP-A-EP inputs.csv>) i [eksport wyjść Assembly 101](<Assembly View - AP-A-EP outputs.csv>). W opisie AP10 obowiązuje korekta potwierdzona przez użytkownika. Bity 8/9 słowa 0 sterują V101/V102, a 10/11 V103/V104 w kolejności WORK/HOME.
- [PRG_IO_Read](../MachineExpert/Programs/PRG_IO_Read.st) dekoduje wejścia, a [PRG_IO_Write](../MachineExpert/Programs/PRG_IO_Write.st) zapisuje wyłącznie końcowe komendy. Pierwszy bajt pary zajmuje bity 0–7 słowa. `RawDiByModule` i `RawCoilCommandByModule` pokazują przypisane bajty w bieżącym skanie.
- Obwody próżni V509–V513 korzystają z AP18–22. Bloki wejściowe zaczynają się od bajtów 13, 17, 21, 25 i 29. Każdy przenosi pomiar `INT`, status i jakość procesu. Wprowadź zweryfikowaną kolejność bajtów, maski i oczekiwane wartości statusu i jakości oraz progi ssania i zwolnienia do `GVL_Festo.VacuumFeedbackCfg[1..5]`. Przypisz aktualną diagnostykę poszczególnych modułów do `VacuumModuleHealthy[1..5]`. Wyjścia zajmują słowa 3–7, ssanie na bicie 0 i przedmuch na bicie 1. [Schemat elektryczny](<../docs/sources/Schemat elektryczny.PDF>)
- `PRG_IO_Read` pobiera kondycję wymiany cyklicznej dla ID 260 z `EIPSC.EipGetHealth`. `imageFresh` wymaga również potwierdzenia mapowania wejść. `FB_FestoDiagnostics` odpytuje Assembly 129 tylko do odczytu co 250 ms. Błędna odpowiedź lub brak aktualnej odpowiedzi przez 1 s unieważnia stany AP. Mapowanie BAT korzysta z numerów modułów AP, a podciśnienie ma odrębną ważność na AP18–22. Na stanowisku zweryfikuj układ odpowiedzi 129, rozłączenie i reakcję na utratę zasilania PL z zachowaniem zatwierdzonej polityki podciśnienia. [Rejestr odbioru GAP-03 i GAP-08](../docs/station-integration.md)

Do porównania pierwszej krańcówki użyj V201 na AP13, `EipInBytes[9]`, bity 0/1 i lampki HOME/WORK. Jej komenda jest na AP14, `EipOutWords[1]`, bity 8/9 (WORK/HOME). Próbę ruchową wykonuj przy spełnionych dopuszczeniach i pustej strefie ruchu. Sprawdź stan przed próbą, po zwolnieniu komendy i przy utracie łączności. [Obsługa ST.2 na HMI](../docs/hmi-instructions.md#panel-112)
