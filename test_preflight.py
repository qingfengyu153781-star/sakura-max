"""Run from sakura-max with python -B -m unittest test_preflight."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

from engine.preflight import validate


ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / 'examples' / 'detail.json'


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.p = json.loads(SAMPLE.read_text(encoding='utf-8'))
        self.a, self.b = self.p['rooms']
        self.desk = self.a['items'][0]

    def errors(self, project):
        issues = validate(project)
        self.assertIsInstance(issues, list)
        for row in issues:
            self.assertIn(row['severity'], ('warning', 'error'))
            self.assertTrue(row['code'] and row['detail'])
        return {row['code'] for row in issues if row['severity'] == 'error'}

    def change(self, obj, field, value, code):
        before = obj.copy()
        with self.subTest(field=field, code=code):
            try:
                obj[field] = value
                self.assertIn(code, self.errors(self.p))
            finally:
                obj.clear()
                obj.update(before)

    def test_qingchuan(self):
        self.assertEqual(self.p['title'], '晴川小居')
        before = deepcopy(self.p)
        self.assertFalse(self.errors(self.p))
        self.assertEqual(before, self.p)
        self.assertIn('PROPOSAL', {x['code'] for x in validate(self.p)})

    def test_invalid_structure(self):
        for bad in [None, 1, [], {}, {'rooms': [{}]}]:
            self.assertTrue(self.errors(bad))
        self.change(self.p, 'version', True, 'VERSION')
        self.change(self.p, 'units', 'm', 'UNITS')
        self.change(self.a, 'items', {}, 'LIST')
        self.change(self.a, 'clear', [5], 'OBJECT')
        self.change(self.desk, 'kind', [], 'ITEM')
        self.change(self.a, 'rotation', 45, 'ORTHOGONAL_ONLY')
        self.change(self.a, 'box', [0, 10, 2, 0], 'ROOM_BOX')
        for bad in [float('inf'), float('nan'), -1, 10**1000, True, '120', None]:
            self.change(self.p, 'wall_mm', bad, 'WALL')
            self.change(self.a, 'height', bad, 'HEIGHT')
            self.change(self.a, 'pitch', bad, 'FINISH')
            self.change(self.a, 'lights', [[500, 500, bad]], 'LIGHT')

    def test_limits(self):
        self.change(self.p, 'rooms', [self.a]*9, 'LIMIT')
        self.change(self.a, 'lights', [[]]*33, 'LIMIT')
        self.change(self.a, 'openings', [{}]*17, 'LIMIT')
        self.change(self.a, 'pitch', 2, 'LIMIT')
        self.change(self.desk, 'props', [{}]*17, 'LIMIT')
        self.change(self.a, 'items', [dict(self.desk, id='item'+str(i),
                    box=[i*30, 2200, i*30+25, 2250], props=[]) for i in range(154)], 'LIMIT')

    def test_ids(self):
        for value in ['../aaa', 'Z\bad', '01', 'x"', 'x\n', 'x'*65, [], None]:
            self.change(self.desk, 'id', value, 'ID')
        self.change(self.desk, 'id', 'PATH', 'DUPLICATE_ID')
        self.change(self.a['openings'][1], 'pair', 'x/y', 'PAIR_ID')

    def test_pairs(self):
        op = self.b['openings'][0]
        for k, v in [('hinge', 'left'), ('swing', 'out'), ('wall', 'N'),
                     ('kind', 'slide'), ('z', [0, 2000]), ('u', [651, 1550])]:
            self.change(op, k, v, 'PAIR_MISMATCH')
        self.change(op, 'pair', 'other', 'PAIR_COUNT')
        self.change(self.b, 'box', [5200, 0, 10020, 4200], 'WALL_GAP')
        self.change(self.b, 'box', [5000, 0, 10020, 4200], 'ROOM_OVERLAP')
        self.change(self.b, 'box', [5220, 0, 10020, 4300], 'PARTIAL_WALL')
        self.change(self.b, 'height', 2950, 'PARTIAL_WALL')
        del op['pair']
        self.assertIn('PAIR_MISSING', self.errors(self.p))

    def test_north_south_pair(self):
        self.b['box'] = [0, 4320, 5100, 8520]
        self.a['openings'][1]['wall'] = 'N'
        self.b['openings'][0].update(wall='S', u=[1550, 2450])
        self.assertFalse(self.errors(self.p))

    def test_openings(self):
        op = self.a['openings'][0]
        self.change(op, 'u', [5000, 5101], 'OPENING_BOUNDS')
        self.change(op, 'z', [0, 2851], 'OPENING_BOUNDS')
        self.change(op, 'z', [10, 2100], 'DOOR_SILL')
        self.change(op, 'hinge', None, 'SWING')
        self.change(op, 'u', [1000, 1900], 'SWING_HIT')
        self.change(self.a, 'openings', [op, dict(op, id='second')], 'OPENING_OVERLAP')

    def test_solids(self):
        self.change(self.desk, 'box', [-1, 0, 100, 100], 'ITEM_BOUNDS')
        self.change(self.desk, 'z', [0, 2851], 'ITEM_BOUNDS')
        self.change(self.desk, 'z', [0, 1421], 'SOLID_OVERLAP')
        self.change(self.desk, 'kind', 'car', 'ITEM')
        self.change(self.desk, 'front', 'NW', 'ITEM')
        self.change(self.b['items'][0], 'soft_overhang', 151, 'OVERHANG')
        self.desk['props'] = []
        self.desk['z'] = [0, 1420]  # touching shelf is not penetrating it
        self.assertFalse(self.errors(self.p))

    def test_props(self):
        prop = self.desk['props'][0]
        self.change(prop, 'asset', {}, 'PROP')
        self.change(prop, 'asset', 'glass', 'PROP')
        self.change(prop, 'depth', 0, 'PROP')
        self.change(prop, 'center', [10, 10], 'PROP_BOUNDS')
        self.change(self.desk, 'z', [0, 2600], 'PROP_BOUNDS')
        self.change(self.desk, 'props', [prop, prop], 'SOLID_OVERLAP')
        self.change(self.desk, 'z', [0, 1050], 'SOLID_OVERLAP')

    def test_lights_and_clearance(self):
        self.change(self.a, 'lights', [[10, 200, 100]], 'LIGHT_BOUNDS')
        self.change(self.a, 'lights', [[200, 200, 100]]*2, 'LIGHT_OVERLAP')
        zone = self.a['clear'][0]
        self.change(zone, 'head', 3000, 'CLEAR_BOUNDS')
        self.change(zone, 'box', [2000, 0, 5100, 1500], 'CLEAR_ZONE')
        zone.update(box=[3900, 0, 4600, 40], head=400)
        self.b['clear'] = self.a.pop('clear')
        self.assertFalse(self.errors(self.p))
        self.change(zone, 'head', 401, 'CLEAR_ZONE')


if __name__ == '__main__':
    unittest.main()
