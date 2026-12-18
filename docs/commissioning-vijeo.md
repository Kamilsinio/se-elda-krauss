# Commissioning Vijeo 6.3 — uruchomienie Manual

Projekt `plc_soft` / HMIG2U_HMIDT351, import `_SoM.KEB1.Application.`. Numery i nazwy `Commutateur` pochodzą z rzeczywistego HMI (raport `xref.xml` i wygenerowany runtime z 17 grudnia 2026). Zmieniamy wyłącznie istniejące przyciski ręczne, Reset PLC i Wczytaj/Zastosuj. Wykorzystujemy dotychczasowe ekrany, heartbeat, pola edycji i nawigację. Trzy dodatkowe funkcje wymagające transakcji są na końcu, do uruchomienia wtedy, gdy są potrzebne.

**Stan otwartego edytora Vijeo:** akcję HOME On Open poprawiono, utworzono `ManualPanel`, `ManualTouch`, `ManualSeen` oraz dodano akcję `Manual_100ms` (Periodic 0.1 s). Skonfigurowano również wszystkie trzy akcje przycisku Manual (`Commutateur01`) na HOME. Wszystkie pięć skryptów przeszło natywne Validate z wynikiem „No Script Error”. Gdy kontynuujesz w tym samym otwartym projekcie, pomiń powtórzenie tych kroków. Zmiany oczekują na zapis projektu. Pozostałe akcje przycisków w rozdziale 3 są gotowe do wklejenia.

