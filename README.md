# SE-ELDA-Krauss

Stanowisko paletyzacji detali z wtryskarki Krauss. Obsługuje dwa tryby produkcji, **Pojemniki** i **Blistry**, oraz załadunek, windę, rozładunek i magazyn przekładek.

PLC Schneider Electric M241 steruje transportem, windą ATV320 i pneumatyką chwytaka. Łączy się przez EtherNet/IP z robotem FANUC M-20iD/25 na kontrolerze R-30iB Mate Plus oraz z terminalem Festo CPX-AP-A-EP. Sygnały procesowe wtryskarki przechodzą przez przewodowy EUROMAP 67. Operator uruchamia program robota lokalnie.

## Stan uruchomienia

- **PLC.** Kopia projektu z obsługą serwisową windy i eksportem Vijeo przeszła Generate Code w Machine Expert V2.3 24 listopada 2026. Kompilacja źródeł z późniejszą integracją strefy formy pozostaje do potwierdzenia. [Zakres kompilacji](docs/station-integration.md)
- **Festo.** Wymianę cykliczną i topologię potwierdzono na stanowisku 23 listopada 2026. Weryfikacji wymagają m.in. diagnostyka modułów i zachowanie pneumatyki przy utracie danych. [Festo](FESTO/README.md)
- **FANUC.** Kopia ROBOGUIDE z 30 listopada 2026 zawiera skompilowane programy obu trybów i mapę EtherNet/IP w wirtualnym kontrolerze V9.40P/91. Październikowy backup fizycznego R-30iB Mate Plus wskazuje V9.40P/80. Odbiór fizyczny obejmuje konfigurację, nauczone punkty i współpracę z PLC oraz wtryskarką. [Konfiguracja FANUC–PLC](docs/fanuc-konfiguracja-komunikacji.md)
- **Stanowisko.** Otwarte są powiązania sprzętowe i próby odbiorcze, w tym strefa formy, Stop, recovery i HMI. [Proces i odbiór](docs/station-integration.md)

## Gdzie pracować

| Obszar | Źródło |
| --- | --- |
| Proces, warunki uruchomienia i wymagane próby | [Integracja stacji](docs/station-integration.md) |
| PLC, wejścia i wyjścia | [PRG_Main](Modules/PRG_Main.st), [GVLs](GVLs), [mapa I/O](docs/io-mapping-krauss.csv) |
| FANUC, mapy i zasoby programów | [Katalog FANUC](ROBOT/README.md), [kontrakt sygnałów v2](docs/robot-plc-signals.json) |
| Ekrany, dostęp i eksport symboli | [HMI Vijeo](docs/hmi-instructions.md), [wykaz symboli](docs/hmi-vijeo-symbols.txt) |
| Schematy, arkusze i projekty natywne | [Materiały źródłowe](docs/sources/README.md) |

Przegląd statyczny, zgodność generatorów oraz symulację ST i LS uruchamia `python -B tools/check_plc_release.py`. Kompilacja natywna, import i odbiór sprzętowy mają osobne kryteria. [Zasady pracy](AGENTS.md)
