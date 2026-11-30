from __future__ import print_function

import os
import sys
import xml.etree.ElementTree as ET


path = os.path.abspath(sys.argv[1])
project = projects.open(path)
try:
    application, = project.find('Application', True)
    symbols, = [obj for obj in application.get_children(True) if obj.is_symbol_config]
    types = symbols.get_all_datatypes()
    command_type, = [item for item in types if item.name == 'ST_RobotHmiCmd']
    fields = dict((field.name, field) for field in command_type.variables)
    field = fields['elevatorMaintenanceToggle']
    field.configured_access = fields['resume'].effective_access
    print('Configured access for elevatorMaintenanceToggle:', field.configured_access)
    application.generate_code()
    export_path = os.path.splitext(path)[0] + '.KEB1.Application.xml'
    root = ET.parse(export_path)
    for type_node in root.iter():
        if type_node.get('iecname') == 'ST_RobotHmiCmd':
            if not any(member.get('iecname') == 'elevatorMaintenanceToggle' and
                       member.get('access') == 'ReadWrite' for member in type_node):
                raise ValueError('Writable elevatorMaintenanceToggle missing from export')
            break
    else:
        raise ValueError('ST_RobotHmiCmd missing from export')
    project.save()
    print('Saved project with writable elevatorMaintenanceToggle in the symbol export.')
finally:
    project.close()