| Szybkie przejście | Ekrany |
| --- | --- |
| [Przygotowanie](#1-przygotowanie) i [jedna akcja globalna](#2-wspólna-akcja-manual) | Konfiguracja jednorazowa |
| HOME i ALARMY | [1 HOME](#panel-1), [3 ALARMY](#panel-3) |
| ST.1–ST.5 | [111](#panel-111), [112](#panel-112), [113](#panel-113), [114](#panel-114), [115](#panel-115) |
| EUROMAP | [201](#panel-201) |
| Nastawy | [121](#panel-121), [122](#panel-122), [123](#panel-123), [124](#panel-124) |
| [KF601, współpraca z robotem i Auto](#4-funkcje-wymagające-sesji) | Dopiero przy potrzebie użycia |
| [Odbiór](#5-kolejność-uruchomienia) | Próby i blokady |

## 1. Przygotowanie

1. Pracuj w kopii pary PLC/HMI. Aktualny projekt `plc_soft` w Machine Expert ma już wyeksportowany `GVL_HMI.diManualFrame`. Do tej wersji commissioningu zmiana PLC obejmuje tylko [FB_VijeoRead](../MachineExpert/Modules/Vijeo/FB_VijeoRead.st) i [FB_StationController](../MachineExpert/Modules/StationController/FB_StationController.st) dla obsługi Reset na HOME i ALARMY. Zaktualizuj te dwa bloki w kopii aplikacji, następnie wykonaj **Generate Code**, w **Symbol Configuration** oznacz `GVL_HMI` i jedynie wymagane symbole `GVL_Robot` oraz `GVL_Station` według [wykazu](hmi-vijeo-symbols.md). Dla struktur wybierz wymagane pola w **Members**. Ustaw `diManualFrame` Read/Write, `sManualReason`, `uiSetupResult`, `GVL_Station.ManualFrameReady` Read. Ponownie Generate Code → **Export Symbols to Vijeo-Designer**.
2. W Vijeo **Variables → Import Variables From SoMachine…**. Zachowaj istniejący driver i adres PLC. W aktualnym Vijeo prefiks to `_SoM.KEB1.Application.`. W razie problemu w edytorze wybierz **Insert → Variable…** (Ctrl+Shift+I) i sprawdź nazwę.
3. W **Variables** sprawdź istniejące lokalne DINT: `ManualSeq`, `ManualGroup`, `ManualBase`, `ManualOwner`. Dodaj `ManualPanel`, `ManualTouch`, `ManualSeen` (Internal DINT). Wszystkie początkowo 0, bez retencji. Włącz widok System Variables i sprawdź `_CurPanelID`. `ManualOwner` przechowuje pełny kod grupy/polecenia, -1 oznacza konflikt albo przerwę. `ManualTouch` licznik rzeczywistych zdarzeń dotyku, `ManualSeen` ostatnie przetworzone zdarzenie.
4. Pozostaw oryginalną globalną akcję **Heartbeat, Periodic 1 s, Word Add 1**. Jest już skonfigurowana w projekcie. Nie dodawaj drugiego heartbeat.
5. W otwartej akcji **HOME → Panel Actions → On Open** wklej poniższe dwie linie zamiast niedokończonego skryptu zawierającego `ConfirmCode`. Kliknij Validate → Add/Apply → Finish. Jeżeli nie masz tej akcji, wspólny skrypt w następnym rozdziale wystarczy.


```java
ManualOwner.write(0);
_SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
```


Pozostałe ekrany korzystają ze wspólnej akcji, która rozpoznaje rzeczywiście wyświetlony panel. Pozostaw ich przyciski nawigacyjne w dotychczasowym trybie **Panel → Change Panel**. Nie konstruuj dodatkowych akcji On Open.

## 2. Wspólna akcja Manual

1. Navigator → Project → Actions → New Action. Wybierz **Periodic**, Frequency `0.1` s, HMI Runtime.
2. Nazwij akcję `Manual_100ms`, wybierz **Script → New Script** i wklej cały blok.
3. Validate → Add → Finish. Działanie: akcja synchronizuje numer panelu, odświeża neutralną próbkę i publikuje ruch wyłącznie po nowym zdarzeniu dotyku właściwego przycisku. Jeżeli `While Touch` przestanie dostarczać zdarzenia, obraz aktywny przestaje być odświeżany i PLC wycofuje żądanie. Po błędzie/konflikcie potrzebne jest zwolnienie i nowy nacisk.


```java
int p = _CurPanelID.getIntValue();
int group = 0;
int base = 0;
if (p >= 111 && p <= 115) group = p - 110;
if (p == 201) group = 6;
if (p == 1) group = 7;
if (p == 3) { group = 7; base = 20; }
if (p >= 121 && p <= 124) { group = 7; base = (p - 120) * 4; }
int pulse = ManualTouch.getIntValue();
int owner = ManualOwner.getIntValue();
boolean quality = _SoM.KEB1.Application.GVL_HMI.diManualFrame.isDataQualityGood() && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.uiActivePanel.isDataQualityGood() && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood();
if (p != ManualPanel.getIntValue()) {
    ManualPanel.write(p);
    ManualGroup.write(group);
    ManualBase.write(base);
    ManualOwner.write(0);
    ManualSeen.write(pulse);
    if (_SoM.KEB1.Application.GVL_HMI.diManualFrame.isDataQualityGood()) _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
} else if (!quality) {
    if (owner > 0) ManualOwner.write(-1);
    ManualSeen.write(pulse);
    if (_SoM.KEB1.Application.GVL_HMI.diManualFrame.isDataQualityGood()) _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
} else if (_SoM.KEB1.Application.GVL_HMI.hmiV2.link.uiActivePanel.getIntValue() != p) {
    _SoM.KEB1.Application.GVL_HMI.hmiV2.link.uiActivePanel.write(p);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
    if (owner > 0) ManualOwner.write(-1);
    ManualSeen.write(pulse);
} else if (group == 0) {
    ManualOwner.write(0);
    if (_SoM.KEB1.Application.GVL_HMI.diManualFrame.getIntValue() != 0) _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
    ManualSeen.write(pulse);
} else if (owner == 0) {
    int seq = (ManualSeq.getIntValue() % 255) + 1;
    ManualSeq.write(seq);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(seq * 8388608 + group * 1048576 + base);
    ManualSeen.write(pulse);
} else if (owner > 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1 &&
    owner / 1048576 == group && pulse != ManualSeen.getIntValue()) {
    int seq = (ManualSeq.getIntValue() % 255) + 1;
    ManualSeq.write(seq);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(seq * 8388608 + owner);
    ManualSeen.write(pulse);
} else if (owner > 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 0) {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
    ManualSeen.write(pulse);
}
```


Sprawdź na HOME i jednym panelu Manual, czy `uiActivePanel` odpowiada rzeczywistemu ekranowi, `diManualFrame` zmienia się przy neutralnych przyciskach i `ManualFrameReady = 1`. Na panelach statusowych/zleceń/diagnostyki obraz ma być zerowy. Na ekranach Manual i nastaw wyświetl w miarę potrzeby `GVL_HMI.sManualReason`, `GVL_Station.ManualFrameReady`, `GVL_HMI.uiSetupResult` (0 przed pierwszą operacją, 1 wykonano, 30 brak postoju/limitów, 50 odrzucono nastawy/rewizję).

### Akcja zwolnienia — wspólna dla każdego zmienianego przycisku

Pod każdym przyciskiem z rozdziału 3 ustaw **When Release → Script** i wklej ten sam blok. To jedyna powtarzalna akcja, więc nie powielam jej pod każdym przyciskiem. Natychmiast wycofuje żądanie. Akcja okresowa przywróci neutralny obraz.


```java
ManualOwner.write(0);
_SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
```


### Jak zmienić jeden przycisk

1. W Base Panels otwórz wskazany ekran. Wybierz istniejący `CommutateurNN` według listy niżej; sprawdź nazwę i etykietę w **Property Inspector**.
2. Dwuklik → **Switch Settings**. Usuń stare akcje zapisujące `vijeo.stationManual`, `vijeo.manual`, `vijeo.immManual`, ich `holdCounter`, `Toggle` oraz stare `xReq`, jeżeli dany przycisk jest wymieniony w rozdziale 3. Zachowaj obiekt, etykietę i istniejące wskazania rzeczywistych stanów. Usuń ewentualny interlock `xArmed` z przycisków obrazu Manual.
3. **When Touch → Operation: Script → New Script**, wklej blok **Naciśnięcie** danego przycisku, Validate → Add.
4. **While Touch → Operation: Script → New Script**, wklej blok **Przytrzymanie**, Validate → Add. Potwierdź, że While Touch powtarza akcję przy trzymaniu. Dla jednorazowych poleceń Manual/Reset/Wczytaj/Zastosuj przytrzymaj chwilę, aż PLC przyjmie polecenie; sterownik wykonuje je raz na świeży gest.
5. **When Release → Script**, wklej wspólną akcję zwolnienia powyżej. Zatwierdź Switch Settings i zapisz. Sprawdź najpierw jedno urządzenie (V203). Kolejne przyciski przygotowuj według tej samej procedury.
6. Docelowy runtime ma dostarczać nowe próbki zdecydowanie częściej niż co 500 ms. Jeżeli While Touch nie odświeża zdarzeń przy trzymaniu, nie odbieraj ruchu do czasu korekty częstotliwości. Nie zastępuj tego cyklicznym odświeżaniem zatrzaśniętej komendy.

Składnia Vijeo: [odczyt/zapis INT](https://www.se.com/us/en/faqs/FA273120/), [odczyt BOOL](https://www.se.com/us/en/faqs/FA311400/), [akcje globalne i panelowe](https://www.se.com/uk/en/faqs/FA370965/), [jakość danych](https://www.se.com/es/es/faqs/FA133318/), [zmienna panelu](https://www.se.com/it/it/faqs/FAQ000271923/), [eksport symboli](https://www.se.com/uk/en/faqs/FA411965/).

## 3. Mapa przycisków

Numery poleceń poniżej są już wpisane do skryptów. Kod właściciela = grupa × 1048576 + baza + polecenie. PLC dekoduje próbkę z `diManualFrame`. Na każdym zmienianym przycisku używaj dwóch wskazanych bloków i wspólnego When Release z rozdziału 2. Skrypty bazują na jednej akcji `Manual_100ms`.

<a id="panel-1"></a>

### Ekran 1 — HOME

Zmiana trybu Manual i reset błędów na postoju. Auto i wyłączenie współpracy z robotem opisano w rozdziale 4.

Grupa 7, baza 0. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur01 | Manual | 1 |
| Commutateur04 | Reset alarmów PLC | 2 |

#### Commutateur01 — Manual

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 1 && ManualPanel.getIntValue() == 1 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340033);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 1 && ManualOwner.getIntValue() == 7340033) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur04 — Reset alarmów PLC

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 1 && ManualPanel.getIntValue() == 1 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340034);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 1 && ManualOwner.getIntValue() == 7340034) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

<a id="panel-3"></a>

### Ekran 3 — ALARMY

Zachowaj istniejący Reset. Aktualizacja PLC z tego repozytorium rozszerza grupę 7 o bazę 20 wyłącznie dla resetu na panelu 3. Upewnij się, że aktualny `FB_VijeoRead` został wprowadzony do projektu Machine Expert przed zmianą tego przycisku.

Grupa 7, baza 20. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur03 | Reset alarmów PLC | 2 |

#### Commutateur03 — Reset alarmów PLC

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 3 && ManualPanel.getIntValue() == 3 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340054);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 3 && ManualOwner.getIntValue() == 7340054) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

<a id="panel-111"></a>

### Ekran 111 — ST.1 MANUAL — załadunek

Ręczny transporter oraz M1–M5. Uwaga: Commutateur05 ma obecnie błędny zapis `cmd.modeAuto.xReq`; zamień go na kod HOME V103/V104.

Grupa 1, baza 0. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur13 | Transporter naprzód | 1 |
| Commutateur10 | M1 V107/V108 WORK | 4 |
| Commutateur08 | M1 V107/V108 HOME | 8 |
| Commutateur09 | M2 V101/V102 WORK | 16 |
| Commutateur02 | M2 V101/V102 HOME | 32 |
| Commutateur03 | M3 V103/V104 WORK | 64 |
| Commutateur05 | M3 V103/V104 HOME | 128 |
| Commutateur07 | M4 V105/V106 WORK | 256 |
| Commutateur06 | M4 V105/V106 HOME | 512 |
| Commutateur12 | M5 V109/V110 WORK | 1024 |
| Commutateur11 | M5 V109/V110 HOME | 2048 |

#### Commutateur13 — Transporter naprzód

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1048577);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1048577) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur10 — M1 V107/V108 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1048580);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1048580) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur08 — M1 V107/V108 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1048584);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1048584) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur09 — M2 V101/V102 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1048592);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1048592) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur02 — M2 V101/V102 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1048608);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1048608) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur03 — M3 V103/V104 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1048640);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1048640) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur05 — M3 V103/V104 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1048704);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1048704) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur07 — M4 V105/V106 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1048832);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1048832) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur06 — M4 V105/V106 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1049088);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1049088) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur12 — M5 V109/V110 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1049600);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1049600) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur11 — M5 V109/V110 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualPanel.getIntValue() == 111 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(1050624);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 111 && ManualOwner.getIntValue() == 1050624) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

