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

1. W lokalnym trybie ręcznym wybierz `SELECT → KRIO_CHK → ENTER`. Ustaw kursor na pierwszej linii. Uruchom program lokalnie przez `SHIFT + FWD` przy spełnionych warunkach pracy na pendancie. Wynik zobaczysz na linii komunikatów oraz w `MENU → USER` (`TPDISPLAY`). Bez wywołania z argumentem zapisu `KRAUSSIO` działa w trybie odczytu.
2. `AUDIT OK - MISSING n` oznacza gotowość mapy do dopisania `n` pozycji. Dla mapy z październikowego backupu, po zmianie rozmiaru adaptera przy zachowanych przypisaniach, oczekiwany wynik to **120** (64 DI i 56 grup). `MAP OK - 248 ITEMS` oznacza, że cała mapa jest już wpisana. Przed zapisem zweryfikuj wynik z ekranami `Digital → CONFIG` i `Group → CONFIG`.
3. Przy poprawnym odczycie wybierz `SELECT → KRIO_APL → ENTER` i uruchom z pierwszej linii przez `SHIFT + FWD`. Program ponawia audyt przed pierwszym zapisem. `WRITTEN n - CYCLE POWER` oznacza zapis oczekujący na restart.
4. W ROBOGUIDE wykonaj `Robot → Restart Controller → Cycle Power`. Na fizycznej jednostce użyj uzgodnionej procedury restartu. FANUC opisuje, że pierwsze uruchomienie po zmianie przypisań wyłącza wszystkie wyjścia. Uwzględnij reakcję podciśnienia i osprzętu. [FANUC Basic Function, §3.1](https://www.robochallenge.pl/wp-content/uploads/2023/09/R-30iB_Plus_basic_operator_manual_B-83284EN_10-5.pdf)
5. Uruchom `KRIO_CHK` ponownie. Wymagany wynik to `MAP OK - 248 ITEMS`. Wróć do `MENU → I/O → Digital / Group → F2 [CONFIG]`, sprawdź `ACTIV` i brak symulacji. Przeprowadź próbę z PLC i zachowaj nowy `DIOCFGSV.IO` przez `I/O → Digital → FCTN → Save`. Szczegóły prób i zapisu są w instrukcji głównej. [Próba komunikacji i backup](../../docs/fanuc-konfiguracja-komunikacji.md)

| Komunikat | Co sprawdzić |
|---|---|
| `CONFLICT DI[n]` / `DO[n]` / `GI[n]` / `GO[n]` | Dany numer istnieje z innym rack, slot, portem lub szerokością. Szczegóły są w `MENU → USER`. Zachowaj przypisanie, dopóki nie ustalisz jego właściciela. |
| `SLOT IN USE ...` | Inne standardowe I/O zajmuje rack 89, slot 1. Sprawdź, czy to autoprzydział i czy wskazany sygnał ma inne użycie. |
| `INDEX`, `SIM READ`, `MODE READ` lub `GET` | Natywny odczyt wskazał błąd. Zapisz typ sygnału, numer oraz kod. Zweryfikuj numer w odpowiednim monitorze I/O. |
| `SIM ACTIVE` lub `MODE` | Wskazana pozycja ma symulację albo niezerowy tryb polaryzacji lub pary wyjść. Sprawdź ustawienie w szczegółach I/O. |
| `SET FAILED - WRITTEN n` | W `MENU → USER` odczytaj wcześniejszą linię `SET` z numerem i statusem. Wpisy zapisane przed błędem mogą być oczekujące. Utrzymaj zatrzymane stanowisko. Porównaj mapę i zdecyduj o dokończeniu braków po ponownym audycie albo przywróć `DIOCFGSV.IO` zapisany na tej jednostce przed próbą i zrestartuj. |

## Wersja pakietu i odtworzenie kompilacji

W repozytorium jest plik skompilowany przez lokalny KTRANS V9.40. Kompilacja sprawdza źródło i typy wywołań. Odbiór działania samego `GET_PORT_ASG` i zapisu na kontrolerze V9.40P/80 wymaga wykonania prób z §3 na kopii celi.

```powershell
Set-Location ROBOT/SETUP
& 'C:\PROGRA~2\FANUC\WinOLPC\bin\ktrans.exe' /ver V9.40-1 KRAUSSIO.KL
```

KTRANS tworzy `kraussio.pc` w tym samym katalogu. Z poziomu projektu ROBOGUIDE można też użyć `Cell Browser → Files → prawy klik na .KL → Build` na VRC o odpowiedniej rewizji. [FANUC KAREL Reference, `GET_PORT_ASG` i `SET_PORT_ASG`](https://www.mroelectric.com/static/app/product/pdfs/A05B-2518-C204-EMH.pdf)
