# FANUC Krauss — konfiguracja z backupu bez KAREL-a

[DIOCFGSV.IO](DIOCFGSV.IO) jest plikiem **do próby w odizolowanej celi ROBOGUIDE**. Powstał z [fizycznego backupu z 16.12.2026, 16:10](../../bcp/bcp-rob-20261216-1610/summary.dg#L1298), V9.40P/80. KConVars V9.40-1 odczytał wynik po zmianie. Sprawdzono wszystkich 250 adresów logicznych `89/1`, szerokości grup, brak nakładania portów w ramach każdego kierunku oraz zachowanie 50 istniejących opisów. Import i restart VRC oraz próby fizyczne są do odbioru.

Backup fizyczny `1732` ma poprawną mapę `89/1` i sześć przypisań rack 34 w stanie `ACTIV`. Ten wcześniejszy plik VRC zawiera mapę `89/1` bez tych sześciu wpisów. [Aktualny stan i tabela przypisań](../../BG/README.md#odczyt-backupu-fizycznego-z-16122026)

## Zakres zmian w pliku I/O

| Sygnał | Backup fizyczny | Do próby |
|---|---|---|
| `DI[121–248]` | Wspólny zakres z `DI[249]` od `89/1/1` | `DI[121–248]` od `89/1/1` |
| `DI[249]` `SPACE_ENTRY` | `89/1/129`, pierwszy bit `GI[1]` | Osobny wiersz `89/1/577` |
| `DO[185]` `SPACE_CLEAR` | Brak przypisania | Osobny wiersz `89/1/513` |

Plik zawiera też 229 krótkich opisów sygnałów procesowych. Źródłem nazw jest katalog LIVE. Dla `DO[185]` użyto `StrefaWolna`. Zapis UOP i pozostałe przypisania spoza `89/1` pochodzą z fizycznego backupu. [Katalog opisów](../../COMM/descriptions.csv) · [Mapa procesu](../../COMM/mapping.csv) · [Strefa formy](../../../docs/lista-io-plc-fanuc.md#forma-i-space-function)

## Wczytanie i odbiór

1. W odizolowanej celi utworzonej z fizycznego backupu wybierz osobno `DIOCFGSV.IO` przez `MENU → FILE → LOAD`. Wykonaj Cold Start albo cykl zasilania wirtualnego kontrolera. Sprawdź `I/O → Digital / Group → CONFIG` oraz UOP i porównaj nowy `SUMMARY.DG` z [mapą docelową](../../../docs/fanuc-konfiguracja-komunikacji.md#mapa-io-i-kraussio). [FANUC B-83284PL/09, §8.5.2](https://robochallenge.pl/wp-content/uploads/2025/02/FANUC_instrukcja_operatora.pdf#page=540)
2. Przed przeniesieniem na robota porównaj świeży backup z [plikiem bazowym](../../bcp/bcp-rob-20261216-1610/diocfgsv.io). Wczytanie `DIOCFGSV.IO` zastępuje mapę i komentarze I/O. Fizyczny backup z 16.12 ma już po 40 słów w obu kierunkach w `SYSEIP.SV`, `$EIP_CFG.$KEEP_IO_ADP = FALSE` i `$IO_AUTO_CFG = FALSE`. `$IO_AUTO_UOP = TRUE`, więc po restarcie sprawdź także przypisania UOP. Na stanowisku potwierdź `RUNNING`, ważność danych i działanie obu bitów przy włączonym skanerze. [FANUC B-82854EN/02, §6.3](https://studylib.net/doc/27278184/fanuc-ethernet-ip)

## Rejestry liczbowe i pozycyjne

Krótka nazwa widoczna przy `R[n]` lub `PR[n]` to komentarz rejestru. Pełne opisy przeznaczenia są w katalogach projektu.

- `NUMREG.VR` i `POSREG.VR` odtwarzają odpowiednio komentarze i wartości `R` oraz komentarze i pozycje `PR`. Tekstowe `NUMREG.VA` i `POSREG.VA` uzyskano z istniejących plików przez KConVars V9.40-1. Ta wersja narzędzia przyjmuje `.VR` i `.IO` do odczytu i odrzuca `.VA` jako wejście.
- Backup fizyczny potwierdza **400 `R` i 115 `PR` w G1**. Wszystkie 313 etykiet `R` z katalogów LIVE są zgodne. Wśród 90 etykiet `PR` brakuje dwóch. Wpisz `TP5` w `PR[5]` oraz `BP44` w `PR[44]` przez `DATA → Position Reg` lub Comment Tool. `PR[5]` wymaga nauczenia. `PR[44]` ma zapisaną pozycję do odbioru. Po zmianie etykiet wyeksportuj `POSREG.VR` z tej samej kopii. [FANUC Comment Tool](https://techtransfer.fanucamerica.com/tech-transfer/browser-robot-tools)
- [Zestawienie PR według programu](rejestry-do-sprawdzenia.csv) pokazuje, czy `POSREG.VR` z 16.12.2026, 16:10 zawiera współrzędne danego punktu. `Zapisane` oznacza współrzędne obecne w kopii. `Brak w backupie` oznacza pusty rejestr w tej kopii. Punkt obliczany przez program może mieć pusty rejestr przed wykonaniem programu.
- Generator używa domyślnego `UNTAUGHT` w plikach `points.csv` dla PR wymagających nauczenia. Generator nie odczytuje banku PR kontrolera. W zestawieniu 22 zapisane punkty BOX mają dalszy krok `Do odbioru na stanowisku`. Źródłem opisów są [katalog wspólny](../../COMMON/descriptions.csv) i [komunikacyjny](../../COMM/descriptions.csv). Wczytanie `POSREG.VR` przenosi również współrzędne punktów. Wczytanie `NUMREG.VR` przenosi również wartości procesu.

## Powiązania wymagające osobnego odbioru

Backup `1732` potwierdza osobne `DO[201–206]`, aktywne przypisania rack 34 i próbkę T1. Do odbioru pozostają pozostałe przejścia trybów, symulacji i diagnostyki E-STOP. HOME, Space Function, kondycja skanera oraz reakcje po zatrzymaniu i utracie komunikacji wymagają prób na docelowym stanowisku. [Powiązania BG](../../BG/README.md#odczyt-backupu-fizycznego-z-16122026) · [Warunki odbioru](../../../docs/station-integration.md#stan-integracji-i-warunki-odbioru)

Konfiguracja przez plik zastępuje `KRIO_CHK` i `KRIO_APL` w procedurze I/O. Bieżące programy LIVE korzystają w czasie pracy z monitora `KRSTAT` do ustalenia stanów `MAIN_BOX` i `MAIN_TRAY`. Wariant produkcyjny bez KAREL-a wymaga zweryfikowanego źródła stanów obu zadań, włącznie z PAUSE i ABORT. [Monitor zadań w bieżącym projekcie](../../BG/README.md#monitor-krstat)
