# Festo CPX-AP-A-EP

W `plc_soft.project` w Machine Expert V2.3 połączenie z `CPX_AP_A_EP` pod `10.0.1.41` miało status `Running` i wartości online 23 listopada 2026. Połączenie tego projektu miało ID 260, RPI 10 ms w obu kierunkach i profil `Exact I/O size`. Przy synchronizacji lub zmianie projektu odczytaj aktualny ID w `Industrial_Ethernet_Manager → CPX_AP_A_EP → Connections`.

19.12.2026 uruchamiający potwierdził w aktualnym M241 adres `10.0.1.41`, ID 260, rozmiary Assembly 100/101 i status `Running`. Z podglądu online potwierdzono `GVL_Festo.StorageOutputsHealthy=TRUE` oraz wszystkie `VacuumModuleHealthy[1..5]=TRUE`, czyli aktualny odczyt diagnostyki AP3 i AP18–22. `GVL_Station.Inputs`: `mappingVerified`, `gatewayHealthy`, `imageFresh` i wszystkie `moduleHealthy[1..11]` były TRUE, a `moduleHealthy[12]` FALSE zgodnie z rezerwą BAT401.

Device Scan w Festo Automation Suite z 19.12.2026 potwierdza identyczny firmware `v1.6.13-0-g3f0b6cf` dla wszystkich pięciu VABX-A-S-VE-VBH (AP18–AP22) i firmware `1.7.4-edfb25c.20250508` dla CPX-AP-A-EP-M12. Format danych odpowiada wersji opisanej od FW 1.5.4.

19.12.2026 uruchamiający potwierdził identyczne parametry AP18–AP22 z serwera WWW: PressureUnit = kPa (20251 = 0), Air-Save aktywny, A1 = 70 kPa / HyA = 25 kPa, B1 = 50 kPa / HyB = 20 kPa, A2 = 97, B2 = 71, logika N/O i tryb komparatora progowego, Automatic Drop Impulse nieaktywny, Interlock Ejector Pulse nieaktywny. Zgodnie z instrukcją 2025-12b, rozdz. 5.3–5.4 i 10.1, pomiar INT16 dzielony przez 100 daje kPa, a Air-Save przy tych nastawach utrzymuje podciśnienie w nominalnym przedziale 45–70 kPa. Uzgodniono potwierdzenie chwytu przez OUT B (bit 1 statusu: wzbudzenie przy -50 kPa, zwolnienie przy osłabieniu próżni do -30 kPa). Dekoder PLC używa domyślnie OUT B oraz pomiaru co 0,01 kPa do potwierdzenia zwolnienia przy co najmniej -5 kPa i OUT B=0.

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

Topologię potwierdzono na maszynie 23 listopada 2026. BAT4 nie ma osobnego modułu BAT401. V501 HOME (oś prosta) i WORK (oś złamana) zajmują AP16, bajt 11, bity 0 i 1. 19 grudnia 2026 potwierdzono B205 (przewodowy, KEC2/I12) i B301–B304 (BAT205 X0–X3): stan 1 oznacza obecność pojemnika. Potwierdzono też pary stoperów V301/V302 na P5 i V303/V304 na P6, WORK wysunięty i HOME schowany, z aktywnym stanem wysokim krańcówek. [Mapa I/O Krauss](../docs/io-mapping-krauss.csv)

## Zgodność konfiguracji

- Źródłem offsetów są [eksport wejść Assembly 100](<Assembly View - AP-A-EP inputs.csv>) i [eksport wyjść Assembly 101](<Assembly View - AP-A-EP outputs.csv>). W opisie AP10 obowiązuje korekta potwierdzona przez użytkownika. Bity 8/9 słowa 0 sterują V101/V102, a 10/11 V103/V104 w kolejności WORK/HOME.
- [PRG_IO_Read](../MachineExpert/Programs/PRG_IO_Read.st) dekoduje wejścia, a [PRG_IO_Write](../MachineExpert/Programs/PRG_IO_Write.st) zapisuje wyłącznie końcowe komendy. Pierwszy bajt pary zajmuje bity 0–7 słowa. `RawDiByModule` i `RawCoilCommandByModule` pokazują przypisane bajty w bieżącym skanie.
- Obwody próżni V509–V513 korzystają z AP18–22. Bloki wejściowe zaczynają się od bajtów 13, 17, 21, 25 i 29. Każdy przenosi pomiar `INT`, status i jakość procesu. `VacuumFeedbackCfg[1..5]` ma domyślnie `useOutB=TRUE`, `highByteFirst=FALSE`, `vacuumBelowThreshold=TRUE`, `holdThreshold=-5000`, `releaseThreshold=-500`, `statusMask=16#08` (teach-in), `statusExpected=0`, `qualityMask=0` i `qualityExpected=0`. `verified` potwierdź po odbiorze rzeczywistej wartości, OUT B i zwolnienia. Wyjścia zajmują słowa 3–7, ssanie na bicie 0 i przedmuch na bicie 1. [Schemat elektryczny](<../docs/sources/Schemat elektryczny.PDF>)
- Instrukcja Festo VABX-A-S-VE (wydanie 2025-12b, rozdział 10.1) opisuje dwa bajty pomiaru INT16, bajt bitów procesu i bajt jakości procesu w procentach. Jednostkę wyznacza parametr `PressureUnit` (ID 20251), a kolejność bajtów pomiaru uległa zmianie od firmware 1.5.4. Bajt jakości procesu opisuje oszczędzanie powietrza i zużycie; może się zmieniać w normalnym cyklu. 19.12.2026 odczyt V509 w spoczynku to 0/0/0/0. Konfiguracja `VacuumFeedbackCfg[1]` jest jeszcze niezatwierdzona. Do ustalenia parametry sprzętu i progi na pomiarze roboczym. [Instrukcja Festo, rozdz. 10.1](https://media.festo.com/assets/attachment-files/2c818fc0c37a65acb374921910354af123d669a622dc41fbf2b4910425db8dd2271cc60767863e9f0e4acb71549b10e2dbf4cd7eae600fbbabf7c37df65c8ba2/VABX-A-S-VE_operating-instr_2025-12b_8239830g1.pdf#page=25)
- `PRG_IO_Read` pobiera kondycję wymiany cyklicznej dla ID 260 z `EIPSC.EipGetHealth`. `imageFresh` wymaga również potwierdzenia mapowania wejść. `FB_FestoDiagnostics` odpytuje Assembly 129 tylko do odczytu co 250 ms. Błędna odpowiedź lub brak aktualnej odpowiedzi przez 1 s unieważnia stany AP. Mapowanie BAT korzysta z numerów modułów AP, a podciśnienie ma odrębną ważność na AP18–22. Na stanowisku zweryfikuj układ odpowiedzi 129, rozłączenie i reakcję na utratę zasilania PL z zachowaniem zatwierdzonej polityki podciśnienia. [Rejestr odbioru GAP-03 i GAP-08](../docs/station-integration.md)

Do porównania pierwszej krańcówki użyj V201 na AP13, `EipInBytes[9]`, bity 0/1 i lampki HOME/WORK. Jej komenda jest na AP14, `EipOutWords[1]`, bity 8/9 (WORK/HOME). Próbę ruchową wykonuj przy spełnionych dopuszczeniach i pustej strefie ruchu. Sprawdź stan przed próbą, po zwolnieniu komendy i przy utracie łączności. [Obsługa ST.2 na HMI](../docs/hmi-instructions.md#panel-112)
