from __future__ import print_function
import codecs
import json
import os

def get(member, key):
    try:
        value = getattr(member, key)
        if value is not None:
            return unicode(value)
    except Exception:
        pass
    return None

def parameters(items, depth=0):
    rows = []
    for index in range(len(items)):
        try:
            item = items[index]
        except (ValueError, IndexError):
            continue
        row = dict((key, get(item, key)) for key in ('id', 'name', 'identifier', 'value'))
        try:
            mapping = item.io_mapping
            if mapping is not None:
                row['variable'] = get(mapping, 'variable')
        except Exception:
            pass
        if depth < 4:
            try:
                children = parameters(item, depth + 1)
                if children:
                    row['children'] = children
            except (TypeError, ValueError, IndexError):
                pass
        rows.append(row)
    return rows

work = os.path.dirname(os.path.abspath(__file__))
report = {}
for filename in ('baseline.project', 'plc-revised.project'):
    project = projects.open(os.path.join(work, filename))
    try:
        result = dict(task=[], devices={})
        for item in project.find('MAST', True):
            pous = [get(pou, 'name') or unicode(pou) for pou in item.pous]
            result['task'].append(dict(interval=get(item, 'interval'), priority=get(item, 'priority'), pous=pous))
        for name in ('FANUC_Robot_R30iB_Plus', 'Industrial_Ethernet_Manager', 'Altivar_320'):
            result['devices'][name] = []
            for item in project.find(name, True):
                if not hasattr(item, 'device_parameters'):
                    continue
                device = dict(parameters=parameters(item.device_parameters), connectors=[])
                for connector in item.connectors:
                    entry = dict(identifier=get(connector, 'identifier'))
                    if hasattr(connector, 'parameters'):
                        entry['parameters'] = parameters(connector.parameters)
                    device['connectors'].append(entry)
                result['devices'][name].append(device)
        report[filename] = result
    finally:
        project.close()
with codecs.open(os.path.join(work, 'native-io-audit.json'), 'w', 'utf-8') as out:
    json.dump(report, out, ensure_ascii=False, indent=2)
print('Offline device and MAST audit complete.')
