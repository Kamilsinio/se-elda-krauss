"""Acceptance checks for readable FANUC delivery, independent of process scenarios."""
from __future__ import annotations
import json,re,unittest
from pathlib import Path
from unittest.mock import patch
import fanuc_descriptions as descriptions
import build_fanuc_tray
from check_fanuc_comm import VM, load_programs
ROOT=Path(__file__).resolve().parents[1]
NUMERIC=re.compile(r'\b((?:PR|P|AR|R|F|DI|DO|GI|GO|UO|SI|SO)\[\d+(?:,\d+)?)(?::([^\]]+))?\]')
class ReadabilityChecks(unittest.TestCase):
    def packages(self):
        for folder,registry in [('COMM','COMM'),('TEST/COMM','TEST/COMM'),('TRAY','COMMON'),('BOX','COMMON'),('BG','COMMON')]:
            records=json.loads((ROOT/'fanuc-robot'/registry/'descriptions.json').read_text(encoding='utf-8'))['resources']
            yield ROOT/'fanuc-robot'/folder,records
    def test_compact_ls_and_complete_external_descriptions(self):
        for folder, records in self.packages():
            for path in folder.glob('*.LS'):
                text = path.read_text(encoding='ascii')
                title = re.search(r'COMMENT = "([^"]*)";', text)[1]
                self.assertLessEqual(len(title), 16)
                self.assertNotEqual(title, 'Krauss produkcja')
                instructions = re.findall(r'^\s*\d+:\s+(.*?)\s*;$', text, re.M)
                remarks = [stmt for stmt in instructions if stmt.startswith('!')]
                self.assertLessEqual(len(remarks), 20, path.name)
                for remark in remarks:
                    self.assertLessEqual(len(remark), 32, (path.name, remark))
                for stmt in (stmt for stmt in instructions if not stmt.startswith('!')):
                    for match in NUMERIC.finditer(stmt):
                        ref = match[1]+']'
                        base = re.sub(r',\d+\]', ']', ref)
                        self.assertIn(base, records, (path.name, ref))
                        self.assertGreater(len(records[base]['description']), 20)
                        if ',' not in ref and not ref.startswith('AR['):
                            self.assertEqual(match[2], records[base]['label'], (path.name, ref))
                    for system in re.findall(r'\$[A-Za-z_][A-Za-z0-9_.$\[\]]*', stmt):
                        self.assertIn(system, records, path.name)
                    for builtin in descriptions.BUILTINS:
                        if re.search(r'\b'+builtin+r'\b', stmt):
                            self.assertIn(builtin, records, path.name)
    def test_short_labels_do_not_confuse_different_resources(self):
        for folder,records in self.packages():
            unique={}
            for ref,item in records.items():
                key=(ref.split('[')[0],item['label'])
                self.assertNotIn(key,unique,(folder,key,ref,unique.get(key)))
                unique[key]=ref
    def test_complex_position_element_assignments_use_mixed_logic(self):
        for folder, _ in self.packages():
            for path in folder.glob('*.LS'):
                text = path.read_text(encoding='ascii')
                for rhs in re.findall(r'^\s*\d+:\s+PR\[\d+,\d+\]=(.*?)\s*;$', text, re.M):
                    expression = NUMERIC.sub('N', rhs)
                    operators = re.findall(r'[+*/-]|\b(?:MOD|DIV)\b', expression)
                    if len(operators) <= 1:
                        continue
                    self.assertTrue(rhs.startswith('('), (path.name, rhs))
                    depth = 0
                    for char in rhs[:-1]:
                        depth += (char == '(') - (char == ')')
                        self.assertGreater(depth, 0, (path.name, rhs))
                    self.assertEqual((depth, rhs[-1]), (1, ')'), (path.name, rhs))
    def test_all_jumps_and_calls_resolve(self):
        live={path.stem for folder,_ in self.packages() if folder.name!='COMM' or folder.parent.name!='TEST' for path in folder.glob('*.LS')}
        live.update(path.stem for path in (ROOT/'fanuc-robot/BG').glob('*.KL'))
        for folder,_ in self.packages():
            available={path.stem for path in folder.glob('*.LS')} if folder.parent.name=='TEST' else live
            for path in folder.glob('*.LS'):
                text=path.read_text(encoding='ascii')
                code='\n'.join(m[1] for row in text.splitlines() if (m:=re.fullmatch(r'\s*\d+:\s+(.*?)\s*;',row)) and not m[1].startswith('!'))
                labels=re.findall(r'(?<!JMP )\bLBL\[(\d+)\]',code)
                # FANUC rejects UALM as the action of a Mixed Logic IF (ASBN-092).
                self.assertNotRegex(code,r'(?m)^IF .*?,\s*UALM\[',path.name)
                self.assertEqual(len(labels),len(set(labels)),path.name)
                self.assertTrue(set(re.findall(r'JMP LBL\[(\d+)\]',code))<=set(labels),path.name)
                self.assertTrue(set(re.findall(r'\b(?:CALL|RUN) (\w+)',code))<=available,path.name)
                if path.stem.startswith('MAIN_'):
                    self.assertLessEqual(len(code.splitlines()),160,path.name)
                    self.assertEqual(len(re.findall(r'^J P\[1:HOME\]',code,re.M)),2,path.name)
                if folder.name in ('TRAY','BOX'):
                    self.assertNotRegex(code,r'\bR\[33[2-9](?=:|\])|\bR\[34\d(?=:|\])|\bPR\[1(?=:|\])')
        self.assertFalse(list((ROOT/'fanuc-robot/COMMON').glob('*.LS')))
    def test_collections_and_direct_selection_of_stages(self):
        manifest=json.loads((ROOT/'fanuc-robot/COMMON/collections.json').read_text(encoding='utf-8'))
        self.assertEqual(manifest['collections']['PRODUKCJA'],['MAIN_TRAY','MAIN_BOX'])
        common=json.loads((ROOT/'fanuc-robot/COMMON/resources.json').read_text(encoding='utf-8'))
        vm=VM(load_programs([ROOT/'fanuc-robot'/name for name in ('TRAY','BOX','BG','COMM')]))
        for folder,collection,owner in [('TRAY','TACKI',2),('BOX','POJEMNIKI',1)]:
            stages={path.stem for path in (ROOT/'fanuc-robot'/folder).glob('*.LS')} - {'MAIN_'+folder}
            self.assertEqual(set(manifest['collections'][collection]),stages | {'MAIN_'+folder})
            vm.memory[common['owner']]=owner
            vm.memory[common['tasks'][folder.lower()]['running']]=True
            for stage in stages:
                vm.run(stage)
            self.assertFalse(vm.writes,folder)
            self.assertFalse(vm.motions,folder)
    def test_main_recipe_load_is_consumed_and_requires_closed_order(self):
        from check_fanuc_tray import Cell
        for mode,folder in [(2,'TRAY'),(1,'BOX')]:
            cell=Cell(mode)
            recipe_file=ROOT/'fanuc-robot'/folder/'recipe.json'
            recipe_speed=json.loads(recipe_file.read_text(encoding='utf-8'))['speed'] if recipe_file.is_file() else 0
            staging_before=recipe_speed+1
            active_before=cell.get(cell.a,'speed')
            cell.set(cell.s,'speed',staging_before)
            cell.set(cell.b,'stationIdleConfirmed',True)
            cell.set(cell.b,'loadRecipeRequest',True)
            cell.scan()
            self.assertEqual(cell.get(cell.s,'speed'),staging_before,folder)
            self.assertFalse(cell.get(cell.b,'loadRecipeRequest'),folder)

            cell.inputs['p2r.production.orderActive']=False
            cell.set(cell.b,'loadRecipeRequest',True)
            cell.set(cell.b,'applyRequest',True)
            cell.scan()
            self.assertEqual(cell.get(cell.s,'speed'),recipe_speed,folder)
            self.assertEqual(cell.get(cell.a,'speed'),active_before,folder)
            self.assertFalse(cell.get(cell.b,'applyRequest'),folder)
    def test_missing_semantic_definition_prevents_generation(self):
        full=descriptions.catalogue();del full['field','state']
        with patch.object(descriptions,'catalogue',return_value=full):
            with self.assertRaises(KeyError):build_fanuc_tray.build()

    def test_pendant_home_macro_matches_screenshot(self):
        folder = ROOT/'fanuc-robot/COMM'
        text = (folder/'MC_HOME.LS').read_text(encoding='ascii')
        self.assertIn('/PROG MC_HOME Macro\n', text)
        self.assertIn('DEFAULT_GROUP = 1,*,*,*,*;', text)
        instructions = re.findall(r'^\s*\d+:\s+(.*?)\s*;$', text, re.M)
        self.assertEqual(instructions, ['//OVERRIDE=1%', 'UTOOL_NUM=1', 'J P[1:HOME] 100% FINE'])
        position = text.split('/POS\n', 1)[1]
        self.assertRegex(position, r'P\[1:"HOME"\]\{\s+GP1:\s+UF : 0, UT : 1,')
        joints = re.findall(r'J([1-6])=\s+(-?\d+\.\d+) deg', position)
        self.assertEqual(joints, [('1','0.000'),('2','-38.977'),('3','20.720'),
                                  ('4','0.000'),('5','-110.720'),('6','0.000')])
        target = tuple(float(value) for _,value in joints)
        vm = VM(load_programs([folder]))
        vm.local_points[('MC_HOME','P[1]')] = target
        vm.memory.update(OVERRIDE=25, UTOOL_NUM=2)
        motion_settings = []
        vm.motion_hook = lambda _ref,_target: motion_settings.append((vm.read('OVERRIDE'), vm.read('UTOOL_NUM')))
        vm.run('MC_HOME')
        self.assertEqual(vm.motions, [('MC_HOME','J','P[1]',target)])
        self.assertEqual(motion_settings, [(25, 1)])
        self.assertEqual(vm.read('OVERRIDE'), 25)
        self.assertNotIn('MC_HOME', load_programs([ROOT/'fanuc-robot/TEST/COMM']))
if __name__=='__main__':unittest.main(verbosity=2)
