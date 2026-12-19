# Krauss — optymalizacja komunikacji HMI

19.12.2026, audyt plików wygenerowanych przez Vijeo-Designer 6.3 o 14:00:55.

| Parametr | Wartość |
|---|---:|
| Zewnętrzne zmienne PLC w grupie SOM_KEB1 | 1798 |
| Okres tej grupy | 50 ms |
| Zmienne z bezpośrednimi odwołaniami w wygenerowanych ekranach i skryptach | 454 |
| Zmienne bez znalezionego bezpośredniego odwołania | 1344 |
| Akcje globalne co 100 ms | 10 |
| Heartbeat | 1 s |

Rzeczywista liczba odczytów zależy od filtrowania drivera i aktywnego ekranu. Wykaz [zmiennych](zmienne-hmi.csv) dokumentuje przypisania i bezpośrednie odwołania, a nie zmierzony ruch sieciowy.

## Pierwsza próba — konfiguracja Vijeo

1. Na postoju w kopii obecnego projektu otwórz **IO Manager → SoMachine → SOM_KEB1**. Ustaw `ScanRate = Medium` (250 ms). W używanym edytorze User Defined umożliwia ustawienia w formacie mm:ss. Obecne 50 ms dotyczy całej grupy, a grupa 250 ms należy do HMIG2U_HMIDT351 bez zmiennych PLC.
2. Wykonaj Validate. W edytorze **Variables** użyj filtra **Unreferenced Variables**. Usuń z kopii pełne zmienne potwierdzone przez Vijeo jako nieużywane. Indywidualne elementy aktywnych tablic i struktur mogą pozostać. Wykaz CSV pozwala porównać wynik filtra z wygenerowanymi ekranami. Zachowaj działające mapowania symboli, alarmy i funkcje operatora. [Schneider Electric — Unreferenced Variables](https://www.se.com/uk/en/faqs/FA301372/)
3. Jeżeli driver umożliwia osobną grupę skanowania tego samego PLC i przypisanie importowanych pól, ustaw tylko trzynaście pól oznaczonych `SZYBKA` w wykazie CSV w grupie Fast (50 ms). Pozostałe wskazania przypisz do Medium (250 ms).
4. Wykonaj Validate i Build Target. Uruchom Runtime i przez minimum 60 s kontroluj `PRG_Main.vijeoRead.frameWatchdog.Q`, `heartbeatWatchdog.Q`, `frameConsistent`, `GVL_Station.ManualFrameReady` na HOME. Jeżeli nadal występują zaniki, odczytaj wartości ET obu timerów oraz statystyki drivera. W tej próbie układ pozostaje w postoju.

## Uzasadnienie

SoMachine zapewnia wymianę symboli. `isDataQualityGood()` jest natywną informacją o stanie komunikacji dostępnej w HMI. Stan aktualnego trzymania przycisku w PLC wynika z kolejnych próbek `diManualFrame`, a ich zanik powoduje odwołanie polecenia przez watchdog 500 ms. Sesja produkcyjna ma niezależny nadzór 3 s. Ta próba optymalizuje obciążenie komunikacji bez zmiany programu PLC.

Źródła producenta: [jakość danych](https://www.se.com/es/es/faqs/FA133318/), [opóźnienia komunikacji wywołane akcjami cyklicznymi](https://www.se.com/ca/en/faqs/FA347697/), [statystyki komunikacji Vijeo](https://www.se.com/ng/en/faqs/FA273615/).

**Aktualizacja:** ponieważ Vijeo ogranicza zbiorcze usuwanie i edycję importowanych struktur, przygotowano skompilowany [projekt z ograniczonym eksportem symboli](../plc-hmi-compact/INSTRUKCJA.md). Obejmuje 669 pól, z zachowaniem wszystkich potrzebnych powiązań. Odświeżenie importu w Vijeo wymaga odbioru.
