# Dowody i powtórzenie prób

**18.12.2026 · [Przegląd PLC i HMI](README.md)**

## Wersja i zakres

Podstawą jest plik `04_software/02_plc/ME_project/plc_soft.project` w katalogu P0001-Krauss oraz stan roboczy repozytorium `se-elda-krauss` przy HEAD `8ffb0fd`. Zestaw testowy uwzględnia zastane lokalne zmiany w `tools/check_plc_review.py`, `tools/check_station.py` i `tools/check_station_integration.py`. Również para `plc-commissioning-single` w repozytorium różni się od HEAD. Nie zmieniałem tych plików.

| Plik | SHA-256 |
|---|---|
| plc_soft.project, 13.10 | `710efa4951d90eac69067ec4b2798252afcf0281393aeb08bbeb67e2ea360517` |
| plc_soft.KEB1.Application.xml, 13.11 | `1236e1dff38eb2f6d5f9e7426337eef35eb7a60df0d482f62b1d9815527557a7` |
| plc_soft.SwxCF, zapisany projekt HMI | `d5010632d8abee29e56662bfd2db2b0ba7c1eebb80cb2f9248ffdbcb6dc6414f` |
| plc-commissioning-single.project, repozytorium | `cbec71837f4c121858f073aca6a1268a537c2912c0c91badf7e16e2629c06800` |
| plc-commissioning-single.KEB1.Application.xml, repozytorium | `e923de7bd543b42a275bf79c5459cacb860e14d1ecfef0f95af1005d8edf06da` |

### Machine Expert

Uruchomiłem Logic Builder Shell V2.3 bez interfejsu na roboczej kopii `plc_soft.project`. Z aplikacji KEB1 odczytałem 226 obiektów tekstowych. Wszystkie 220 pozycji ST z repozytorium ma odpowiednik. Z dziesięciu różnic przy porównaniu wierszy osiem wynika z komentarzy LEGACY, a dwie z zapisu jednostek TIME (`T#0MS` i `T#25S`). Pięć kolejnych obiektów to dodatkowe typy opisane w przeglądzie. Szósty to systemowa funkcja CheckBounds. Po kompilacji porównałem wygenerowany XML i sprawdziłem ponownie sumy plików źródłowych.

Wybrane komunikaty z oddzielnego Generate Code

```text
Objects 226
------ Build started: Application: KEB1.Application -------
Build: Warning: If the Industrial Ethernet Manager is used, the post configuration of the Ethernet port is ignored (even if set by the Controller Assistant).
Build: Information: Number of published symbols: 2003
Build: Information: Memory area 4 contains  Data, Code and Nonsafe data: size: 10436608 bytes, highest used address: 1469664, largest contiguous memory gap: 8966944 bytes (85 %)
Additional code checks complete -- 0 errors
Build complete -- 0 errors, 1 warnings : Ready for download
```

Licznik symboli kompilatora ma inny zakres niż [porównanie końcowych pól GVL po rozwinięciu struktur i tablic](symbole.md). Ostrzeżenie dotyczy ignorowania postkonfiguracji portu przy użyciu Industrial Ethernet Manager. Wynik kompilacji nie potwierdza ustawień urządzeń ani wykonania akcji HMI.

### HMI

Porównano osadzony projekt z zapisanym `plc_soft.SwxCF`, odniesienia obiektów, teksty skryptów, eksport XML oraz klasy poprzedniego runtime. Wynik 66/66 dotyczy dekodowania kodów z instrukcji przez interpreter ST. Model dostarcza ramki i heartbeat. Nie wykonuje skryptów Java na panelu ani nie mierzy czasu ich obsługi. Zachowania skryptów przy rzeczywistym planowaniu zadań, zaniku jakości, przerwaniu While Touch, szybkim kliknięciu i restarcie trzeba jeszcze sprawdzić w Vijeo i na docelowym sprzęcie.

### Testy repozytorium

Polecenie `python -B tools/check_plc_release.py` zakończyło się kodem **0**. Przeszło **13/13 kontroli, 252 testy zachowania i czytelności**. W tym zestawie są kontrole generatorów, struktury i kontraktów oraz testy ST i LS. Natywną kompilację PLC wykonałem osobno. Nie było importu FANUC, zmian online, fizycznych prób EtherNet/IP, Festo, Krauss, FAT ani SAT.

## Dodatkowe próby diagnostyczne

Polecenia poniżej można powtórzyć w katalogu `se-elda-krauss`. Używają lokalnego interpretera z `tools`, mechaniki modelowej i syntetycznych potwierdzeń. Nie wymagają połączenia z urządzeniami. Dane w skryptach służą wyłącznie do odtworzenia konkretnych ścieżek. Nie są nastawami maszynowymi.

```powershell
python -B -X utf8 outputs/review-vijeo-20261218/proby_vijeo.py
python -B -X utf8 outputs/review-vijeo-20261218/proby_manual.py
python -B -X utf8 outputs/review-vijeo-20261218/proby_proces.py
```

