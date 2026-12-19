from __future__ import print_function
import codecs
import copy
import json
import os
import traceback
import xml.etree.ElementTree as ET

root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
here = os.path.join(root, 'tmp', 'hmi-symbol-compact')
def path(name):
    return os.path.join(here, name)

def field(element, name):
    return next(child for child in element if child.get('Name') == name)

def name_of(entry):
    return field(entry, 'SignName').text

def var_name(entry):
    return field(entry, 'VarName').text

class ReplaceSymbolConfig(NativeImportHandler):
    def conflict(self, name, existingObject, newguid):
        if not getattr(existingObject, 'is_symbol_config', False):
            return NativeImportResolve.cancel
        return NativeImportResolve.replace
    def progress(self, name, pastedObject, exception):
        print('Native import:', name, exception)
    def skipped(self, name):
        print('Skipped:', name)

def sources(app):
    return dict((obj.get_name(), obj.textual_declaration.text + '\n' +
                 (obj.textual_implementation.text if obj.has_textual_implementation else ''))
                for obj in app.get_children(True) if obj.has_textual_declaration)

try:
    with codecs.open(path('plan.json'), 'r', 'utf-8') as stream:
        needed = json.load(stream)['members']
    project = projects.open(path('plc_krauss_compact_hmi.project'))
    try:
        app, = project.find('Application', True)
        before = sources(app)
        config, = [obj for obj in project.get_children(True) if getattr(obj, 'is_symbol_config', False)]
        config.export_native(path('symbols-original.export'), recursive=False)
        doc = ET.parse(path('symbols-original.export'))
        objects = dict((obj.get_name(), obj) for obj in project.get_children(True))
        root_selection = next(e for e in doc.iter('List2') if e.get('Name') == 'SelectionSigns')
        type_selection = next(e for e in doc.iter('List2') if e.get('Name') == 'SelectionTypeSigns')
        type_template = copy.deepcopy(type_selection[0])
        field_template = copy.deepcopy(field(type_template, 'SignVariables')[0])
        type_entries = dict((name_of(entry), entry) for entry in type_selection)
        root_names = set(name_of(entry) for entry in root_selection)

        for root_entry in list(root_selection):
            signature = name_of(root_entry)
            required = needed.get(signature, {})
            for variable in list(field(root_entry, 'SignVariables')):
                if var_name(variable) not in required:
                    field(root_entry, 'SignVariables').remove(variable)
            if not len(field(root_entry, 'SignVariables')):
                root_selection.remove(root_entry)

        for signature in sorted(set(needed) - root_names):
            required = needed[signature]
            if signature == 'VERSION' and signature not in objects:
                # The built-in Constants type is exported in full.
                continue
            if signature in type_entries:
                entry = type_entries[signature]
            else:
                obj = objects[signature]
                entry = copy.deepcopy(type_template)
                field(entry, 'SignName').text = signature
                field(entry, 'SignGuid').text = str(obj.guid)
                type_selection.append(entry)
            variables = field(entry, 'SignVariables')
            old = dict((var_name(item), item) for item in variables) if signature in type_entries else {}
            for item in list(variables):
                variables.remove(item)
            for member in sorted(required):
                current = required[member]
                if member in old:
                    variable = old[member]
                else:
                    variable = copy.deepcopy(field_template)
                    field(variable, 'VarName').text = member
                    field(variable, 'VarType').text = current['type']
                    access = {'Read': '1', 'Write': '2', 'ReadWrite': '3'}[current['access']]
                    field(variable, 'VarAccess').text = access
                    field(variable, 'MaxVarAccess').text = '3'
                variables.append(variable)

        doc.write(path('symbols-compact.export'), encoding='utf-8', xml_declaration=False)
        # The saved project is a disposable copy. Native import skips an object
        # with the same identity, so remove only the symbol config on this copy.
        config.remove()
        result = app.import_native(filenames=[path('symbols-compact.export')], handler=ReplaceSymbolConfig())
        print('Import result:', result)
        new_configs = [obj for obj in project.get_children(True) if getattr(obj, 'is_symbol_config', False)]
        print('Symbol configs:', [(obj.get_name(), str(obj.guid), obj.parent.get_name()) for obj in new_configs])
        print('Symbol candidates:', [(obj.get_name(), str(obj.guid), obj.parent.get_name()) for obj in project.get_children(True) if 'symbol' in obj.get_name().lower()])
        if len(new_configs) != 1:
            raise ValueError('Unexpected number of symbol configurations')
        if str(new_configs[0].parent.guid) != str(app.guid):
            print('Moving imported symbol object to the existing Application')
            new_configs[0].move(app)
        if sources(app) != before:
            raise ValueError('Native PLC source changed')
        app.generate_code()
        messages = [dict(severity=str(m.severity), text=m.text) for cat in system.get_message_categories() for m in system.get_message_objects(cat, Severity.Error | Severity.Warning)]
        with codecs.open(path('build.json'), 'w', 'utf-8') as stream:
            json.dump(messages, stream, indent=2, ensure_ascii=False)
        if any(m['severity'] == 'Error' for m in messages):
            raise ValueError('Generate Code failed')
        project.save()
        print('Compiled compact project. Verified', len(before), 'unchanged PLC source objects.')
    finally:
        project.close()
except:
    print(traceback.format_exc())
    raise
