# SE-ELDA-Krauss

Stanowisko paletyzacji detali z wtryskarki Krauss. Obsługuje dwa tryby produkcji, **Pojemniki** i **Blistry**, oraz załadunek, windę, rozładunek i magazyn przekładek.

PLC Schneider Electric M241 steruje transportem, windą ATV320 i pneumatyką chwytaka. FANUC ARC Mate 120iD na kontrolerze R-30iB Mate Plus wymienia dane procesowe wyłącznie z PLC, przez EtherNet/IP. Fizyczne wejścia i wyjścia procesowe FANUC są niepodłączone. PLC obsługuje też Festo CPX-AP-A-EP przez EtherNet/IP i wtryskarkę Krauss przez przewodowy EUROMAP 67. Operator uruchamia program robota lokalnie.

## Stan uruchomienia

- **PLC i Vijeo.** [Wersja z ograniczoną konfiguracją symboli HMI](outputs/plc-hmi-compact/INSTRUKCJA.md) przeszła Generate Code w Machine Expert V2.3 z wynikiem 0 błędów i 1 ostrzeżenie. [Wersja z pełnym eksportem symboli i potwierdzaniem ramek Manual](outputs/plc-manual-frame-ack/INSTRUKCJA-HMI.md) jest dostępna do diagnostyki i jako kopia odniesienia. Odświeżenie importu kompaktowego w Vijeo i próby fizyczne pozostają do odbioru. [Zakres prób](docs/station-integration.md)
- **Festo.** Wymianę cykliczną i topologię potwierdzono na stanowisku 23 listopada 2026. Weryfikacji wymagają m.in. diagnostyka modułów i zachowanie pneumatyki przy utracie danych. [Festo](festo-remote-io/README.md)
- **FANUC.** Fizyczny backup `bcp-rob-20261217-1025` potwierdza V9.40P/80, mapę EtherNet/IP i przypisania rack 34. Odbiór fizyczny obejmuje przejścia statusów, nauczone punkty i współpracę z PLC oraz wtryskarką. [Konfiguracja FANUC–PLC](docs/fanuc-konfiguracja-komunikacji.md)
- **Stanowisko.** Otwarte są powiązania sprzętowe i próby odbiorcze, w tym strefa formy, Stop, recovery i HMI. [Proces i odbiór](docs/station-integration.md)

## Mapa repozytorium

| Katalog | Zawartość |
| --- | --- |
| [`MachineExpert/`](MachineExpert/) | Źródła PLC. `Programs/` zawiera [PRG_Main](MachineExpert/Programs/PRG_Main.st) i programy odczytu i zapisu I/O. `GVLs/` zawiera zmienne globalne i typy RAW, a `Modules/` bloki FB i ich `DUTs/`. |
| [`fanuc-robot/`](fanuc-robot/README.md) | Programy LIVE w `COMM/`, `BG/`, `BOX/` i `TRAY/`, wspólne zasoby w `COMMON/`, pakiet testowy w `TEST/`, konfiguracja w `SETUP/`, kopie kontrolerów w `bcp/` i materiały robota w `docs/`. |
| [`festo-remote-io/`](festo-remote-io/README.md) | Mapa wyspy CPX-AP-A-EP i eksporty assembly I/O. |
| [`atv320-inverter/`](atv320-inverter/) | Katalog napędu windy ATV320. Logika PLC napędu jest w `MachineExpert/Modules/`. |
| [`docs/`](docs/) | [Integracja i odbiór](docs/station-integration.md), [mapa I/O](docs/io-mapping-krauss.csv), [kontrakt FANUC](docs/robot-plc-signals.json), [HMI Vijeo](docs/hmi-instructions.md) i instrukcje uruchomienia. |
| [`info-from-client/`](info-from-client/) i [`photos/`](photos/) | Materiały klienta i zdjęcia stanowiska. Pochodzenie materiałów opisuje [katalog źródeł](docs/sources/README.md). |
| [`tools/`](tools/), [`outputs/`](outputs/) i `.github/` | Generatory, kontrole offline, zapisane wyniki i artefakty oraz automatyzacja kontroli. |

W `outputs/` są aktualne wersje rozruchowe PLC i HMI, instrukcje oraz dowody kompilacji. Wcześniejsze wersje, w tym GAP-05 BOX, serwis windy i próby Manual, można odtworzyć z historii Git do commita `3aa3bf2`. Pliki generowane przez edytor, katalogi robocze i zależności pozostają poza repozytorium.

## Adresacja IP stanowiska

| Urządzenie | Adres IP |
| --- | --- |
| PLC Schneider M241 | `10.0.1.1` |
| HMI Vijeo | `10.0.1.11` |
| Robot FANUC | `10.0.1.21` |
| Falownik ATV320 | `10.0.1.31` |
| Wyspa Festo CPX-AP-A-EP | `10.0.1.41` |

Maska podsieci to **`/16` (`255.255.0.0`)**, a brama to **`10.0.0.200`**. [Uruchomienie EtherNet/IP](docs/fanuc-konfiguracja-komunikacji.md#ethernetip)

Przegląd statyczny, zgodność generatorów oraz symulację ST i LS uruchamia `python -B tools/check_plc_release.py`. Kompilacja natywna, import i odbiór sprzętowy mają osobne kryteria. [Zasady pracy](AGENTS.md)