<a id="panel-112"></a>

### Ekran 112 — ST.2 MANUAL — winda

Najpierw V203 (pozycjoner pojemnika). Taśma IN/OUT, góra/dół i trzy pozycjonery. Commutateur13 KF601 jest osobną funkcją serwisową z rozdziału 4.

Grupa 2, baza 0. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur11 | Taśma windy IN | 1 |
| Commutateur12 | Taśma windy OUT | 2 |
| Commutateur09 | Oś góra | 4 |
| Commutateur10 | Oś dół | 8 |
| Commutateur03 | V201 WORK | 16 |
| Commutateur02 | V201 HOME | 32 |
| Commutateur06 | V202 WORK | 64 |
| Commutateur05 | V202 HOME | 128 |
| Commutateur08 | V203 WORK | 256 |
| Commutateur07 | V203 HOME | 512 |

#### Commutateur11 — Taśma windy IN

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualPanel.getIntValue() == 112 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(2097153);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 2097153) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur12 — Taśma windy OUT

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualPanel.getIntValue() == 112 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(2097154);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 2097154) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur09 — Oś góra

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualPanel.getIntValue() == 112 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(2097156);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 2097156) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur10 — Oś dół

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualPanel.getIntValue() == 112 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(2097160);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 2097160) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur03 — V201 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualPanel.getIntValue() == 112 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(2097168);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 2097168) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur02 — V201 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualPanel.getIntValue() == 112 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(2097184);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 2097184) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur06 — V202 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualPanel.getIntValue() == 112 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(2097216);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 2097216) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur05 — V202 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualPanel.getIntValue() == 112 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(2097280);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 2097280) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur08 — V203 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualPanel.getIntValue() == 112 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(2097408);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 2097408) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur07 — V203 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualPanel.getIntValue() == 112 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(2097664);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 2097664) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

<a id="panel-113"></a>

### Ekran 113 — ST.3 MANUAL — rozładunek

Taśma tylko na zewnątrz oraz pary stoperów. Commutateur11 (taśma IN) ma niedozwolony obecnie kierunek: usuń jego akcje zapisu i ukryj lub ustaw niedostępność w Vijeo; ten kierunek wymaga potwierdzonego mapowania napędu.

Grupa 3, baza 0. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur12 | Taśma na zewnątrz | 1 |
| Commutateur03 | V301/V302 WORK | 4 |
| Commutateur02 | V301/V302 HOME | 8 |
| Commutateur06 | V303/V304 WORK | 16 |
| Commutateur05 | V303/V304 HOME | 32 |

#### Commutateur12 — Taśma na zewnątrz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 113 && ManualPanel.getIntValue() == 113 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(3145729);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 113 && ManualOwner.getIntValue() == 3145729) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur03 — V301/V302 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 113 && ManualPanel.getIntValue() == 113 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(3145732);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 113 && ManualOwner.getIntValue() == 3145732) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur02 — V301/V302 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 113 && ManualPanel.getIntValue() == 113 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(3145736);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 113 && ManualOwner.getIntValue() == 3145736) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur06 — V303/V304 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 113 && ManualPanel.getIntValue() == 113 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(3145744);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 113 && ManualOwner.getIntValue() == 3145744) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur05 — V303/V304 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 113 && ManualPanel.getIntValue() == 113 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(3145760);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 113 && ManualOwner.getIntValue() == 3145760) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

<a id="panel-114"></a>

### Ekran 114 — ST.4 MANUAL — magazyn

W rzeczywistym HMI ekran 114 zawiera wyłącznie podgląd osłon. Zachowaj go. Odbierz rzeczywiste krańcówki, pozwolenia i reakcje osłon według procedury stacji. Brak ręcznych przycisków do modyfikacji.

<a id="panel-115"></a>

### Ekran 115 — ST.5 MANUAL — chwytak

Siłowniki i próżnia. Ruch wymaga ważnego HOME FANUC, wyłączonej współpracy i przekazania chwytaka. Pokaż niezależnie przyjęcie celu i potwierdzenie. PLC może utrzymywać przyjęty cel siłownika lub ssania po zwolnieniu przycisku. Przedmuch odbierz po potwierdzeniu GAP-03/08; kolejny impuls wymaga zaniku poprzedniego potwierdzenia.

