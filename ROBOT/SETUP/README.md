# KRAUSSIO — konfiguracja mapy EtherNet/IP v2

Pakiet dla R-30iB Mate Plus V9.40 i celi `krauss-robot-test`. Program konfiguruje standardowe przypisania I/O adaptera w **rack 89, slot 1**.

| Plik | Zastosowanie |
|---|---|
| [kraussio.pc](kraussio.pc) | Skompilowany program KAREL do wczytania. Na pendancie widoczny jako `KRAUSSIO`. |
| [KRAUSSIO.KL](KRAUSSIO.KL) | Źródło programu. |
| [KRIO_CHK.LS](KRIO_CHK.LS) | Program TP uruchamiający audyt lub odczyt po restarcie. |
| [KRIO_APL.LS](KRIO_APL.LS) | Program TP uruchamiający audyt i zapis brakujących przypisań. |

| Typ | Numery logiczne | Początki portów adaptera | Szerokość |
|---|---|---|---:|
| DI | 121–248 | 1–128 | 1 |
| DO | 121–184 | 1–64 | 1 |
| GI | 1–28 | 129, 145, …, 561 | 16 |
| GO | 1–28 | 65, 81, …, 497 | 16 |

Program uznaje istniejące dokładne przypisania i dopisuje brakujące. Wykrywa sprzeczne przypisania docelowe, użycie tego slotu przez inne standardowe DI/DO, GI/GO lub UOP i nieoczekiwane błędy odczytu. Odczyt obejmuje 8192 pozycji w każdym banku cyfrowym, 512 w każdym banku grupowym i 256 w każdym banku UOP. Przy niepotwierdzonej alokacji pierwsze uruchomienie zawsze przeznacz na audyt. [Mapa projektu](../COMM/mapping.csv)

IP, rozmiar adaptera, ustawienia SYSTEM, HOME i Space Function ustawia się oddzielnie. Instrukcja konfiguracji zawiera odpowiednie ścieżki. [Konfiguracja FANUC–PLC](../../docs/fanuc-konfiguracja-komunikacji.md)

## 1. Przygotuj kopię celi i adapter

