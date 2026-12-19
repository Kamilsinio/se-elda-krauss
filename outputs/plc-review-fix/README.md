# Krauss · poprawki po przeglądzie PLC i HMI

**18 grudnia 2026 · KEB1 · M241 · HMIG2U_HMIDT351**

Archiwalny opis poprzedniego przeglądu. Aktualny zestaw PLC, symboli i akcji panelu po uzgodnieniu GAP-05 znajduje się w [wydaniu BOX](../plc-gap05-box/README.md).

**Kopia PLC jest skompilowana. Natywne HMI wymaga jeszcze wdrożenia w edytorze. Nie używaj tego zestawu do prób ruchu bez weryfikacji panelu i sprzętu.** Punktem wyjścia był zapis `plc_soft.project` z godziny 13.10. Otwarte okno Logic Builder miało znacznik niezapisanych zmian. Przed podmianą porównaj je z tą kopią.

| Plik | Przeznaczenie |
|---|---|
| [plc_krauss_review.project](plc_krauss_review.project) | Odrębny projekt Machine Expert V2.3 z poprawionym ST i Symbol Configuration. Zawiera dotychczasowe osadzone HMI. |
| [plc_krauss_review.KEB1.Application.xml](plc_krauss_review.KEB1.Application.xml) | Eksport do Vijeo z tej kompilacji. Prefiks `_SoM.KEB1.Application.`. |
| [Akcje i wskazania Vijeo](../vijeo-fix/akcje.html) | Otwórz lokalnie. Zakładki pozwalają wybrać zdarzenie i skopiować kod albo znaleźć konkretny obiekt, jego tag i warunki ważności. |
| [Instrukcja Vijeo](../../docs/commissioning-vijeo.md) | Konfiguracja zmiennych i zdarzeń, kolejność prób, warunki wyłączenia przycisków. |
| [Mapa obiektów](../vijeo-fix/wskazania.csv) · [akcje JSON](../vijeo-fix/actions.json) | 183 istniejące obiekty i 28 proponowanych uzupełnień. JSON jest wejściem dla narzędzi sprawdzających. |
| [Generate Code](generate-code.txt) · [testy offline](testy.txt) | Wyniki kompilacji, testów źródeł i ponowienia prób procesu. |

## Zmiany w PLC

| Obszar | Co sprawdzono |
|---|---|
| Manual i Reset | Odrzucenie starej próbki 17 po 18, kodu 272 na 112, zmiany kanału w czasie przytrzymania, błędnej grupy i niewłaściwego panelu. Nowy nacisk po neutralnej próbce, zawinięcie 255→1. Wynik grupy 7 jest związany z numerem próbki. Starsze klucze otrzymują odmowę 130. |
| Reset globalny i klamka | Przyjęto, że postój obejmuje również robota. Ponowna kontrola przed impulsem i w jego trakcie. Po przerwaniu impulsu wymagany jest nowy Reset. |
| ATV320 i winda | Bieżące zdrowie połączenia, ważność i częstotliwość przed arbitrażem. Utrata danych blokuje WORK V203 w tym samym skanie. Jog nie odbiera sobie zgody w ruchu. Powrót B201, OL lub danych napędu przy trzymanym kierunku nie wznawia ruchu. Serwis KF601 ma osobne warunki. |
| S4, S7 i rozliczenia | Aktywny lub nieważny S4 blokuje nowe S7. Rozpoczęty transfer zostaje rozliczony także przy Stopie i Pauzie. Przerwanie przez ostrzeżenie M4 wymaga postoju i uzgodnienia, które odtwarza też stan HMI. |
| Parametry | Obowiązkowe Wczytaj, kontrola rewizji, warunków pierwszej konfiguracji i zgodności przycisku z walidacją PLC. Starsze Proposal zachowuje przyjęte nastawy i rewizje. |
| Reset stanu ST.1–ST.5 | W pięciu próbach rzeczywistego ST w modelu stacji PLC przyjęło odpowiedni reset na postoju, ustawiło wymóg uzgodnienia i zachowało zajętość. Wspólny ResetStanu przeniesiono na HOME pod Reset alarmów. Dodatkowa próba z aktywnym panelem 1 dała przyjęty reset, wymóg uzgodnienia i zachowanie zajętości. |
| EUROMAP i chwytak | 201 oraz 114 w podglądzie po zastosowaniu akcji. Przy niepotwierdzonych wyjściach model odrzuca cztery komendy EUROMAP z powodem 30. Dla przedmuchu V509 sprawdzono osobno neutralne zwolnienie z ACK i przerwę danych z błędem 60. |