Grupa 5, baza 0. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur09 | V501 WORK | 1 |
| Commutateur02 | V501 HOME | 2 |
| Commutateur03 | V502 WORK | 4 |
| Commutateur05 | V502 HOME | 8 |
| Commutateur06 | V503 WORK | 16 |
| Commutateur07 | V503 HOME | 32 |
| Commutateur08 | V504 WORK | 64 |
| Commutateur10 | V504 HOME | 128 |
| Commutateur11 | V505 WORK | 256 |
| Commutateur12 | V505 HOME | 512 |
| Commutateur14 | V509 Załącz | 1024 |
| Commutateur13 | V509 Wyłącz | 2048 |
| Commutateur16 | V509 Przedmuch | 3072 |
| Commutateur18 | V510 Załącz | 4096 |
| Commutateur17 | V510 Wyłącz | 8192 |
| Commutateur19 | V510 Przedmuch | 12288 |
| Commutateur21 | V511 Załącz | 16384 |
| Commutateur20 | V511 Wyłącz | 32768 |
| Commutateur22 | V511 Przedmuch | 49152 |
| Commutateur24 | V512 Załącz | 65536 |
| Commutateur23 | V512 Wyłącz | 131072 |
| Commutateur25 | V512 Przedmuch | 196608 |
| Commutateur27 | V513 Załącz | 262144 |
| Commutateur26 | V513 Wyłącz | 524288 |
| Commutateur28 | V513 Przedmuch | 786432 |

#### Commutateur09 — V501 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5242881);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5242881) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur02 — V501 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5242882);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5242882) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur03 — V502 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5242884);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5242884) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur05 — V502 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5242888);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5242888) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur06 — V503 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5242896);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5242896) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur07 — V503 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5242912);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5242912) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur08 — V504 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5242944);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5242944) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur10 — V504 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5243008);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5243008) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur11 — V505 WORK

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5243136);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5243136) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur12 — V505 HOME

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5243392);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5243392) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur14 — V509 Załącz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5243904);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5243904) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur13 — V509 Wyłącz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5244928);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5244928) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur16 — V509 Przedmuch

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5245952);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5245952) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur18 — V510 Załącz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5246976);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5246976) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur17 — V510 Wyłącz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5251072);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5251072) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur19 — V510 Przedmuch

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5255168);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5255168) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur21 — V511 Załącz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5259264);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5259264) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur20 — V511 Wyłącz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5275648);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5275648) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur22 — V511 Przedmuch

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5292032);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5292032) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur24 — V512 Załącz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5308416);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5308416) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur23 — V512 Wyłącz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5373952);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5373952) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur25 — V512 Przedmuch

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5439488);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5439488) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur27 — V513 Załącz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5505024);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5505024) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur26 — V513 Wyłącz

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(5767168);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 5767168) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur28 — V513 Przedmuch

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualPanel.getIntValue() == 115 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(6029312);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 115 && ManualOwner.getIntValue() == 6029312) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

<a id="panel-201"></a>

### Ekran 201 — WTRYSKARKA / EUROMAP

Istniejący ekran nie ma osobnych zakładek. Cztery przyciski On/Off zmień z Toggle na chwilowe żądanie. Udostępnij po odbiorze konfiguracji elektrycznej i blokad Krauss (GAP-05). Pokazuj osobno żądanie FANUC, logiczną decyzję PLC i fizyczne potwierdzenia.

Grupa 6, baza 0. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur02 | KF202 zezwól na zamknięcie formy | 1 |
| Commutateur01 | KF203 zezwól na pełne otwarcie formy | 4 |
| Commutateur04 | KF205 zezwól na wyrzutnik w tył | 16 |
| Commutateur05 | KF206 zezwól na wyrzutnik w przód | 64 |

#### Commutateur02 — KF202 zezwól na zamknięcie formy

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 201 && ManualPanel.getIntValue() == 201 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(6291457);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 201 && ManualOwner.getIntValue() == 6291457) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur01 — KF203 zezwól na pełne otwarcie formy

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 201 && ManualPanel.getIntValue() == 201 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(6291460);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 201 && ManualOwner.getIntValue() == 6291460) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur04 — KF205 zezwól na wyrzutnik w tył

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 201 && ManualPanel.getIntValue() == 201 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(6291472);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 201 && ManualOwner.getIntValue() == 6291472) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur05 — KF206 zezwól na wyrzutnik w przód

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 201 && ManualPanel.getIntValue() == 201 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(6291520);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 201 && ManualOwner.getIntValue() == 6291520) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

### Wstępne nastawy w Machine Expert i edycja z HMI

Wprowadź wartości odbiorowe w PLC przy pierwszym uruchomieniu, aby przygotować urządzenia do Manual przed edycją nastaw na HMI. W źródłach brak zatwierdzonych wartości dla konkretnego mechanizmu. Użyj rzeczywistych danych napędu i wyników odbioru.

1. W Machine Expert otwórz `GVL_Station.ParameterCfg` i przygotuj `minTimeMs`, `maxTimeMs` oraz `maxHz` według dopuszczalnych czasów i częstotliwości. Pole `limitsVerified` zatwierdź po odbiorze limitów.
2. W `GVL_RobotRetain.Context.stationParameters[1..4]` przygotuj oddzielne zestawy dla ST.1, ST.2, ST.3 i ST.4. Dla każdej stacji potrzebne są `sensorStableMs`, `stopDelayMs`, `moveTimeoutMs`, `actuatorTimeoutMs`, a dla ST.2 dodatkowo `slowHz`, `fastHz`. Czasy ruchu oraz siłownika muszą przekraczać czas stabilizacji. ST.2 wymaga dodatniej częstotliwości wolnej i szybkiej w dopuszczalnym zakresie.
3. Wprowadzaj pierwsze wartości przy potwierdzonym postoju. Sprawdź `stationParamRevision[1..4]` i istniejące nastawy retencyjne. Po sprawdzeniu kompletnego zestawu zatwierdź jego `.verified`. Zachowaj retencję, aby ponowne uruchomienie PLC zachowywało późniejsze zmiany HMI.
4. Sprawdź zależne nastawy konfiguracji napędu, aktualne wejścia i blokady. Najpierw odbierz V203 z użyciem parametrów ST.2.
5. Na HMI zachowaj obecne pola Numeric Display z Input Mode i odczyty aktywnych wartości. **Wczytaj** przed każdą edycją, zmień bufor i naciśnij **Zastosuj** na postoju. Po przyjęciu sprawdź `uiSetupResult`, aktywną wartość i rewizję.

