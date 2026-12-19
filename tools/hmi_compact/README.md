# Odtwarzanie kompaktowej konfiguracji HMI

Plan bazuje na pełnym eksporcie projektu `plc-manual-frame-ack`, wykazie odwołań z `outputs/hmi-communication-audit/zmienne-hmi.csv` oraz generatorze akcji i mapie wskazań `outputs/vijeo-fix`.

1. Z katalogu repozytorium wykonaj `python -B tools/hmi_compact/plan.py`. Plan powstaje w ignorowanym katalogu `tmp/hmi-symbol-compact/`.
2. Skopiuj projekt `outputs/plc-manual-frame-ack/plc_krauss_manual_ack.project` do `tmp/hmi-symbol-compact/plc_krauss_compact_hmi.project`. Skrypt natywny zmienia wyłącznie tę kopię.
3. Uruchom `tools/hmi_compact/compact.py` przy pomocy ScriptEngine Machine Expert V2.3. Skrypt eksportuje, ogranicza oraz importuje Symbol Configuration, sprawdza treść źródeł PLC i wykonuje Generate Code.
4. Uruchom `python -B tools/hmi_compact/verify.py`. Kontrola sprawdza komplet wymaganych pól oraz ich typy i uprawnienia. Jeśli nie ma nowego XML w `tmp/`, weryfikuje zapisany eksport z wydania kompaktowego.

Po zmianach ekranów lub akcji wykonaj Build Target i `python -B tools/hmi_compact/audit.py`. Raport powstanie w `tmp/hmi-symbol-compact/zmienne-hmi.csv`. Użyj `python -B tools/hmi_compact/plan.py --audit tmp/hmi-symbol-compact/zmienne-hmi.csv`, aby wyliczyć plan z nowego wykazu.
