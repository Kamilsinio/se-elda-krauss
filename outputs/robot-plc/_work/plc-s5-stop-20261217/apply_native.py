from __future__ import print_function

import codecs
import difflib
import json
import os
import re
import sys


def parts(text, has_body):
    text = text.replace('\r\n', '\n').replace('\r', '\n').strip('\n')
    if not has_body:
        return (text,)
    end = list(re.finditer(r'^END_VAR[ \t]*$', text, re.M))[-1].end()
    return text[:end], text[end:].strip('\n')


def normalized(text):
    return [line.rstrip() for line in text.strip('\n').split('\n')]


def merge_text(base_text, new_text, native_text):
    before, after, native = map(normalized, (base_text, new_text, native_text))
    if before == after or after == native:
        return None
    if before == native:
        return new_text
    matcher = difflib.SequenceMatcher(None, before, after, autojunk=False)
    for group in reversed(list(matcher.get_grouped_opcodes(2))):
        old_start, old_end = group[0][1], group[-1][2]
        new_start, new_end = group[0][3], group[-1][4]
        old = before[old_start:old_end]
        new = after[new_start:new_end]
        matches = [i for i in range(len(native) - len(old) + 1)
                   if native[i:i+len(old)] == old]
        if len(matches) == 1:
            i = matches[0]
            native[i:i+len(old)] = new
        elif sum(native[i:i+len(new)] == new for i in range(len(native) - len(new) + 1)) != 1:
            raise ValueError('Conflicting change near source lines %s-%s' % (old_start + 1, old_end))
    return '\n'.join(native)


work = os.path.dirname(os.path.abspath(__file__))
project_path = os.path.join(work, 'plc-revised.project')
with codecs.open(os.path.join(os.path.dirname(__file__), 'sources.json'), 'r', 'utf-8') as source_file:
    changes = json.load(source_file)

project = projects.open(project_path)
try:
    applications = project.find('Application', True)
    if len(applications) != 1:
        raise ValueError('Expected one native application, found %s' % len(applications))
    app = applications[0]
    updates = []
    conflicts = []
    new_types = []
    for change in changes:
        name = change['name']
        try:
            items = app.find(name, True)
            if name == 'PRG_Main' and len(items) > 1:
                items = [item for item in items if item.has_textual_implementation and
                         'driveAdapter(Cmd := station.Outp.drive' in item.textual_implementation.text]
            if change['base'] is None and not items:
                new_types.append(change)
                continue
            if len(items) != 1:
                raise ValueError('Expected one object, found %s' % len(items))
            item = items[0]
            documents = [item.textual_declaration]
            if item.has_textual_implementation:
                documents.append(item.textual_implementation)
            for document, base, new in zip(documents,
                    parts(change['base'], len(documents) == 2),
                    parts(change['source'], len(documents) == 2)):
                if name == 'ST_HmiStationStatus' and 'xElevatorMaintenanceActive' not in document.text:
                    fields = '\n'.join(line for line in new.splitlines()
                                       if 'xElevatorMaintenanceActive' in line or 'xElevatorService' in line)
                    match = re.search(r'^.*\bxVfdCommOk\b.*$', document.text, re.M)
                    if not match:
                        raise ValueError('Missing xVfdCommOk anchor')
                    text = document.text[:match.end()] + '\n' + fields + document.text[match.end():]
                else:
                    text = merge_text(base, new, document.text)
                if text is not None:
                    updates.append((document, text))
        except Exception as error:
            conflicts.append('%s: %s' % (name, error))
    with codecs.open(os.path.join(work, 'native-merge.json'), 'w', 'utf-8') as out:
        json.dump(dict(conflicts=conflicts, updates=len(updates), new_types=[x['name'] for x in new_types]), out, indent=2)
    if conflicts:
        raise ValueError('\n'.join(conflicts))
    for change in new_types:
        item = app.create_dut(change['name'])
        item.textual_declaration.replace(new_text=change['source'])
    for document, text in updates:
        document.replace(new_text=text)
    app.generate_code()
    messages = []
    for category in system.get_message_categories():
        for message in system.get_message_objects(category, Severity.Error | Severity.Warning):
            messages.append(dict(severity=str(message.severity), text=message.text))
    with codecs.open(os.path.join(work, 'native-build.json'), 'w', 'utf-8') as out:
        json.dump(messages, out, ensure_ascii=False, indent=2)
    if any(m['severity'] == 'Error' for m in messages):
        raise ValueError('Generate Code returned errors')
    project.save()
    print('Saved compiled offline project copy.')
finally:
    project.close()