Zachowaj istniejący wygląd 121–124, pola i przyciski. Zmień tylko Wczytaj/Zastosuj. Na 123 oba miały błędne powiązanie ze ST.2, poniższe kody wybierają prawidłowy ST.3. Przycisk Reset stanu `Commutateur03` pozostaje osobną funkcją recovery; jego błędne powiązanie na 123 ze ST.2 wymaga osobnego odbioru przed użyciem. Ilość ST.5 (125) jest funkcją produkcyjną, jej obsługa pozostaje poza tym etapem.

<a id="panel-121"></a>

### Ekran 121 — ST.1 PARAMETRY

Zachowaj istniejące pola oraz odczyty z PLC. Wczytaj/Anuluj pobiera aktywne parametry i rewizję; Zastosuj żąda zatwierdzenia zestawu. Użyj obu istniejących przycisków.

Grupa 7, baza 4. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur09 | Wczytaj / Anuluj | 2 |
| Commutateur02 | Zastosuj | 1 |

#### Commutateur09 — Wczytaj / Anuluj

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 121 && ManualPanel.getIntValue() == 121 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340038);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 121 && ManualOwner.getIntValue() == 7340038) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur02 — Zastosuj

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 121 && ManualPanel.getIntValue() == 121 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340037);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 121 && ManualOwner.getIntValue() == 7340037) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

<a id="panel-122"></a>

### Ekran 122 — ST.2 PARAMETRY

Zachowaj istniejące pola oraz odczyty z PLC. Wczytaj/Anuluj pobiera aktywne parametry i rewizję; Zastosuj żąda zatwierdzenia zestawu. Użyj obu istniejących przycisków.

Grupa 7, baza 8. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur09 | Wczytaj / Anuluj | 2 |
| Commutateur02 | Zastosuj | 1 |

#### Commutateur09 — Wczytaj / Anuluj

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 122 && ManualPanel.getIntValue() == 122 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340042);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 122 && ManualOwner.getIntValue() == 7340042) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur02 — Zastosuj

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 122 && ManualPanel.getIntValue() == 122 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340041);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 122 && ManualOwner.getIntValue() == 7340041) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

<a id="panel-123"></a>

### Ekran 123 — ST.3 PARAMETRY

Zachowaj istniejące pola oraz odczyty z PLC. Wczytaj/Anuluj pobiera aktywne parametry i rewizję; Zastosuj żąda zatwierdzenia zestawu. Użyj obu istniejących przycisków.

Grupa 7, baza 12. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur09 | Wczytaj / Anuluj | 2 |
| Commutateur02 | Zastosuj | 1 |

#### Commutateur09 — Wczytaj / Anuluj

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 123 && ManualPanel.getIntValue() == 123 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340046);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 123 && ManualOwner.getIntValue() == 7340046) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur02 — Zastosuj

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 123 && ManualPanel.getIntValue() == 123 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340045);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 123 && ManualOwner.getIntValue() == 7340045) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

<a id="panel-124"></a>

### Ekran 124 — ST.4 PARAMETRY

Zachowaj istniejące pola oraz odczyty z PLC. Wczytaj/Anuluj pobiera aktywne parametry i rewizję; Zastosuj żąda zatwierdzenia zestawu. Użyj obu istniejących przycisków.

Grupa 7, baza 16. Pozostaw istniejącą nawigację.

| Obiekt | Polecenie | Kod |
| --- | --- | ---: |
| Commutateur09 | Wczytaj / Anuluj | 2 |
| Commutateur02 | Zastosuj | 1 |

#### Commutateur09 — Wczytaj / Anuluj

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 124 && ManualPanel.getIntValue() == 124 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340050);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 124 && ManualOwner.getIntValue() == 7340050) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

#### Commutateur02 — Zastosuj

**When Touch — Naciśnięcie**


```java
if (_CurPanelID.getIntValue() == 124 && ManualPanel.getIntValue() == 124 &&
    ManualOwner.getIntValue() == 0 && _SoM.KEB1.Application.GVL_Station.ManualFrameReady.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_Station.ManualFrameReady.getIntValue() == 1) {
    ManualOwner.write(7340049);
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
} else {
    ManualOwner.write(-1);
    _SoM.KEB1.Application.GVL_HMI.diManualFrame.write(0);
}
```


**While Touch — Przytrzymanie**


```java
if (_CurPanelID.getIntValue() == 124 && ManualOwner.getIntValue() == 7340049) {
    ManualTouch.write((ManualTouch.getIntValue() + 1) % 65536);
}
```


**When Release** — wspólny skrypt zwolnienia z rozdziału 2.

## 4. Funkcje wymagające sesji

Te akcje dodaj dopiero, gdy potrzebujesz KF601, wyłączenia współpracy dla ST.5/EUROMAP lub wyjścia z Manual do Auto. Zwykłe ruchy, Manual, Reset i nastawy 121–124 działają przez `diManualFrame` bez ARM. Faktycznie istniejące przyciski w Vijeo mają same zapisy `xReq`; brakuje zapisu ID i ARM, więc obecnie ich nie przyjmie protokół PLC. Nie przenosimy tutaj pozostałych transakcji produkcyjnych.

### Jednorazowe przygotowanie sesji

1. Dodaj lokalne DINT (Internal, początkowo 0, bez retencji): `ComSession`, `ComArmOld`, `ComArmWait`, `ComSeq`, `ComTx`, `ComStage`, `ComAge`, `ComResult`, `ComReason`.
2. Dodaj jeden mały przycisk **ARM** na HOME. Użyj go świadomie po zwolnieniu wszystkich przycisków i odczytaniu neutralnego obrazu. Przy dobrej komunikacji PLC i neutralnych żądaniach PLC generuje nową sesję. Lampki `xArmed`, `xElevatorServiceArmed` i tekst `sDiag` pokazują jej stan. Przed nowym ARM nie może trwać inna transakcja.
3. W razie odmowy sprawdź w Watch, czy wszystkie `cmd.*.xReq` i `rsp.*.xAck` są neutralne. Stare przyciski produkcyjne pozostają poza zmianą; jeżeli żądanie jest nadal aktywne, zwolnij je właściwym przyciskiem. Nie automatyzuj podawania ARM przy powrocie komunikacji.