1. Zapisz backup celi `krauss-robot-test` i pracuj na kopii. Na kontrolerze fizycznym zachowaj backup `All of above`, w tym `DIOCFGSV.IO`. Przed próbą zatrzymaj oba main, serwis `PLC_SVC` i trzy BG. Na stanowisku zablokuj możliwość ruchu wyposażenia i zamknięcia formy na czas zmiany oraz restartu.
2. `MENU → I/O → F1 [TYPE] → EtherNet/IP`. W wierszu `Connection1` sprawdź `ADP`. W `Description → F4 [CONFIG]` sprawdź `Input Size (words) = 40` i `Output Size (words) = 40`. Jeśli startujesz od kopii fizycznej z października, adapter pracował z 8 bajtami na kierunek. Ustaw 40 słów zgodnie z instrukcją główną i zastosuj nastawę restartem przed audytem.
3. W `I/O → Digital` potwierdź dostępność DI248 i DO184. W `I/O → Group` sprawdź GI28 i GO28. Skontroluj brak wymuszeń oraz wpływ automatycznego przypisania I/O po restarcie. [FANUC EtherNet/IP, §6.2](../../docs/fanuc-konfiguracja-komunikacji.md#41-fanuc-jako-adapter)

## 2. Wczytaj pliki

1. Do ROBOGUIDE skopiuj `kraussio.pc`, `KRIO_CHK.LS` i `KRIO_APL.LS` do katalogu `Robot_1/MC` w kopii celi. Na fizyczny kontroler użyj pendrive'a z tymi samymi plikami, po odbiorze na zgodnym VRC.
2. Na pendancie wybierz `MENU → FILE → F5 [UTIL] → Set Device`. W ROBOGUIDE wybierz `MC:`, a na robocie odpowiednio `UD1:` lub `UT1:`.
3. Wybierz `F2 [DIR] → *.PC` albo `*.*`. Zaznacz `KRAUSSIO.PC`, wybierz `[LOAD]` i potwierdź `[YES]`. Ładuj pojedynczy plik z listy.
4. Wróć do listy plików i wczytaj `KRIO_CHK.LS`, a potem `KRIO_APL.LS` przez `[LOAD]`. Loader ASCII musi być dostępny na danym kontrolerze. W przypadku jego braku utwórz na pendancie dwa jednoliniowe programy TP z maską grup `*,*,*,*,*`. W `[INST] → CALL` wybierz `KRAUSSIO` i wpisz całkowity argument `0` w `KRIO_CHK` oraz `24089` w `KRIO_APL`. Dokumentacja FANUC opisuje wczytywanie plików i wywołanie KAREL z TP. [FANUC Basic Function, rozdział 8](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf) · [FANUC KAREL Reference, `GET_TPE_PRM`](https://www.mroelectric.com/static/app/product/pdfs/A05B-2518-C204-EMH.pdf)

## 3. Audyt, zapis i ponowny odczyt

1. W lokalnym trybie ręcznym wybierz `SELECT → KRIO_CHK → ENTER`. W głównym oknie edytora ustaw kursor na pierwszej linii. Uruchom program lokalnie przez `SHIFT + FWD` przy spełnionych warunkach pracy na pendancie. Wynik zobaczysz na linii komunikatów oraz w `MENU → USER` (`TPDISPLAY`), pod nagłówkiem `KRAUSS IO V2 R4 - AUDIT`. Bez wywołania z argumentem zapisu `KRAUSSIO` działa w trybie odczytu.
2. `AUDIT OK - MISSING n` oznacza gotowość mapy do dopisania `n` pozycji. Dla mapy z październikowego backupu, po zmianie rozmiaru adaptera przy zachowanych przypisaniach, oczekiwany wynik to **120** (64 DI i 56 grup). `MAP OK - 248 ITEMS` oznacza, że cała mapa jest już wpisana. Przed zapisem zweryfikuj wynik z ekranami `Digital → CONFIG` i `Group → CONFIG`.
3. Przy poprawnym odczycie wybierz `SELECT → KRIO_APL → ENTER` i uruchom z pierwszej linii przez `SHIFT + FWD`. Program ponawia audyt przed pierwszym zapisem. `WRITTEN n - CYCLE POWER` oznacza zapis oczekujący na restart.
4. W ROBOGUIDE wykonaj `Robot → Restart Controller → Cycle Power`. Na fizycznej jednostce użyj uzgodnionej procedury restartu. FANUC opisuje, że pierwsze uruchomienie po zmianie przypisań wyłącza wszystkie wyjścia. Uwzględnij reakcję podciśnienia i osprzętu. [FANUC Basic Function, §3.1](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf)
5. Uruchom `KRIO_CHK` ponownie. Wymagany wynik to `MAP OK - 248 ITEMS`. Wróć do `MENU → I/O → Digital / Group → F2 [CONFIG]`, sprawdź `ACTIV` i brak symulacji. Przeprowadź próbę z PLC i zachowaj nowy `DIOCFGSV.IO` przez `I/O → Digital → FCTN → Save`. Szczegóły prób i zapisu są w instrukcji głównej. [Próba komunikacji i backup](../../docs/fanuc-konfiguracja-komunikacji.md)

| Komunikat | Co sprawdzić |
|---|---|
| `GET DI[1] status=13042` | `PRIO-042` oznacza brak przypisania. Jeżeli `DI[1]` jest `UNASG`, wczytaj aktualny `kraussio.pc` i ponów `KRIO_CHK`. Oba wywołania TP korzystają z tego samego programu KAREL. |
| `INDEX DI[121] status=13030` | `PRIO-030` oznacza brak nazwy sygnału. Wczytaj aktualny `kraussio.pc`. Audyt odczytuje przypisanie niezależnie od komentarza. [FANUC KAREL Reference, §A.8.5](https://www.mroelectric.com/static/app/product/pdfs/A05B-2518-C204-EMH.pdf#page=470) |
| `SIM READ GI[1] status=13023` lub ten sam status dla GO | `PRIO-023` oznacza brak portów danego typu. Jeśli grupa jest wolna w `Group → CONFIG`, wczytaj `kraussio.pc` (r4) i ponów `KRIO_CHK`. R4 uwzględnia ten status przy wolnych grupach przed ich przypisaniem. [FANUC Error Code Manual](https://studylib.net/doc/25683534/pdfslide.net-alarmas-fanuc) |
| `CONFLICT DI[n]` / `DO[n]` / `GI[n]` / `GO[n]` | Dany numer istnieje z innym rack, slot, portem lub szerokością. Szczegóły są w `MENU → USER`. Zachowaj przypisanie, dopóki nie ustalisz jego właściciela. |
| `SLOT IN USE ...` | Inne standardowe I/O zajmuje rack 89, slot 1. Sprawdź, czy to autoprzydział i czy wskazany sygnał ma inne użycie. |
| `INDEX`, `SIM READ`, `MODE READ` lub `GET` | Natywny odczyt wskazał błąd. Zapisz typ sygnału, numer oraz kod. Zweryfikuj numer w odpowiednim monitorze I/O. |
| `SIM ACTIVE` lub `MODE` | Wskazana pozycja ma symulację albo niezerowy tryb polaryzacji lub pary wyjść. Sprawdź ustawienie w szczegółach I/O. |
| `SET FAILED - WRITTEN n` | W `MENU → USER` odczytaj wcześniejszą linię `SET` z numerem i statusem. Wpisy zapisane przed błędem mogą być oczekujące. Utrzymaj zatrzymane stanowisko. Porównaj mapę i zdecyduj o dokończeniu braków po ponownym audycie albo przywróć `DIOCFGSV.IO` zapisany na tej jednostce przed próbą i zrestartuj. |

### Nadmiarowe DI i DO na racku 89 w kopii celi

Zakresy `DI/DO[121–512]` na `89/1/1` mogą też występować jako dwa wiersze `121–184` i `185–512`. W obu układach `DI[249]` zajmuje port 129 przeznaczony dla `GI[1]`, a `DO[185]` zajmuje port 65 przeznaczony dla `GO[1]`.

1. Po zapisaniu backupu i sprawdzeniu użycia zakresów otwórz `MENU → SYSTEM → F1 [TYPE] → Variables`. Na kopii celi zapisz bieżącą wartość `$IO_AUTO_CFG` i ustaw `FALSE` przed restartem, żeby autoprzydział nie odtworzył pełnych zakresów. [FANUC EtherNet/IP, §6.1–6.2](https://studylib.net/doc/27278184/fanuc-ethernet-ip)
2. W `Digital → CONFIG` przy scalonych wierszach zaznacz odpowiednio `DI[121–512]` i `DO[121–512]`, użyj `F4 [DELETE]` i potwierdź. Na zwolnionych wierszach wpisz w kolumnie `RANGE` odpowiednio `DI[121–248]` i `DO[121–184]`. Dla obu ustaw `RACK 89`, `SLOT 1`, `START 1`. Przy oddzielnych wierszach `185–512` usuń tylko te wiersze i pozostaw `DI/DO[121–184]` na `89/1/1`. Zachowaj przypisania na racku 48. [FANUC Basic Function, §3.1](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf#page=65)
3. Wykonaj `Cycle Power`, sprawdź zakresy w `Digital → CONFIG` i uruchom `KRIO_CHK`. Przy wolnych `GI/GO[1–28]` oczekuj `AUDIT OK - MISSING 56`, jeśli wpisano pełną mapę DI/DO, albo `AUDIT OK - MISSING 120`, jeśli do uzupełnienia pozostało też `DI[185–248]`. Po poprawnym audycie wróć do kroku 3.3.

Jeśli po `KRIO_APL` i restarcie raport pokazuje już wszystkie 28 GI i 28 GO, sprawdź dokładny `START` na wierszach cyfrowych. W `krauss-robot-test` po pierwszym restarcie pojawiły się `DI[249–312]` na `89/1/577` oraz `DO[185–312]` na `89/1/513`. To przypisania portów rezerwowych v2. Potwierdź `$IO_AUTO_CFG = FALSE`, usuń przez `F4 [DELETE]` tylko te dwa wiersze z rezerwą i wykonaj `Cycle Power`. Przy zachowanej pełnej mapie kolejnym krokiem jest `KRIO_CHK` z oczekiwanym `MAP OK - 248 ITEMS`, a potem zapis `DIOCFGSV.IO`.

## Wersja pakietu i odtworzenie kompilacji

W repozytorium jest plik skompilowany przez lokalny KTRANS V9.40. W `krauss-robot-test` na V9.40P/91 raport `IOCONFIG.DG` po zapisie r4 potwierdził wszystkie 248 docelowych pozycji. Odnotował też dodatkowe przypisania portów rezerwowych. Końcowy audyt wymaga ponownego odczytu po zwolnieniu tych portów.

```powershell
Set-Location ROBOT/SETUP
& 'C:\PROGRA~2\FANUC\WinOLPC\bin\ktrans.exe' /ver V9.40-1 KRAUSSIO.KL
```

KTRANS tworzy `kraussio.pc` w tym samym katalogu. Z poziomu projektu ROBOGUIDE można też użyć `Cell Browser → Files → prawy klik na .KL → Build` na VRC o odpowiedniej rewizji. [FANUC KAREL Reference, `GET_PORT_ASG` i `SET_PORT_ASG`](https://www.mroelectric.com/static/app/product/pdfs/A05B-2518-C204-EMH.pdf)