Każdy z trzech skryptów zakończył się kodem **1**, który oznacza wykrytą rozbieżność. Wyniki są niezależne od głównego zestawu. Próba ARM modeluje restart bez czyszczenia `xReq`, a próba V509 celowo porównuje dotychczasowe zero z ważną ramką neutralną. Po zmianie skryptów HMI należy odpowiednio zaktualizować model wysyłki i zachować stary przebieg jako próbę negatywną. Poprawny PLC powinien nadal odmawiać ARM przy aktywnym żądaniu. Dla B201 i dodatkowych ramkowych prób negatywnych sygnały wejściowe wstrzyknięto bezpośrednio do modelu.

### [proby_vijeo.py](proby_vijeo.py)

```text
Próby offline ST. Sygnały HMI i urządzeń są symulowane.
OK  dekoder FB_VijeoRead, 66/66 gestów. Sekwencja neutralna → nacisk → przytrzymanie → neutralna.
PROBLEM HMI  modeAuto. Po restarcie REQ=ACK=1 blokuje ARM. Po skasowaniu REQ i kolejnym ARM powstaje nowa sesja.
PROBLEM HMI  robotDisable. Po restarcie REQ=ACK=1 blokuje ARM. Po skasowaniu REQ i kolejnym ARM powstaje nowa sesja.
PROBLEM HMI  elevatorMaintenanceToggle. Po restarcie REQ=ACK=1 blokuje ARM. Po skasowaniu REQ i kolejnym ARM powstaje nowa sesja.
PROBLEM HMI  V509, wyzerowanie całej ramki. Kod usterki 60. Brak potwierdzenia zakończenia przedmuchu.
OK  V509, świeża ramka neutralna grupy 5. Kod usterki 0. Przedmuch zakończony.
```

### [proby_manual.py](proby_manual.py)

```text
Próby offline ST. Sygnały i zezwolenia pochodzą z modelu.
PROBLEM V203 po puszczeniu (WORK, HOME). Zero i neutralna (False, True), sama neutralna (False, False).
PROBLEM Stara próbka 17 po neutralnej 18. V203 WORK=True.
PROBLEM Kod 272. V203 WORK=True, V201 WORK=True.
PROBLEM Trzymana Góra na B201 i po zaniku B201. Napęd False → True.
PROBLEM Trzymany Dół. Napęd True → False przy 5 Hz, transferBusy=True.
PROBLEM Stary klucz modeManual, ACK=True, wynik=1, xHmiManualMode=False.
PROBLEM Stary klucz resetFaults, ACK=True, wynik=1, xResetAll=False.
INFO  Apply ST.1 bez Wczytaj, recovery=True, przyjęto=True.
PROBLEM Po Apply. HMI xAllowed=True, walidacja canApply=False.
PROBLEM Uzgodnienie przyjęte=True. (rewizja, ms) (1, 22) → (0, 10).
PROBLEM Trzymany S4, S7 w skanie 2. Żądanie w skanach [2], dolna taśma w [7, 8, 9].
```

### [proby_proces.py](proby_proces.py)

```text
Próby ST offline. Sygnały i mechanika są symulowane. Brak połączenia z urządzeniami.
[ROZBIEŻNOŚĆ] BOX / Stop S4
  P3/P4 w modelu (0, 1), HMI (1, 0), dane ważne=1, postój rozliczony=1, Start=1, krok=50, ID przyjęte/zakończone=1/0.
  Oczekiwano rozliczenia transferu i zgodności P3/P4 przed zgłoszeniem postoju.
[ROZBIEŻNOŚĆ] BOX / Pauza HMI
  P3/P4 w modelu (0, 1), HMI (1, 0), dane ważne=1, postój rozliczony=1, Start=1, krok=50, ID przyjęte/zakończone=1/0.
  Oczekiwano rozliczenia transferu i zgodności P3/P4 przed zgłoszeniem postoju.
[ROZBIEŻNOŚĆ] 112 / V203, alarm 14 niekrytyczny
  Łączność ATV320 [0, 0, 1, 1, 1], komenda AP14 WORK [1, 0, 0, 0, 0].
  Oczekiwano braku WORK od pierwszego skanu zaniku do ponownego naciśnięcia.
[ROZBIEŻNOŚĆ] 3 / Reset przy zgłaszanym ruchu FANUC
  Postój robota=0, Reset PLC=1, impuls resetu klamki w kolejnym skanie=1.
  Oczekiwano odmowy globalnego resetu przy braku postoju robota (kryterium przeglądu).
[OK] 112 / serwis, ważność OL=1
  KF601=1, zgoda na jazdę w górę=1, GIATV.i_xFwd=1, sManualReason='Sprawdz postoj robota i aktywne alarmy.'.
  Oczekiwano zgodności zgody HMI z komendą napędu przy trzymanym kierunku. Tekst podano pomocniczo.
[ROZBIEŻNOŚĆ] 112 / serwis, ważność OL=0
  KF601=1, zgoda na jazdę w górę=1, GIATV.i_xFwd=0, sManualReason='Sprawdz postoj robota i aktywne alarmy.'.
  Oczekiwano zgodności zgody HMI z komendą napędu przy trzymanym kierunku. Tekst podano pomocniczo.
[ROZBIEŻNOŚĆ] 201 / pojedyncze gesty EUROMAP, tylko logika ST
  KF202/203/205/206, komendy logiczne [1, 1, 0, 0], kody odmowy [0, 0, 0, 0].
  Oczekiwano jednoznacznej odmowy, gdy blokada uniemożliwia wykonanie żądania.
Liczba rozbieżności w 7 próbach wynosi 6.
```
