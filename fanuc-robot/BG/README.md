# FANUC BG Logic

| Program | Funkcja |
|---|---|
| [BG_PLC](BG_PLC.LS) | Odczyt DI/GI v2 i natywnych statusów, wybór MAIN, synchronizacja, przedmuch startowy, nadzór kanałów, zapis DO/GO i heartbeat. |
| [BG_GUARD](BG_GUARD.LS) | Blokady ruchu i procesu, utrata sesji lub programu, stan ładunku i alarm aplikacji. |

W `MENU → SETUP → [TYPE] → BG Logic` wpisz oba programy w trybie `Normal`. `BG_PLC` sam uruchamia obsługę łącza. `R[142]` wskazuje ukończony skan komunikacji, `R[146]` skan nadzoru. Wartości `R[136–139]` w surowych tickach `$FAST_CLOCK` są nastawami programu i wymagają pomiaru na docelowym kontrolerze. [Instrukcja uruchomienia](../../docs/instrukcja-uruchomienia-plc-fanuc.md)

## Statusy kontrolera

| Sygnał | Źródło |
|---|---|
| AUTO, T1, T2 | `F[432–434]`. Przy sprzecznych stanach żaden tryb nie jest ważny. |
| Symulacja wejść i wyjść | `F[435–436]`. |
| SYSRDY, PROGRUN, PAUSED, FAULT, TPENBL | `DO[102/103/104/106/108]` z przypisań UOP, rack 48, slot 1. |
| E‑STOP diagnostyczny | `$MOR.$SAFETY_STAT`, próbka `R[367]`. |
| HOME | `$REFPOS1[1].$ENABLED` i `$REFPOS1[1].$ATPERCH` → `F[425]` → `DO[156]`. |
| SPACE_ENTRY | `DI[249]` → `F[444]`, EtherNet/IP `89/1/577`. |

`R[331]` przechowuje właściciela kontekstu. Bieżące PROGRUN/PAUSED jest interpretowane wraz z wyborem zgłoszonym na początku MAIN. Gdy oba UOP zgasną, BG usuwa zgłoszenie uruchomienia. Przy odbiorze sprawdź oba MAIN w CALL, WAIT, pauzie, po ABORT, po zakończeniu oraz przy uruchomieniu makr. `F[403]` informuje o kompletności źródeł w tym pakiecie. Ważność sesji sprawdzaj w `F[745]` i po obu heartbeat. [Źródła w generatorze](../../tools/fanuc_bg.py)

## Najnowszy backup fizyczny

W katalogu `bcp-rob-20261217-1025` raport podaje V9.40P/80, model ARC Mate 120iD i w próbce `DO[102]=ON`, `DO[103/104/106]=OFF`, `DO[108]=ON`. Raport odnotowuje `Hand Broken=TRUE`. Przed ruchem trzeba sprawdzić konfigurację DCS i obwód HBK. Przejścia sygnałów i czasy BG wymagają próby na kontrolerze. [Raport robota](../bcp/bcp-rob-20261217-1025/summary.dg) · [Raport DCS](../bcp/bcp-rob-20261217-1025/dcsvrfy.dg) · [Metadane backupu](../bcp/bcp-rob-20261217-1025/backdate.dt)
