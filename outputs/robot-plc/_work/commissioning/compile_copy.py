from __future__ import print_function

import codecs
import json
import os
import re
import sys

work = os.path.dirname(os.path.abspath(__file__))
old_work = os.path.join(os.path.dirname(work), 'plc-s5-stop-20261217')
with codecs.open(os.path.join(old_work, 'apply_native.py'), 'r', 'utf-8') as helpers:
    helper_source = helpers.read().replace('\r\n', '\n')
    exec(helper_source.split('\nwork = os.path.dirname', 1)[0])
with codecs.open(os.path.join(work, 'changes.json'), 'r', 'utf-8') as source:
    changes = json.load(source)
project = projects.open(os.path.join(work, 'plc-commissioning.project'))
try:
    app, = project.find('Application', True)
    conflicts = []
    for change in changes:
        name = change['name']
        items = [obj for obj in app.find(name, True) if obj.has_textual_declaration]
        if name == 'PRG_Main' and len(items) > 1:
            items = [obj for obj in items if 'driveAdapter(Cmd := station.Outp.drive' in
                     obj.textual_implementation.text]
        if change['base'] is None:
            obj = items[0] if items else app.create_pou(name, PouType.FunctionBlock)
            declaration, body = parts(change['source'], True)
            obj.textual_declaration.replace(new_text=declaration)
            obj.textual_implementation.replace(new_text=body)
            continue
        if len(items) != 1:
            conflicts.append('%s: %s objects' % (name, len(items)))
            continue
        obj = items[0]
        has_body = obj.has_textual_implementation
        documents = [obj.textual_declaration] + ([obj.textual_implementation] if has_body else [])
        for doc, old, new in zip(documents, parts(change['base'], has_body), parts(change['source'], has_body)):
            try:
                replaced = merge_text(old, new, doc.text)
                if replaced is not None:
                    doc.replace(new_text=replaced)
            except ValueError as error:
                conflicts.append('%s: %s' % (name, error))
    if conflicts:
        raise ValueError('\n'.join(conflicts))
    app.generate_code()
    messages = [dict(severity=str(message.severity), text=message.text)
                for category in system.get_message_categories()
                for message in system.get_message_objects(category, Severity.Error | Severity.Warning)]
    with codecs.open(os.path.join(work, 'native-build.json'), 'w', 'utf-8') as report:
        json.dump(messages, report, ensure_ascii=False, indent=2)
    if any(message['severity'] == 'Error' for message in messages):
        raise ValueError('Generate Code returned errors')
    project.save()
    print('Compiled and saved offline project copy.')
finally:
    project.close()
