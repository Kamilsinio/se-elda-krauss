# GAP-05 · uruchomienie BOX

18 grudnia 2026 · Machine Expert V2.3 · M241 · Vijeo Designer 6.3

Uzgodnienia uruchamiającego zamykają zakres funkcjonalny interfejsu EUROMAP dla Pojemników (BOX). Blistry są osobnym zakresem do potwierdzenia. Odbiór fizyczny zmienionego programu BOX pozostaje przed uruchamiającym.

## Pliki

| Plik | Przeznaczenie |
|---|---|
| [plc_krauss_gap05.project](plc_krauss_gap05.project) | Skompilowana kopia aktualnego PLC. Zachowano osadzony obiekt HMI z zapisanej kopii użytkownika. |
| [plc_krauss_gap05.KEB1.Application.xml](plc_krauss_gap05.KEB1.Application.xml) | Eksport symboli z tej kompilacji. |
| [Interaktywny wykaz Vijeo](../vijeo-fix/akcje.html) | Akcje i wiązania, w tym cztery przyciski na 201 oraz Reset stanu na HOME. |
| [Instrukcja Vijeo](../../docs/commissioning-vijeo.md) | Zdarzenia, zmienne i próby panelu. |
| [FANUC BOX](../../fanuc-robot/BOX/) | Aktualne programy, w szczególności BX_IMM, BX_FULL i BX_STOP. |
| [GAP-05](../../docs/station-integration.md) | Uzgodnienia i status uruchomienia. |
| [Generate Code](generate-code.txt) | Wynik dwóch kompilacji kopii PLC. |

## Zmiany

- Wtrysk rejestrowany na KF102 po KF202. Otwarcie po KF203 i KF103 kończy cykl formy. KF101 jest ważny dopiero po pełnym otwarciu.
- KF201 i zgoda SPACE_ENTRY korzystają z aktualnego obrazu strefy, pełnego otwarcia, rezerwacji i wcześniejszego wycofania KF202. Niezależny układ bezpieczeństwa został odebrany przez uruchamiającego.
- KF206 i KF205 są aktywne tylko po pełnym otwarciu. BOX wysuwa wyrzutnik po wjeździe, pobiera partię, cofa wyrzutnik i wyjeżdża. Następne zamknięcie wymaga cofniętego wyrzutnika i rozliczonego pobrania.
- Odrzut obejmuje całą partię. Robot odbiera dostępne detale do braków/próbek. Brak podciśnienia przy pobraniu odrzutu jest dopuszczalny, utrata wcześniej uzyskanego podciśnienia zgłasza błąd.
- KF204 w stanie wysokim zezwala Krauss na pracę samodzielną. KF211 i KF403 są niewykorzystywane. Pozwolenia rdzeni są wyzerowane.
- W Manual na ekranie 201 ponowny nacisk przełącza KF202, KF203, KF205 lub KF206. Utrata warunków zgody, zmiana ekranu lub Auto kasują stan ręczny. Operator uruchamia ruch na wtryskarce.
- Start rzeczywistej produkcji Blistry wymaga potwierdzenia jej osobnej sekwencji (immTraySequenceVerified).

## Weryfikacja

- Generate Code przed zapisem i po otwarciu projektu dało 0 błędów i 1 ostrzeżenie istniejące w bazie (Industrial Ethernet Manager). Porównano wszystkie 220 źródeł ST po ponownym otwarciu.
- Rozwinięty eksport zawiera 1807 pól o tych samych typach i uprawnieniach co poprzednia kopia. Osadzony obiekt HMI zachowano bajt w bajt z zapisanej kopii użytkownika.
- Kontrola wydania dała 18/18 kontroli i 281 testów logiki oraz czytelności. Po końcowych poprawkach ponowiono 49 prób integracyjnych oraz próby monitorowania cyklu, uzgodnienia stanu i zezwoleń 201; wszystkie przeszły. 20 prób akcji HMI i kompilacja 216 skryptów Jikes przeszły. Pełny Validate i Build Target w Vijeo, natywny import LS oraz fizyczny odbiór zmienionego programu pozostają do wykonania.

## Próby BOX po zastosowaniu zmian

1. KF202 → KF102 → KF203 → KF103, jeden wtrysk i ważny wynik KF101 dopiero po KF103.
2. Wjazd po pełnym otwarciu i wycofaniu KF202, wysunięcie wyrzutników, pobranie, cofnięcie, wyjazd i dopiero następne zamknięcie.
3. Odrzut całej partii przy częściowym pobraniu. Brak oczekiwania na brakujące podciśnienia, rozliczenie całej partii i kierunek zrzutu braków/próbek.
4. KF204 w trybie bez robota oraz cztery zezwolenia 201. Przełączenie po ponownym nacisku, wygaszenie po utracie warunków i właściwe wskazania.
5. Procesowy Stop podczas zamykania i odrzucenie nieprawidłowej sekwencji. Sprawdzenie ponownego Startu po uzgodnieniu.

Wtryskarka nie dostarcza osobnego sygnału zdrowia interfejsu i jego zasilania ani dodatkowego DI blokady formy. W procedurze wejścia wykorzystano warunki potwierdzone przez uruchamiającego.