**HOME — ARM, When Touch → Script**


```java
if (_CurPanelID.getIntValue() == 1 && ManualOwner.getIntValue() == 0 &&
    ComTx.getIntValue() == 0 && ComArmWait.getIntValue() == 0 &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.isDataQualityGood() && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmReq.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmReq.getIntValue() == 0) {
    ComSession.write(0);
    ComArmOld.write(_SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue());
    ComArmWait.write(1);
    _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmReq.write(1);
}
```


**Globalna akcja `Manual_ARM`, Periodic 0.1 s**


```java
boolean quality = _SoM.KEB1.Application.GVL_HMI.hmiV2.link.uiPlcHeartbeat.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.isDataQualityGood() && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmReq.isDataQualityGood();
if (!quality) {
    ComSession.write(0);
    ComArmWait.write(0);
} else if (ComArmWait.getIntValue() > 0) {
    if (_SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue() > 0 &&
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue() != ComArmOld.getIntValue() &&
        (_SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmed.getIntValue() == 1 || _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xElevatorServiceArmed.getIntValue() == 1)) {
        ComSession.write(_SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue());
        ComSeq.write(0);
        ComArmWait.write(0);
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmReq.write(0);
    } else if (ComArmWait.getIntValue() >= 50) {
        ComSession.write(0);
        ComArmWait.write(0);
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmReq.write(0);
    } else ComArmWait.write(ComArmWait.getIntValue() + 1);
} else {
    if (_SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmReq.getIntValue() != 0) _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmReq.write(0);
    if (_SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue() != ComSession.getIntValue() ||
        (_SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmed.getIntValue() == 0 && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xElevatorServiceArmed.getIntValue() == 0)) {
        ComSession.write(0);
    }
}
```


### Trzy istniejące przyciski transakcyjne

Każdy z poniższych przycisków ma jedną akcję **When Touch → Script**, a odpowiednia akcja globalna oczekuje na zapis ID przed wysłaniem xReq i kończy handshake z ACK. Usuń poprzedni Bit Set/Clear lub Toggle i pozostałe While Touch/When Release z danego Switch. `ComTx` blokuje następne z tych poleceń, `ComResult` = 0 oczekiwanie, 1 przyjęto, 2 odmowa, -1 brak pewnej odpowiedzi. `ComReason` i `rsp.K.sReason` pokazują wynik PLC. ComSeq zeruje się tylko po nowej generacji ARM. Przy utracie łącza/transakcji nie powtarzaj automatycznie żądania. Sprawdź stan procesu i ponownie uzbrój sesję. W skryptach ID musi mieścić się w dodatnim DINT.

#### Ekran 1, Commutateur03 — Praca z robotem — Wyłącz

Po ARM wybierz istniejący przycisk. Wklej skrypt When Touch, następnie dodaj niżej wymienioną globalną akcję Periodic 0.1 s. Przy KF601 używaj `xElevatorServiceArmed`; przy pozostałych `xArmed` i `xDataValid`.

**When Touch**


```java
if (_CurPanelID.getIntValue() == 1 && ManualOwner.getIntValue() == 0 &&
    ComTx.getIntValue() == 0 && ComArmWait.getIntValue() == 0 &&
    ComSession.getIntValue() > 0 && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue() == ComSession.getIntValue() &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmed.getIntValue() == 1 && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xDataValid.getIntValue() == 1 &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.xReq.isDataQualityGood() && _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.robotDisable.xAck.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.xReq.getIntValue() == 0 && _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.robotDisable.xAck.getIntValue() == 0 &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.permit.robotDisable.xAllowed.getIntValue() == 1 && ComSeq.getIntValue() < 2147483647) {
    int id = ComSeq.getIntValue() + 1;
    ComSeq.write(id);
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.udiSessionId.write(ComSession.getIntValue());
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.udiRequestId.write(id);
    ComResult.write(0);
    ComReason.write(0);
    ComAge.write(0);
    ComStage.write(1);
    ComTx.write(1);
}
```


**Globalna akcja `Manual_robotDisable`, Periodic 0.1 s**


```java
if (ComTx.getIntValue() == 1) {
    int stage = ComStage.getIntValue();
    int age = ComAge.getIntValue();
    boolean quality = _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.xReq.isDataQualityGood() && _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.robotDisable.xAck.isDataQualityGood() &&
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.isDataQualityGood();
    boolean session = quality && ComSession.getIntValue() > 0 &&
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue() == ComSession.getIntValue() &&
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmed.getIntValue() == 1 && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xDataValid.getIntValue() == 1;
    if (stage < 3 && (!session || age >= 100)) {
        ComResult.write(-1);
        ComSession.write(0);
        ComStage.write(3);
        if (quality) _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.xReq.write(0);
    } else if (stage == 1) {
        if (_CurPanelID.getIntValue() != 1 || _SoM.KEB1.Application.GVL_HMI.hmiV2.link.uiActivePanel.getIntValue() != 1 ||
            _SoM.KEB1.Application.GVL_HMI.hmiV2.permit.robotDisable.xAllowed.getIntValue() == 0 || ManualOwner.getIntValue() != 0) {
            ComResult.write(-1);
            ComStage.write(3);
        } else if (_SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.udiSessionId.getIntValue() == ComSession.getIntValue() &&
            _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.udiRequestId.getIntValue() == ComSeq.getIntValue()) {
            _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.xReq.write(1);
            ComStage.write(2);
        }
        ComAge.write(age + 1);
    } else if (stage == 2) {
        if (_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.robotDisable.xAck.getIntValue() == 1) {
            if (_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.robotDisable.udiSessionId.getIntValue() == ComSession.getIntValue() &&
                _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.robotDisable.udiRequestId.getIntValue() == ComSeq.getIntValue()) {
                ComResult.write(_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.robotDisable.uiResult.getIntValue());
                ComReason.write(_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.robotDisable.uiReason.getIntValue());
            } else {
                ComResult.write(-1);
                ComSession.write(0);
            }
            _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.xReq.write(0);
            ComStage.write(3);
        }
        ComAge.write(age + 1);
    } else if (stage == 3 && quality) {
        if (_SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.xReq.getIntValue() != 0) _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.robotDisable.xReq.write(0);
        else if (_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.robotDisable.xAck.getIntValue() == 0) {
            ComStage.write(0);
            ComTx.write(0);
        }
    }
}
```


