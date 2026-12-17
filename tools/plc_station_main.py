"""Execute PRG_Main offline with synthetic scanner, GIATV, I/O and safety."""
from __future__ import annotations
import re
from check_station import station_runtime
from plc_st_runtime import Parser, Instance

class MainCell:
    def __init__(self):
        self.r=station_runtime();r=self.r
        r.load('tools/fixtures/NativeAtv.st')
        r.definitions['GIATV.Control_ATV']=r.definitions['NativeAtv']
        r.load('MachineExpert/Modules/StationController/FB_StationController.st','MachineExpert/Modules/ElevatorDriveAdapter/FB_ElevatorDriveAdapter.st','MachineExpert/Modules/Conveyor/FB_Conveyor.st','MachineExpert/Modules/Elevator/FB_Elevator.st',
               'MachineExpert/Modules/SafetyDoor/FB_SafetyDoor.st','MachineExpert/Programs/PRG_IO_Read.st',
               'MachineExpert/Programs/PRG_IO_Write.st','MachineExpert/Modules/Vijeo/FB_VijeoRead.st',
               'MachineExpert/Modules/Vijeo/FB_VijeoPublish.st','MachineExpert/Programs/PRG_Main.st')
        self.g={}
        for name in ['GVL_IO_RAW','GVL_IO','GVL_HMI','GVL_Robot','GVL_RobotRetain','GVL_Station','GVL_Festo']:
            text=(r.root/'MachineExpert/GVLs'/f'{name}.st').read_text(encoding='utf-8')
            text=re.sub(r'\bAT\s+%[A-Za-z0-9.]+','',text)
            for match in re.finditer(r'\bTYPE\s+\w+\s*:.*?\bEND_TYPE',text,re.S):r.load_type(match[0])
            rows=[]
            for match in re.finditer(r'\bVAR_GLOBAL(?:\s+PERSISTENT\s+RETAIN|\s+CONSTANT)?\s+(.*?)END_VAR',text,re.S):
                rows.extend(Parser(match[1]+' END_VAR').declarations())
            r.types['ST_Test_'+name]=rows;self.g[name]=r.value('ST_Test_'+name)
        self.g['Altivar_320']=False
        self.g['PLC_GVL']={'PLC_R': {'i_lwSystemFault_1': 3}}
        self.eip_health = {}
        self.g['EIPSC'] = {'EipGetHealth': lambda connection_id: self.eip_health.get(connection_id, 0)}
        self.g['PRG_IO_Read']=r.instance('PRG_IO_Read');self.g['PRG_IO_Write']=r.instance('PRG_IO_Write')
        self.main=r.instance('PRG_Main')
        seen=set()
        def bind(instance):
            if id(instance) in seen:return
            seen.add(id(instance))
            children=[v for v in instance.v.values() if isinstance(v,Instance)]
            instance.v.update(self.g)
            for child in children:bind(child)
        bind(self.main)
        for name in ['PRG_IO_Read','PRG_IO_Write']:bind(self.g[name])
    def connect_robot_scanner(self):
        plc = self.g['GVL_Robot']
        plc['FanucConnectionId'] = 258
        self.eip_health[258] = 1
        plc['EipInWords'][4] = 2
        plc['Cfg']['link'].update(configured=True, heartbeatPeriod=20, peerTimeout=100, syncTimeout=300)
        self.scan()
        plc['EipInWords'][5] += 1
        self.scan()

    def connect_festo_scanner(self):
        self.g['GVL_Station']['Inputs']['mappingVerified'] = True
        self.eip_health[260] = 1
        exchange = self.g['PRG_IO_Read'].v['festoDiag'].v['exchange'].v
        exchange['replyAvailable'] = True
        exchange['q_wDataSize'] = 12 + 22 * 12
        for module in range(1, 23):
            offset = 12 + (module - 1) * 12
            exchange['q_abyResponseData'][offset] = module
            exchange['q_abyResponseData'][offset + 4] = 1
        self.wait_festo_poll()

    def wait_festo_poll(self):
        for _ in range(28):
            self.scan()

    def publish_manual_frame(self, panel, group, buttons, sequence):
        hmi = self.g['GVL_HMI']
        hmi['hmiV2']['link']['uiActivePanel'] = panel
        hmi['hmiV2']['link']['uiHmiHeartbeat'] += 1
        hmi['diManualFrame'] = (sequence << 23) | (group << 20) | buttons

    def scan(self):self.main.run()
