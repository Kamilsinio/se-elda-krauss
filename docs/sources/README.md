# Źródła P0001-Krauss

| Materiał | Lokalizacja i zastosowanie |
| --- | --- |
| Wymagania wejściowe | [Wytyczne.docx](../../info-from-client/Wytyczne.docx) w `info-from-client/`. Uzgodnione doprecyzowania są w [opisie procesu](../station-integration.md). |
| Schemat elektryczny | [P0001, rew. 01](<../../info-from-client/Schemat elektryczny.PDF>). Napęd windy s. 8, sieć i PLC s. 10–11, EUROMAP 67 s. 39–41, EUROMAP 73 s. 42–43, projektowane przewodowe I/O procesowe robota s. 44–46, Festo s. 52–63. Przewody procesowe FANUC pokazane na tych arkuszach są na stanowisku nieobszyte. |
| Aktualny arkusz urządzeń | Współdzielony `02_docs/IO map v2.0.xlsx`. Arkusz dostarcza oznaczenia, połączenia i offsety Festo. Bieżące przypisania w ST i braki do odbioru są w [mapie I/O Krauss](../io-mapping-krauss.csv). |
| Pneumatyka | Współdzielony `03_diagrams/2026-10-28 - P0001 - robot  pneumatyka.PDF`. Rozbieżności portów F-2680 wymagają potwierdzenia na chwytaku. |
| PLC i HMI | Projekt natywny `plc_project/plc_soft.project` jest w katalogu `krauss`, obok `krauss-code-repo`. [Aktualna kopia uruchomieniowa PLC i HMI](../../outputs/plc-hmi-compact/INSTRUKCJA.md) zawiera projekt i jego eksport symboli. Kopia z wcześniejszym trybem serwisowym windy jest dostępna w historii Git (`3aa3bf2`, `outputs/elevator-service`). Współdzielony `04_software/02_plc/` zawiera eksport symboli, a `03_hmi/` wzorce Vijeo. |
| Backup FANUC | Najnowsza [fizyczna kopia kontrolera V9.40P/80](../../fanuc-robot/bcp/bcp-rob-20261217-1025/) pochodzi z 17.12.2026. Starszy backup z 20.10.2026 jest w katalogu współdzielonym `04_software/04_robot/20261020-FROM_ROBOT/` i historii Git (`3aa3bf2`, `fanuc-robot/docs/Robot M20iD/backup`). |

Współdzielone ścieżki są względem katalogu `P0001-Krauss`. [Manifest](manifest.json) opisuje kopie źródeł zapisane w `docs/sources/`.