#### Ekran 112, Commutateur13 — Tryb serwisowy windy KF601

Po ARM wybierz istniejący przycisk. Wklej skrypt When Touch, następnie dodaj niżej wymienioną globalną akcję Periodic 0.1 s. Przy KF601 używaj `xElevatorServiceArmed`; przy pozostałych `xArmed` i `xDataValid`.

**When Touch**


```java
if (_CurPanelID.getIntValue() == 112 && ManualOwner.getIntValue() == 0 &&
    ComTx.getIntValue() == 0 && ComArmWait.getIntValue() == 0 &&
    ComSession.getIntValue() > 0 && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue() == ComSession.getIntValue() &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xElevatorServiceArmed.getIntValue() == 1 &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.xReq.isDataQualityGood() && _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.elevatorMaintenanceToggle.xAck.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.xReq.getIntValue() == 0 && _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.elevatorMaintenanceToggle.xAck.getIntValue() == 0 &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.permit.elevatorMaintenanceToggle.xAllowed.getIntValue() == 1 && ComSeq.getIntValue() < 2147483647) {
    int id = ComSeq.getIntValue() + 1;
    ComSeq.write(id);
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.udiSessionId.write(ComSession.getIntValue());
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.udiRequestId.write(id);
    ComResult.write(0);
    ComReason.write(0);
    ComAge.write(0);
    ComStage.write(1);
    ComTx.write(2);
}
```


**Globalna akcja `Manual_elevatorMaintenanceToggle`, Periodic 0.1 s**


```java
if (ComTx.getIntValue() == 2) {
    int stage = ComStage.getIntValue();
    int age = ComAge.getIntValue();
    boolean quality = _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.xReq.isDataQualityGood() && _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.elevatorMaintenanceToggle.xAck.isDataQualityGood() &&
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.isDataQualityGood();
    boolean session = quality && ComSession.getIntValue() > 0 &&
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue() == ComSession.getIntValue() &&
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xElevatorServiceArmed.getIntValue() == 1;
    if (stage < 3 && (!session || age >= 100)) {
        ComResult.write(-1);
        ComSession.write(0);
        ComStage.write(3);
        if (quality) _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.xReq.write(0);
    } else if (stage == 1) {
        if (_CurPanelID.getIntValue() != 112 || _SoM.KEB1.Application.GVL_HMI.hmiV2.link.uiActivePanel.getIntValue() != 112 ||
            _SoM.KEB1.Application.GVL_HMI.hmiV2.permit.elevatorMaintenanceToggle.xAllowed.getIntValue() == 0 || ManualOwner.getIntValue() != 0) {
            ComResult.write(-1);
            ComStage.write(3);
        } else if (_SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.udiSessionId.getIntValue() == ComSession.getIntValue() &&
            _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.udiRequestId.getIntValue() == ComSeq.getIntValue()) {
            _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.xReq.write(1);
            ComStage.write(2);
        }
        ComAge.write(age + 1);
    } else if (stage == 2) {
        if (_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.elevatorMaintenanceToggle.xAck.getIntValue() == 1) {
            if (_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.elevatorMaintenanceToggle.udiSessionId.getIntValue() == ComSession.getIntValue() &&
                _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.elevatorMaintenanceToggle.udiRequestId.getIntValue() == ComSeq.getIntValue()) {
                ComResult.write(_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.elevatorMaintenanceToggle.uiResult.getIntValue());
                ComReason.write(_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.elevatorMaintenanceToggle.uiReason.getIntValue());
            } else {
                ComResult.write(-1);
                ComSession.write(0);
            }
            _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.xReq.write(0);
            ComStage.write(3);
        }
        ComAge.write(age + 1);
    } else if (stage == 3 && quality) {
        if (_SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.xReq.getIntValue() != 0) _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.elevatorMaintenanceToggle.xReq.write(0);
        else if (_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.elevatorMaintenanceToggle.xAck.getIntValue() == 0) {
            ComStage.write(0);
            ComTx.write(0);
        }
    }
}
```


#### Ekran 1, Commutateur09 — Auto (wyjście z Manual)

Po ARM wybierz istniejący przycisk. Wklej skrypt When Touch, następnie dodaj niżej wymienioną globalną akcję Periodic 0.1 s. Przy KF601 używaj `xElevatorServiceArmed`; przy pozostałych `xArmed` i `xDataValid`.

**When Touch**


```java
if (_CurPanelID.getIntValue() == 1 && ManualOwner.getIntValue() == 0 &&
    ComTx.getIntValue() == 0 && ComArmWait.getIntValue() == 0 &&
    ComSession.getIntValue() > 0 && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue() == ComSession.getIntValue() &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmed.getIntValue() == 1 && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xDataValid.getIntValue() == 1 &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.xReq.isDataQualityGood() && _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.modeAuto.xAck.isDataQualityGood() &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.xReq.getIntValue() == 0 && _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.modeAuto.xAck.getIntValue() == 0 &&
    _SoM.KEB1.Application.GVL_HMI.hmiV2.permit.modeAuto.xAllowed.getIntValue() == 1 && ComSeq.getIntValue() < 2147483647) {
    int id = ComSeq.getIntValue() + 1;
    ComSeq.write(id);
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.udiSessionId.write(ComSession.getIntValue());
    _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.udiRequestId.write(id);
    ComResult.write(0);
    ComReason.write(0);
    ComAge.write(0);
    ComStage.write(1);
    ComTx.write(3);
}
```


**Globalna akcja `Manual_modeAuto`, Periodic 0.1 s**


