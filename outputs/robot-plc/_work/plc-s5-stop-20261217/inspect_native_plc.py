from __future__ import print_function

import codecs
import json
import os


def native_text(app, names):
    result = {}
    for name in names:
        result[name] = []
        for item in app.find(name, True):
            if not item.has_textual_declaration:
                continue
            implementation = None
            if item.has_textual_implementation:
                implementation = item.textual_implementation.text
            result[name].append(dict(declaration=item.textual_declaration.text,
                                     implementation=implementation))
    return result


def generate_offline(app):
    app.generate_code()
    errors = []
    warnings = []
    for category in system.get_message_categories():
        for message in system.get_message_objects(category, Severity.Error | Severity.Warning):
            row = dict(severity=str(message.severity), text=message.text)
            if str(message.severity) == 'Error':
                errors.append(row)
            else:
                warnings.append(row)
    return errors, warnings


def write_json(path, value):
    with codecs.open(path, 'w', 'utf-8') as destination:
        json.dump(value, destination, ensure_ascii=False, indent=2)


project_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'baseline.project'))
output_directory = os.path.dirname(project_path)
project = projects.open(project_path)
try:
    applications = project.find('Application', True)
    if len(applications) != 1:
        raise ValueError('Expected one native application, found %s' % len(applications))
    app = applications[0]
    names = (
        'GVL_Robot', 'ST_GVL_IO_DI_RAW', 'ST_GVL_IO_DO_RAW', 'FB_ImmInterface',
        'FB_OrderManager', 'PRG_IO_Write', 'PRG_Main', 'FB_RobotController',
        'FB_RobotCycleLedger', 'ST_RobotImmIn', 'ST_RobotImmOut', 'FB_StationController',
    )
    write_json(os.path.join(output_directory, 'baseline-st.json'), native_text(app, names))
    errors, warnings = generate_offline(app)
    write_json(os.path.join(output_directory, 'baseline-build.json'), dict(errors=errors, warnings=warnings))
    print('Offline native baseline generation: %s errors, %s warnings' % (len(errors), len(warnings)))
finally:
    project.close()
