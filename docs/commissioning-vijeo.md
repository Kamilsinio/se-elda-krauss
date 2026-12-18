# Migracja HMI Vijeo Designer 6.3 do jednego toru Manual

Zmiany wprowadź w **HMI Application** w kopii projektu Machine Expert. Zapisz dotychczasową parę PLC/HMI jako wersję do przywrócenia. Nowe PLC i zaktualizowany HMI są parą do wspólnego odbioru.

## 1. Symbole i pola lokalne

1. W Machine Expert wykonaj **Generate Code**. W **Symbol Configuration** zaznacz `GVL_HMI.diManualFrame` z dostępem Read/Write oraz `GVL_HMI.sManualReason`, `GVL_HMI.uiSetupResult` i `GVL_Station.ManualFrameReady` z dostępem Read. Wykonaj ponownie **Generate Code**, potem **Export Symbols to Vijeo-Designer**. W osadzonym Vijeo sprawdź połączenie z aplikacją `KEB1.Application` i zaktualizuj zmienne z eksportu. Zachowaj istniejący driver i adres PLC. [Eksport symboli z Machine Expert](https://www.se.com/uk/en/faqs/FA411965/)
2. Utwórz aliasy skryptowe bez kropek. `ManualFrame` ma wskazywać na `GVL_HMI.diManualFrame` (`DINT`, zapis). `CurrentPanel` wskazuje na istniejący zapis `GVL_HMI.hmiV2.link.uiActivePanel`. `GVL_Station.ManualFrameReady`, `GVL_HMI.sManualReason` i `GVL_HMI.uiSetupResult` służą do odczytu.
3. Utwórz lokalne zmienne całkowite `ManualSeq`, `ManualGroup`, `ManualBase`, `ManualOwner`, wszystkie z wartością początkową `0` i bez zachowania wartości po restarcie. Jedynym zapisem żądania PLC w akcjach niżej jest zapis `ManualFrame`.
4. Zachowaj ogólny heartbeat HMI co 1 s. Lampkę połączenia HMI powiąż z aktualnością heartbeat PLC. Lampkę komunikacji FANUC odczytuj z `GVL_HMI.hmiV2.state.xRobotDataValid`. Gotowość cyklu, HOME i alarm FANUC mają osobne wskazania.
5. Na ekranach Manual wyświetl `GVL_HMI.sManualReason` przy przyciskach. Komunikat `GVL_HMI.hmiV2.link.sDiag` opisuje sesję produkcyjną. Na HOME pokaż go przy funkcjach Auto i uzgadniania produkcji. Przy Reset pokaż `GVL_HMI.hmiV2.permit.resetFaults.sReason`.

## 2. Skrypty obsługi aktywnego ekranu

Poniższe fragmenty wklej w akcje Vijeo. `PANEL`, `GRUPA`, `BAZA` i `KOMENDA` są liczbami z tabeli. Dane w jednym słowie mają kolejność `znacznik * 8388608 + grupa * 1048576 + polecenia`. Znacznik zawija się z `255` do `1`. [Składnia `.getIntValue()` i `.write()` w Vijeo](https://www.se.com/us/en/faqs/FA273120/)

**Otwarcie ekranu** ustawia kontekst i publikuje próbkę neutralną. Dla ekranów spoza tabeli wyzeruj `ManualGroup`, `ManualOwner` i `ManualFrame`, a `CurrentPanel` ustaw na rzeczywisty numer otwieranego ekranu.

```java
CurrentPanel.write(PANEL);
ManualGroup.write(GRUPA);
ManualBase.write(BAZA);
ManualOwner.write(0);
int seq = (ManualSeq.getIntValue() % 255) + 1;
ManualSeq.write(seq);
ManualFrame.write(seq * 8388608 + GRUPA * 1048576 + BAZA);
```

**When Touch** przypisuje polecenie do nowego naciśnięcia. Konflikt kończy żądanie. Ten sam przycisk nigdy nie odzyskuje go samym dalszym trzymaniem.

```java
if (CurrentPanel.getIntValue() == PANEL && ManualGroup.getIntValue() == GRUPA) {
    if (ManualOwner.getIntValue() == 0) {
        ManualOwner.write(KOMENDA);
        int seq = (ManualSeq.getIntValue() % 255) + 1;
        ManualSeq.write(seq);
        ManualFrame.write(seq * 8388608 + GRUPA * 1048576 + BAZA + KOMENDA);
    } else {
        ManualOwner.write(-1);
        ManualFrame.write(0);
    }
}
```

**While Touch** odświeża tylko polecenie należące do tego przycisku na tym ekranie. Potwierdź częstotliwość wykonania na docelowym runtime. Przy nastawie PLC `T#500ms` wyjściowym okresem publikacji do sprawdzenia jest 100 ms.

```java
if (CurrentPanel.getIntValue() == PANEL && ManualGroup.getIntValue() == GRUPA &&
    ManualOwner.getIntValue() == KOMENDA) {
    int seq = (ManualSeq.getIntValue() % 255) + 1;
    ManualSeq.write(seq);
    ManualFrame.write(seq * 8388608 + GRUPA * 1048576 + BAZA + KOMENDA);
}
```

**When Release** kończy polecenie na właściwym ekranie. Akcja okresowa publikuje wtedy próbkę neutralną.

```java
if (CurrentPanel.getIntValue() == PANEL && ManualGroup.getIntValue() == GRUPA) {
    ManualOwner.write(0);
    int seq = (ManualSeq.getIntValue() % 255) + 1;
    ManualSeq.write(seq);
    ManualFrame.write(seq * 8388608 + GRUPA * 1048576 + BAZA);
}
```

**Akcja okresowa** co około 100 ms publikuje wyłącznie próbki neutralne. Przy opuszczeniu ekranu, otwarciu okna modalnego lub zmianie użytkownika wyzeruj `ManualGroup`, `ManualOwner` i `ManualFrame`. Po powrocie wykonaj ponownie akcję otwarcia. Na ekranie 201 uruchom akcję otwarcia z grupą 6 dopiero po wejściu w zakładkę Manual. Powrót do Podglądu zeruje te trzy zmienne i zachowuje `CurrentPanel = 201`.

```java
int group = ManualGroup.getIntValue();
if (group > 0 && ManualOwner.getIntValue() == 0) {
    int seq = (ManualSeq.getIntValue() % 255) + 1;
    ManualSeq.write(seq);
    ManualFrame.write(seq * 8388608 + group * 1048576 + ManualBase.getIntValue());
}
```

## 3. Mapa przycisków

| Ekran | Grupa | Baza | Polecenia `KOMENDA` |
| --- | --- | --- | --- |
| 111 | 1 | 0 | Taśma `1`, M1 `4/8`, M2 `16/32`, M3 `64/128`, M4 `256/512`, M5 `1024/2048` |
| 112 | 2 | 0 | Taśma `1/2`, oś `4/8`, V201 `16/32`, V202 `64/128`, V203 `256/512` |
| 113 | 3 | 0 | Taśma `1`, V301/V302 `4/8`, V303/V304 `16/32` |
| 114 | 4 | 0 | V401 `1/2`, V402 `4/8` |
| 115 | 5 | 0 | V501–V505 to pola 0–4, V509–V513 to pola 5–9. Pomnóż wartość pola przez `4^numer_pola` |
| 201 | 6 | 0 | KF202 `1`, KF203 `4`, KF205 `16`, KF206 `64` |
| 1 | 7 | 0 | Manual `1`, Reset błędów PLC `2` |
| 121–124 | 7 | 4, 8, 12, 16 | Zastosuj `1`, Wczytaj `2` |

Pierwsza liczba pary żąda WORK lub dodatniego kierunku, druga HOME lub ujemnego. Na 115 pole siłownika ma wartość `1` dla WORK i `2` dla HOME. Pole próżni ma `1` dla załączenia, `2` dla wyłączenia, `3` dla przedmuchu. `4^n` oznacza potęgę matematyczną. W skryptach używaj stałych liczbowych albo `1 << (2*n)`.

Usuń akcje zapisujące dawne struktury `GVL_HMI.vijeo.stationManual`, `immManual`, `manual`, ich identyfikatory sesji i liczniki. Usuń warunek `xArmed` z przycisków obsługiwanych przez `diManualFrame`. Na HOME zastąp transakcje `modeManual` i `resetFaults` przyciskami według tabeli. Przycisk Reset na ekranie alarmów 3 zamień na przejście do Resetu na HOME. Ekran 3 nie wysyła żądania resetu. Na 121–124 zachowaj pola edycyjne, wyświetlanie aktywnych wartości i rewizji, a **Zastosuj** i **Wczytaj** przełącz na obraz Manual. `uiSetupResult` pokazuje `0` przed pierwszą operacją, `1` po wykonaniu, `30` przy braku postoju lub limitów oraz `50` przy odrzuceniu nastaw lub rewizji. Przed edycją wczytaj nastawy danego ekranu. Po edycji sprawdź wynik oraz aktualizację aktywnych wartości. Transakcje Auto, zlecenia, ilości ST.5, uzgodnienia i klucza serwisowego KF601 korzystają nadal z istniejących przycisków i identyfikatorów transakcji.

## 4. Próby odbiorowe

1. W symulacji sprawdź neutralne słowo z każdego ekranu, poprawne kierunki oraz zakaz obu kierunków równocześnie. Na HOME sprawdź wybór Manual i Reset bez ARM. Na 121–124 sprawdź Wczytaj, Zastosuj na postoju oraz odmowę dla nieprawidłowego zakresu.
2. Przerwij publikację aktywnego przycisku przy nadal działającym ogólnym heartbeat. `ManualFrameReady` ma zgasnąć, a polecenie wygasnąć. Wznowienie bez zwolnienia przycisku ma pozostać bez ruchu. Powtórz dla zmiany panelu, przełączenia trybu, zatrzymania oraz zaniku zezwolenia.
3. Przed próbą fizyczną odbierz nastawy, ważność sprzętową i reakcje właściwych urządzeń. `GVL_Station.LocalIoHealthy` jest wyliczane z diagnostyki I/O sterownika, a ważność RFR wymaga sprawnego połączenia ATV320 oraz odbioru konfiguracji napędu. W Watch sprawdź źródła `GVL_Station.Inputs.beltsStopped[1..3]`. W dostępnych schematach ustalono komendy taśm, a kanały potwierdzeń postoju pozostają do ustalenia. Potwierdzenie postoju wszystkich trzech taśm jest wymagane dla Resetu PLC i obsługi nastaw. Ruch M1 wymaga postoju taśmy górnej, a ruch V203 wymaga postoju taśmy windy i osi. [Diagnostyka PLC_R w M241](https://ckm-content.se.com/ckmContent/sfc/servlet.shepherd/document/download/069Kj00000aetEYIAY)
4. Odbierz M1, V203 i pozostałe mechanizmy tą samą metodą. Każdy wpis `GVL_Station.ActuatorReaction[1..10]` zatwierdź dla użytych wyjść i faktycznego zachowania ładunku. Wymuś w symulacji brak konfiguracji obcego urządzenia i sprawdź, że ruch dozwolonego mechanizmu pozostaje dostępny. Na stanowisku korzystaj z ekranów HMI oraz monitorowania, a fizyczne próby MCM, S4 i restartu wykonaj zgodnie z uzgodnioną procedurą odbioru.

Jeśli masz odebrane wartości ze starej konfiguracji, przepisz `stationCoilLossPolicy[i]` do `ActuatorReaction[i].onLoss`, `LocalFaultPolicy[i]` do `.onFault` i `ManualRelease[i]` do `.onRelease`. Numeracja to M1–M5, V201, V203, V202, V301/V302, V303/V304. Zatwierdź `.configured` dla każdego sprawdzonego wpisu. Zależne nastawy i potwierdzenia źródeł postoju odbieraj razem z danym mechanizmem.