```java
if (ComTx.getIntValue() == 3) {
    int stage = ComStage.getIntValue();
    int age = ComAge.getIntValue();
    boolean quality = _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.xReq.isDataQualityGood() && _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.modeAuto.xAck.isDataQualityGood() &&
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.isDataQualityGood();
    boolean session = quality && ComSession.getIntValue() > 0 &&
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.udiSessionId.getIntValue() == ComSession.getIntValue() &&
        _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xArmed.getIntValue() == 1 && _SoM.KEB1.Application.GVL_HMI.hmiV2.link.xDataValid.getIntValue() == 1;
    if (stage < 3 && (!session || age >= 100)) {
        ComResult.write(-1);
        ComSession.write(0);
        ComStage.write(3);
        if (quality) _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.xReq.write(0);
    } else if (stage == 1) {
        if (_CurPanelID.getIntValue() != 1 || _SoM.KEB1.Application.GVL_HMI.hmiV2.link.uiActivePanel.getIntValue() != 1 ||
            _SoM.KEB1.Application.GVL_HMI.hmiV2.permit.modeAuto.xAllowed.getIntValue() == 0 || ManualOwner.getIntValue() != 0) {
            ComResult.write(-1);
            ComStage.write(3);
        } else if (_SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.udiSessionId.getIntValue() == ComSession.getIntValue() &&
            _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.udiRequestId.getIntValue() == ComSeq.getIntValue()) {
            _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.xReq.write(1);
            ComStage.write(2);
        }
        ComAge.write(age + 1);
    } else if (stage == 2) {
        if (_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.modeAuto.xAck.getIntValue() == 1) {
            if (_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.modeAuto.udiSessionId.getIntValue() == ComSession.getIntValue() &&
                _SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.modeAuto.udiRequestId.getIntValue() == ComSeq.getIntValue()) {
                ComResult.write(_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.modeAuto.uiResult.getIntValue());
                ComReason.write(_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.modeAuto.uiReason.getIntValue());
            } else {
                ComResult.write(-1);
                ComSession.write(0);
            }
            _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.xReq.write(0);
            ComStage.write(3);
        }
        ComAge.write(age + 1);
    } else if (stage == 3 && quality) {
        if (_SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.xReq.getIntValue() != 0) _SoM.KEB1.Application.GVL_HMI.hmiV2.cmd.modeAuto.xReq.write(0);
        else if (_SoM.KEB1.Application.GVL_HMI.hmiV2.rsp.modeAuto.xAck.getIntValue() == 0) {
            ComStage.write(0);
            ComTx.write(0);
        }
    }
}
```


## 5. Kolejność uruchomienia

1. **PLC i HMI**. Wprowadź aktualne źródła PLC do kopii właściwego projektu Machine Expert, Generate Code i eksport symboli. W Vijeo Validate skryptu `Manual_100ms`, HOME i V203. W symulacji sprawdź heartbeat, `uiActivePanel`, `ManualFrameReady`, zmianę znacznika i poprawny kod komendy. Na HOME wybierz Manual na postoju, bez ARM.
2. **Warunki wstępne PLC**. Sprawdź rzeczywiste HOME i ważność danych FANUC, znany ładunek, stan Safety/Stop, potwierdzony postój wszystkich trzech taśm, ważność komunikacji i pomiaru Hz ATV320. Z dostępnych źródeł ST nie wynika jeszcze jednoznaczne powiązanie `GVL_Station.Inputs.beltsStopped[1..3]` i `GVL_Station.ManualInterlocks.allowPositive/allowNegative` z urządzeniami. Ustal i odbierz ich rzeczywiste źródła w natywnym projekcie. Stan `ManualFrameReady` nie jest zezwoleniem na ruch. Nie wymuszaj potwierdzeń w Watch.
3. **V203**. Ustaw i odbierz zweryfikowane limity, parametry ST.2 i `ActuatorReaction[7]`; potwierdź postój taśmy windy i osi, zezwoleń i krańcówek. Przytrzymaj WORK/HOME, zwolnij i sprawdź końcowe wyjście oraz potwierdzenie. Przytrzymaj aktywny przycisk, przerwij While Touch lub komunikację przy nadal działającym ogólnym heartbeat. Próbka ma wygasnąć do czasu nadzoru PLC 500 ms i ruch nie może sam się wznowić przy dalszym trzymaniu. Powtórz dla przejścia panelu, konfliktu dwóch naciśnięć, Stop, zaniku zezwolenia i restartu.
4. **Pozostałe urządzenia**. Po odebraniu V203 przejdź przez ST.1, windę, rozładunek, magazyn (podgląd), ST.5 i EUROMAP. Sprawdź kierunki etykiet na maszynie, wymagania `ActuatorReaction[1..10]`, GAP-03/08, GAP-05 i polityki zaniku. Nie udostępniaj nieodebranego kierunku ani wyjścia. Utrzymuj reakcje potwierdzonych urządzeń po zwolnieniu zgodnie z polityką PLC.
5. **Nastawy**. Wczytaj aktywny zestaw, zmień pojedynczą wartość z właściwego zakresu, Zastosuj na postoju, odczytaj wynik i rewizję. Spróbuj zakresu niedozwolonego, starej rewizji i ruchu. Sprawdź, że nie zmieniłeś nastaw innej stacji (szczególnie 123).
6. **Reset**. Na HOME i ALARMY sprawdź Reset po potwierdzonym postoju; na panelu 3 Manual nie może być wybierany. Przy utrzymanej przyczynie alarm pozostaje aktywny. Sprawdź reset błędu drzwi celi z zachowaniem blokad i ważności urządzenia oraz brak samoczynnego uruchomienia ruchu. Po utracie łącza i powrocie wymagaj nowego naciśnięcia.
7. **Sesja tylko na potrzeby rozdziału 4**. Po odebraniu normalnego Manual sprawdź świadome ARM, wyłączenie współpracy i KF601 w dozwolonych warunkach, oddzielną ważność serwisową przy nieważnych danych FANUC i właściwe potwierdzenie ACK. Sprawdź wygaszenie żądania i brak ponownej komendy po utracie łącza. Gdy kończysz Manual, Auto wybieraj po rozliczeniu operacji; rzeczywisty Start następuje osobnym poleceniem.

Jeśli istnieją odebrane wartości poprzedniej konfiguracji, przepisz `stationCoilLossPolicy[i]` do `ActuatorReaction[i].onLoss`, `LocalFaultPolicy[i]` do `.onFault` i `ManualRelease[i]` do `.onRelease`. Numeracja: M1–M5, V201, V203, V202, V301/V302, V303/V304. `.configured` zatwierdź dla sprawdzonego wpisu.

Źródła: bieżący PLC w `MachineExpert/`, zrzut symboli `plc_soft.KEB1.Application.xml`, aktualny HMI Vijeo z osadzonym projektem `plc_soft` i wygenerowane klasy 111–125/201. Gotowość na docelowym runtime oraz odbiór fizyczny pozostają do potwierdzenia. [Wiązania i status odbioru](station-integration.md).