Uproszczono kopiowanie obrazu I/O i jego ważności. Zachowano wyjątki dla kanałów oraz końcowy zapis wyjść. W kontrolerze stacji pozostało 1981 wierszy zamiast 2108. W kopii usunięto pięć dawnych typów bez użyć w odczytanym ST i eksporcie. Pozostawiono systemowy `CheckBounds`. Nie mierzono czasu skanu. Generator skryptów korzysta z [jednej tabeli gestów](../../tools/vijeo_controls.csv).

## Wyniki i ograniczenia

- **PLC offline** · 18/18 kontroli, 276 testów logiki i czytelności. Dodatkowo 7/7 powtórzonych prób procesu. Skrypty z [pierwotnej diagnozy](../review-vijeo-20261218/README.md) zawierają też scenariusze starej instrukcji, w tym zerowanie całego DINT i pozostawianie REQ po restarcie. To próby porównawcze starego zachowania. Bieżące regresje są w `tools/check_review_*`.
- **Machine Expert** · Generate Code przed zapisem i po ponownym otwarciu, za każdym razem 0 błędów i 1 ostrzeżenie. Przy Industrial Ethernet Manager ustawienia portu Ethernet w postkonfiguracji są ignorowane. Zestawiono wszystkie 220 źródeł ST z odczytem projektu po normalizacji komentarzy, białych znaków i wielkości liter.
- **Symbole** · 1807/1807 pól po rozwinięciu struktur i tablic, w tym 37 brakujących oraz `GVL_HMI.diManualReply`. W XML 23 symbole główne, zapis dla `GVL_HMI.diManualFrame`, `GVL_HMI.hmiV2` i `GVL_HMI.vijeo`. W dwóch strukturach są też dane przeznaczone wyłącznie do odczytu przez HMI. [Wykaz](../../docs/hmi-vijeo-symbols.md) opisuje rolę pól. Kontrola skryptów sprawdza dozwolone zapisy.
- **Skrypty HMI** · 20/20 prób w modelu synchronicznym. Jikes z bibliotekami Vijeo 6.3 skompilował 204 akcji po modelowym rozwinięciu makr. Użyto klas z symulacji z 17.12 oraz deklaracji nowych zmiennych. Zastąpiono pięć resetów wspólną potwierdzaną transakcją na HOME. Sprawdzono pary ważności 122 istniejących wskazań. Nie oceniano rzeczywistych opóźnień komunikacji.
- **Edytor Vijeo** · na odrębnej kopii API odczytało 20 nazw paneli. Pobranie obiektów przez `GetPanel` zakończyło się `E_FAIL`, bez eksportu edytowalnych paneli. Zapisany obiekt HMI jest zgodny z oryginałem. Brak pełnego Validate i Build Target oraz sprawdzenia aktualnych odwołań po migracji.
- **Stanowisko** · bez połączenia z urządzeniami, wgrania, importu FANUC i prób fizycznych FAT/SAT. Do potwierdzenia pozostają źródła I/O i blokad, OL, kierunki i krańcówki, reakcje na utratę danych i energii, EUROMAP oraz klasy alarmów. Nie zastąpiono ich stałymi. Na 104 i 114 pozostawiono „Brak danych” dla V11/V12 do wyjaśnienia opisów i potwierdzeń rygli. [Plan integracji i odbioru](../../docs/station-integration.md)

## Powtórzenie prób

Z katalogu repozytorium wykonaj poniższe polecenia. Ostatnie dwa wymagają lokalnych klas symulacji HMIG2U_HMIDT351 z 17 grudnia i instalacji Vijeo 6.3.

```text
python -B tools/check_plc_release.py
node tools/check_review_vijeo.js
python -B outputs/review-vijeo-20261218/proby_proces.py
python -B tools/build_vijeo_indicators.py --check
python -B tools/check_vijeo_java.py
```

## Identyfikacja SHA-256

| Zawartość | SHA-256 |
|---|---|
| Zapis źródłowy plc_soft.project | `710efa4951d90eac69067ec4b2798252afcf0281393aeb08bbeb67e2ea360517` |
| Projekt PLC po poprawkach | `43414b8f6f531dd23c0e2020f2cce6eeff41b9420b85628fcbf0bc638e246680` |
| XML po kompilacji | `83075e265a582bc2985297310d4559a10aef47718bcd6aab2175efd15d05ffa5` |
