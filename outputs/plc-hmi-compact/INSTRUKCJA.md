# Krauss — ograniczona konfiguracja symboli HMI

Projekt powstał z zapisanej przez uruchamiającego kopii `plc_krauss_manual_ack.project` z 19.12.2026, 14:16:35. Zmodyfikowano wyłącznie obiekt Symbol Configuration. Kompilacja zakończyła się z 0 błędami i 1 istniejącym ostrzeżeniem Industrial Ethernet Manager. Porównanie potwierdziło identyczną treść 221 obiektów ST przed zmianą i po niej (łącznie z CheckBounds).

Powyższy log dotyczy skompilowanego wydania `3aa3bf2`. Plik projektu zapisany na stanowisku o 14:31:34 stanowi późniejszą kopię roboczą uruchamiającego i wymaga ponownej walidacji przed pobraniem.

| Eksport | Wersja poprzednia | Wersja ograniczona |
|---|---:|---:|
| Pola GVL | 1808 | 661 |
| Pola razem z Constants | 1816 | 669 |
| Pola wymagane przez aktualne ekrany, skrypty i mapę wskazań | 566 | 566 |

Typy i uprawnienia 661 zachowanych pól GVL są identyczne. Tablica alarmów `entries[0..63]` udostępnia wyłącznie pole `active`, którego wymagają aktualne ekrany. Zachowano wszystkie potrzebne pola `activeRows` i udokumentowane wskazania planowane w HMI.

## Aktualizacja bez pojedynczego usuwania zmiennych

1. Otwórz [plc_krauss_compact_hmi.project](plc_krauss_compact_hmi.project). Projekt zawiera aktualną kopię HMI. W Symbol Configuration wybierz **Export Symbols to Vijeo-Designer**.
2. Otwórz osadzone Vijeo-Designer. W **Variables → Import Variables From SoMachine…** odśwież symbole z nowej konfiguracji. Zaznacz wszystkie udostępnione symbole w nowym eksporcie. Jeśli edytor wymaga pliku, dostępny jest [XML](plc_krauss_compact_hmi.KEB1.Application.xml).
3. Wykonaj **Validate** i **Build Target**. Jeżeli Vijeo zachowa nieistniejące już pola starych struktur, sprawdź komunikaty walidacji przed aktualizacją PLC. Nie kasuj ręcznie całej listy zmiennych ani powiązań ekranów. Wymaga to potwierdzenia aktualizacji struktur w Vijeo.
4. Po udanej walidacji na postoju zaktualizuj aplikację PLC oraz HMI zgodnie z procedurą stanowiska. W IO Manager wybierz domyślną grupę `SOM_KEB1`, `ScanRate = Medium` (250 ms). Zmianę na Fast (50 ms) rozważ po sprawdzeniu rzeczywistej częstotliwości aktualizacji. Pole User Defined przyjmuje czas w minutach i sekundach.
5. Na HOME obserwuj przez 60 s `GVL_Station.ManualFrameReady`, `PRG_Main.vijeoRead.frameWatchdog.Q`, `heartbeatWatchdog.Q` i `frameConsistent`. Po potwierdzeniu stabilności przejdź do próby Manual.

[Log kompilacji](generate-code.txt) · [Eksport konfiguracji symboli](symbols-compact.export) · [Instrukcja poprzedniego wariantu Manual](../plc-manual-frame-ack/INSTRUKCJA-HMI.md) · [Odtwarzanie konfiguracji](../../tools/hmi_compact/README.md)
