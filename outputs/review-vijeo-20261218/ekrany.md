# Co skorygować w Vijeo 6.3

**Projekt plc_soft · HMIG2U_HMIDT351 · 18.12.2026**  
Numery obiektów dotyczą zapisanego projektu. Numery wierszy odnoszą się do `Panel<numer>.java` w lokalnym katalogu `Vijeo-Designer 6.3/_sim/HMIG2U_HMIDT351` z 17.12.2026. Posłużyły do identyfikacji obiektów i ich etykiet. Bieżące odniesienia sprawdzono w zapisanych strumieniach projektu. Zmiany należy wykonywać w edytorze Vijeo na kopii. Wygenerowane klasy służą wyłącznie do odczytu.

## Zakres migracji

W rozdziale 3 [instrukcji](../../docs/commissioning-vijeo.md#L116) występuje 66 obiektów. Wszystkie istnieją. W zapisanym projekcie jest już pięć skryptów, czyli HOME On Open, `Manual_100ms` i trzy akcje HOME / `Commutateur01`. Pozostałe 65 przycisków czeka na migrację. Przed ich powieleniem popraw także pierwotny skrypt zwolnienia na HOME. Osobno wyłącz zapis z 113 / `Commutateur11`. Rozdział 4 obejmuje jeszcze trzy przyciski i obsługę ARM.

W tabeli skróty `C` i `V` oznaczają odpowiednio `Commutateur` i `Voyant`. Ścieżki bez nazwy GVL zaczynają się od `GVL_HMI.`. Poniższe poprawki wynikają z przeglądu, nie zostały wprowadzone.

| Panel i obiekt | Co jest obecnie | Działanie przed odbiorem |
|---|---|---|
| 1 / C01, C04 i 3 / C03 | Manual na HOME ma już skrypty. Reset na HOME i Alarmach wymaga migracji. Stary `xReq` i nowy DINT mają różne znaczenie. | Wybór Manual tylko z HOME. Reset z HOME ma bazę 0 i kod 2, z Alarmów bazę 20 i kod 22 łącznie. Odseparuj ACK alarmu od Resetu i potwierdzaj wynik żądania. |
| 101 / V08, V01, V02, V34, V35 | Wszystkie pięć czyta `hmiV2.station.dataValid`, w. 532, 567, 602, 1692, 1727. | Dla P1…P3 użyj `vijeo.occupied[0..2]` i `positionsValid`. Dla bariery użyj `hmiIo.barrierBlocked` i `barrierValid`. Dla komendy taśmy użyj `hmiStatus.xConvTopRunning`. [Wiązania](../../docs/hmi-instructions.md#L131) |
| 111 / C05 i V01, V02, V08, V34, V35 | C05 wskazuje `modeAuto.xReq`, w. 1435. Pięć wskaźników wznowienia powtarza alarm o indeksie 1, w. 1682–1822. | C05 przenieś na V103/V104 HOME, grupa 1, kod 128 (ManualOwner = 1048704). Wskaźniki przypisz do `vijeo.localRestartRequired` według par V101…V110, z indeksami 1, 2, 3, 0, 4. [Kolejność](../../docs/hmi-instructions.md#L161) |
| 112 / V12, V13, V14 | Odczyty WORK, HOME i komendy V203 mają właściwe nazwy, w. 911–931. Brakuje powiązania z ważnością każdego kanału. | Pokaż „Brak danych” przy złej jakości lub braku `vijeo.valid.ind_V203_WP`, `ind_V203_HP` lub `ctrl_V203` dla odpowiedniej lampki. Oddziel komendę od potwierdzenia położenia. [Publikacja PLC](../../MachineExpert/Modules/Vijeo/FB_VijeoPublish.st#L250) |
| 103 i 113 / V03, V07, V14 | V03 przy V301 czyta B304, w. 548 i 527. V07 i V14 opisane jako praca pokazują alarmy 8 i 9. | Podłącz V03 do `vijeo.value.ind_V301_HP` wraz z ważnością. Rozdziel ostrzeżenia od komend `vijeo.unloadCoils[0..1].home/work`. Na 113 wyłącz C11, łącznie z zapisem po zwolnieniu. [ST.3](../../docs/hmi-instructions.md#L243) |
| 104 i 114 / V39, V48, V40, V49, V43, V06, V07, V09…V12 | V39 i V48 pokazują V201/V202 z windy, V40 i V49 alarmy windy. Siedem wskaźników czyta B204. Na 114 w. 675–1221. | Użyj `vijeo.value.ctrl_V401` i `ctrl_V402` oraz ich ważności. Alarm osłon ma indeks 10. Dla każdego opisu dostępu dobierz właściwe `hmiStatus.xStorage…`, wejścia zezwoleń i potwierdzenia rygli. Nie pokazuj zgody na podstawie pozycji windy. |
| 115 / V509…513 | Wspólny Release może przerwać zatwierdzony przedmuch. Bieżący XML pomija `GVL_Robot.Plant.manualGripperHandover`. | Odbierz przebieg od żądania przez zwolnienie do `blowAck`, oddzielnie przerwę danych i utratę warunków. Przedmuchy pozostaw nieaktywne do zatwierdzenia reakcji. |
| 121, 122 / NumericDisplay09 | Pole rewizji bufora pozwala na edycję, choć PLC przepisuje je przy publikacji. Ekran 122 wyświetla częstotliwości bez części dziesiętnej. | Ustaw rewizję jako odczyt, częstotliwości w Hz z jedną cyfrą po przecinku. Po Apply porównaj nową rewizję i wartości aktywne. [Publikacja](../../MachineExpert/Modules/Vijeo/FB_VijeoPublish.st#L92) |
| 123 / C09, C02, C03 | W. 1055, 1087, 1119 używają ST.2. Wczytaj i Zastosuj są też zamienione. | Dwa pierwsze naprawiają kody z rozdziału 3, odpowiednio 14 i 13 w grupie 7. C03 wyłącz do poprawnego podłączenia `station3ResetState` przez transakcję. Zweryfikuj brak zmian w ST.2. |
| 125 / C09, C02 i czasy chwytaka | W. 511 i 542 wiążą Wczytaj z Apply, a Zastosuj z Reload. Czasy są zapisywane z PLC. | Zablokuj oba przyciski do przywrócenia funkcji i pełnego protokołu ST.5. Pięć czasów tylko do odczytu. [ST.5](../../docs/hmi-instructions.md#L368) |
| 201 / V23 | „Robot w HOME” czyta `hmiV2.cmd.resetFaults.xReq`, w. 1182. | Podłącz `hmiV2.state.xRobotHomeValid`. Rozróżnij brak aktualnych danych robota od braku HOME. [Źródło HOME](../../MachineExpert/Modules/RobotController/FB_RobotController.st#L529) |
| 201 / V02, V01, V03, V04, V07…V13 | Wszystkie 11 wejść IMM pokazuje `hmiStatus.xRobotAutoMode`, w. 282, 350–656. | W powyższej kolejności użyj `vijeo.value.ind_KF101` do `ind_KF111` oraz odpowiadających pól `vijeo.valid`. Zachowaj osobne wskazania żądania FANUC, decyzji PLC i wejścia Krauss. [Wiązania IMM](../../docs/hmi-instructions.md#L379) |

### Dwa warunki wspólne

1. Na panelach 101–104 i 111–114 w grafice znaleziono 122 odwołania do `vijeo.value.*` i żadnego do `vijeo.valid.*`. Przy zaniku danych pokaż stan nieznany dla konkretnego kanału. `isDataQualityGood()` sprawdza komunikację ze źródłem zmiennej. Nie potwierdza stanu wyspy Festo ani czujnika za PLC. [Opis metody Schneider Electric](https://www.se.com/es/es/faqs/FA133318/)
2. Dla 201 [opis trybu Podgląd](../../docs/hmi-instructions.md#L378) każe zerować `ManualGroup`. [Akcja okresowa](../../docs/commissioning-vijeo.md#L46) wylicza grupę 6 z numeru panelu i nie odczytuje tej zmiennej. Samo jej wyzerowanie nie blokuje wysyłania. W Podglądzie zablokuj i anuluj żądania również u źródła wysyłki. Zostaw komendy niedostępne do odbioru GAP-05.

[Przegląd i kolejność prac](README.md) · [Brakujące symbole](symbole.md)
