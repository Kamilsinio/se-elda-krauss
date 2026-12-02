# Źródła P0001-Krauss

| Materiał | Lokalizacja i zastosowanie |
| --- | --- |
| Wymagania wejściowe | [Wytyczne.docx](Wytyczne.docx). Uzgodnione doprecyzowania są w [opisie procesu](../station-integration.md). |
| Schemat elektryczny | [P0001, rew. 01](<Schemat elektryczny.PDF>). Napęd windy s. 8, sieć i PLC s. 10–11, EUROMAP 67 s. 39–41, EUROMAP 73 s. 42–43, przewodowe I/O robota s. 44–46, Festo s. 52–63. |
| Aktualny arkusz urządzeń | Współdzielony `02_docs/IO map v2.0.xlsx`. Arkusz dostarcza oznaczenia, połączenia i offsety Festo. Bieżące przypisania w ST i braki do odbioru są w [mapie I/O Krauss](../io-mapping-krauss.csv). |
| Pneumatyka | Współdzielony `03_diagrams/2026-10-28 - P0001 - robot  pneumatyka.PDF`. Rozbieżności portów F-2680 wymagają potwierdzenia na chwytaku. |
| PLC i HMI | Projekt natywny `plc_project/plc_soft.project` jest w katalogu `krauss`, obok `krauss-code-repo`. [Kopia z trybem serwisowym windy](../../outputs/elevator-service) zawiera projekt i jego eksport symboli. Współdzielony `04_software/02_plc/` zawiera eksport symboli, a `03_hmi/` wzorce Vijeo. |
| Backup FANUC | Współdzielony `04_software/04_robot/20261020-FROM_ROBOT/` zawiera kopię kontrolera V9.40P/80. Kopia V9.40P/91 w [ROBOT/bcp](../../ROBOT/bcp) pochodzi z ROBOGUIDE. |

Współdzielone ścieżki są względem katalogu `P0001-Krauss`. Sumy SHA-256 lokalnych kopii są w [manifeście](manifest.json).
