"""Offline checks for the rectangular, single-level Sakura scene (millimetres)."""
import math
import re
from collections import defaultdict
from itertools import combinations


KINDS = ('bed nightstand chair desk wardrobe shelf bench sofa tea dining base '
         'mirror stool plant screen island').split()
ID = re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,63}')
SIDES = ('N', 'E', 'S', 'W')
MAX_COORD = 1_000_000
LIMITS = dict(rooms=8, items=160, openings=16, lights=32, clear=64, props=16)


def number(n, low=0, high=MAX_COORD):
    # Range before isfinite: huge Python integers cannot be converted to doubles.
    return type(n) in (int, float) and low <= n <= high and math.isfinite(n)


def vector(v, size):
    return (isinstance(v, list) and len(v) == size and
            all(number(n, -MAX_COORD) for n in v))


def span(v, end):
    return vector(v, 2) and 0 <= v[0] < v[1] <= end and v[1] - v[0] >= 1


def rect(v, width, depth):
    return vector(v, 4) and span(v[::2], width) and span(v[1::2], depth)


def overlap(a, b):
    return a[0] < b[1] and b[0] < a[1]


def intersects(a, b):
    return (a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3])


def text(s):
    return (isinstance(s, str) and 0 < len(s) <= 256 and s.isprintable()
            and bool(s.strip()))


class _TooManyIssues(Exception):
    pass


PROP_SIZE = {'lamp': (196.02776, 434.36307), 'cup': (199.6197, 100.769),
             'vase': (264.1019, 434.9031)}


class _Check:
    def __init__(self):
        self.issues = []
        self.ids = set()
        self.remaining = 160
        self.rooms = []
        self.pairs = defaultdict(list)

    def issue(self, code, path, severity='error'):
        if len(self.issues) >= 256:
            raise _TooManyIssues
        self.issues.append(dict(severity=severity, code=code, detail=path))

    def entries(self, obj, key, path):
        values = obj.get(key, [])
        if not isinstance(values, list):
            self.issue('LIST', f'{path}.{key}')
            return
        is_solid = key in ('items', 'props')
        if len(values) > LIMITS[key] or (is_solid and len(values) > self.remaining):
            self.issue('LIMIT', f'{path}.{key}: max {LIMITS[key]}, items + props max 160')
            return
        if is_solid:
            self.remaining -= len(values)
        for index, row in enumerate(values):
            here = f'{path}.{key}[{index}]'
            if key != 'lights':
                if not isinstance(row, dict):
                    self.issue('OBJECT', here)
                    continue
                if key != 'props' or 'id' in row:
                    name = row.get('id')
                    if not isinstance(name, str) or not ID.fullmatch(name):
                        self.issue('ID', here + '.id')
                    elif name.lower() in self.ids:
                        self.issue('DUPLICATE_ID', here + '.id: ' + name)
                    else:
                        self.ids.add(name.lower())
                        here += ':' + name
            yield here, row

    def project(self, p):
        if not isinstance(p, dict):
            self.issue('PROJECT', 'expected JSON object')
            return
        if type(p.get('version')) is not int or p['version'] != 1:
            self.issue('VERSION', 'version must be 1')
        if p.get('units') != 'mm':
            self.issue('UNITS', 'units must be mm')
        if not text(p.get('title')):
            self.issue('TITLE', 'project.title')
        wall = p.get('wall_mm')
        if not number(wall, 1, 2000):
            self.issue('WALL', 'wall_mm must be 1..2000')
            return
        if not p.get('rooms'):
            self.issue('ROOMS', 'rooms must be nonempty')
            return
        for path, r in self.entries(p, 'rooms', 'project'):
            self.room(r, path)
        self.adjacency(wall)

    def room(self, r, path):
        if not text(r.get('name')):
            self.issue('NAME', path + '.name')
        for key in ('floor', 'ceiling'):
            if key in r and not text(r[key]):
                self.issue('MATERIAL', path + '.' + key)
        box = r.get('box')
        if (not vector(box, 4) or not 1 <= box[2]-box[0] <= 100_000
                or not 1 <= box[3]-box[1] <= 100_000):
            self.issue('ROOM_BOX', path + '.box: ordered W,S,E,N; max span 100000')
            return
        if ('polygon' in r or 'outline' in r or any(not number(r.get(k, 0), 0, 0)
                for k in ('rotation', 'angle', 'elevation', 'level', 'z'))):
            self.issue('ORTHOGONAL_ONLY', path + ': axis-aligned single level only')
        w, d = box[2]-box[0], box[3]-box[1]
        h = r.get('height')
        if not number(h, 1000, 20_000):
            self.issue('HEIGHT', path + '.height: 1000..20000')
            return
        pitch = r.get('pitch', 150)
        if not number(r.get('skirting', 0), 0, h) or not number(pitch, 2):
            self.issue('FINISH', path + ': invalid skirting or pitch')
        elif math.ceil(d / pitch) * math.ceil((w + 1200) / 1800) > 2048:
            self.issue('LIMIT', path + ': floor subdivision exceeds 2048 cells')
        openings = []
        self.rooms.append((path, box, h, openings))
        for loc, o in self.entries(r, 'openings', path):
            side, kind = o.get('wall'), o.get('kind')
            if side not in SIDES or kind not in ('swing', 'slide', 'window', 'passage'):
                self.issue('OPENING', loc + ': invalid wall or kind')
                continue
            length = w if side in ('N', 'S') else d
            if (not span(o.get('u'), length) or not span(o.get('z'), h)
                    or (kind == 'window' and length <= 40)):
                self.issue('OPENING_BOUNDS', loc + ': u or z outside wall')
                continue
            if kind != 'window' and o['z'][0] != 0:
                self.issue('DOOR_SILL', loc + '.z[0] must be 0')
            if kind == 'swing' and (o.get('hinge') not in ('left', 'right')
                                    or o.get('swing') not in ('in', 'out')):
                self.issue('SWING', loc + ': hinge or swing')
            if 'pair' in o:
                pair = o['pair']
                if not isinstance(pair, str) or not ID.fullmatch(pair):
                    self.issue('PAIR_ID', loc + '.pair')
                else:
                    origin = dict(N=box[0], E=box[3], S=box[2], W=box[1])[side]
                    sign = 1 if side in ('N', 'W') else -1
                    world = sorted(origin + sign*u for u in o['u'])
                    self.pairs[pair].append((path, loc, o, world))
            for other, prev in openings:
                if (prev['wall'] == side and overlap(prev['u'], o['u'])
                        and overlap(prev['z'], o['z'])):
                    self.issue('OPENING_OVERLAP', loc + ' vs ' + other)
            openings.append((loc, o))
        lights = []
        for loc, light in self.entries(r, 'lights', path):
            if not vector(light, 3) or light[2] < 1:
                self.issue('LIGHT', loc + ': expected x,y,diameter')
                continue
            x, y, diameter = light
            radius = diameter / 2
            if min(x, w-x, y, d-y) < radius:
                self.issue('LIGHT_BOUNDS', loc)
            for prior, a, b, rad in lights:
                if math.hypot(x-a, y-b) < radius + rad:
                    self.issue('LIGHT_OVERLAP', loc + ' vs ' + prior)
            lights.append((loc, x, y, radius))
        self.furniture(r, path, w, d, h, openings)

    def adjacency(self, wall):
        neighbors = {}
        for (pa, a, ha, _), (pb, b, hb, _) in combinations(self.rooms, 2):
            if intersects(a, b):
                self.issue('ROOM_OVERLAP', pa + ' vs ' + pb)
                continue
            for axis, pos, neg in ((0, 'E', 'W'), (1, 'N', 'S')):
                cross = 1-axis
                if not overlap(a[cross::2], b[cross::2]):
                    continue
                gap = max(a[axis]-b[axis+2], b[axis]-a[axis+2])
                if gap == wall:
                    if a[cross::2] != b[cross::2] or ha != hb:
                        self.issue('PARTIAL_WALL', pa + ' vs ' + pb + ': unequal span or height')
                        continue
                    left, right = (pa, pb) if a[axis] < b[axis] else (pb, pa)
                    neighbors[left, pos] = (right, neg)
                    neighbors[right, neg] = (left, pos)
                elif gap < 2*wall:
                    self.issue('WALL_GAP', pa + ' vs ' + pb + ': invalid wall separation')
        for path, _, _, openings in self.rooms:
            for loc, o in openings:
                if (path, o['wall']) in neighbors and 'pair' not in o:
                    self.issue('PAIR_MISSING', loc + ': shared opening needs pair')
        for key, rows in self.pairs.items():
            if len(rows) != 2:
                self.issue('PAIR_COUNT', key + ': expected exactly two openings')
                continue
            (pa, la, a, ua), (pb, lb, b, ub) = rows
            if (neighbors.get((pa, a['wall'])) != (pb, b['wall'])
                    or a['kind'] != b['kind'] or a['z'] != b['z']
                    or ua != ub
                    or (a['kind'] == 'swing' and (a.get('hinge') == b.get('hinge')
                                                 or a.get('swing') == b.get('swing')))):
                self.issue('PAIR_MISMATCH', la + ' vs ' + lb)

    def furniture(self, r, path, w, d, h, openings):
        solids = []
        for loc, item in self.entries(r, 'items', path):
            kind, front = item.get('kind'), item.get('front')
            if kind not in KINDS or front not in SIDES:
                self.issue('ITEM', loc + ': unsupported kind or front')
                continue
            if 'asset' in item and (kind not in ('bed', 'sofa') or item['asset'] != kind):
                self.issue('ASSET', loc + '.asset')
            if item.get('basis') not in ('measured', 'proposal'):
                self.issue('BASIS', loc + '.basis')
            elif item['basis'] == 'proposal':
                self.issue('PROPOSAL', loc + ': trial placement', 'warning')
            if not number(item.get('soft_overhang', 0), 0, 150 if kind == 'bed' else 0):
                self.issue('OVERHANG', loc + '.soft_overhang')
            elif item.get('soft_overhang'):
                self.issue('SOFT_OVERHANG', loc + ': manually check bedding', 'warning')
            box, z = item.get('box'), item.get('z')
            if not rect(box, w, d) or not span(z, h):
                self.issue('ITEM_BOUNDS', loc + ': invalid box or z')
                continue
            solids.append((loc, box, z))
            for label, prop in self.entries(item, 'props', loc):
                asset, center, depth = prop.get('asset'), prop.get('center'), prop.get('depth')
                if (not isinstance(asset, str) or asset not in PROP_SIZE
                        or not vector(center, 2) or not number(depth, 1)):
                    self.issue('PROP', label + ': asset, center or depth')
                    continue
                width, height = PROP_SIZE[asset]
                if front in ('E', 'W'):
                    width, depth = depth, width
                x, y = center
                if (min(x, box[2]-box[0]-x) < width/2 or min(y, box[3]-box[1]-y) < depth/2
                        or z[1]+height > h):
                    self.issue('PROP_BOUNDS', label + ': outside support or above ceiling')
                    continue
                x, y = x+box[0], y+box[1]
                solids.append((label, (x-width/2, y-depth/2, x+width/2, y+depth/2),
                               (z[1], z[1]+height)))
        for (la, a, za), (lb, b, zb) in combinations(solids, 2):
            if intersects(a, b) and overlap(za, zb):
                self.issue('SOLID_OVERLAP', la + ' vs ' + lb)
        for loc, zone in self.entries(r, 'clear', path):
            box, head = zone.get('box'), zone.get('head', 2000)
            if not rect(box, w, d) or not number(head, 1, h):
                self.issue('CLEAR_BOUNDS', loc + ': invalid box or head')
                continue
            for label, b, z in solids:
                if intersects(box, b) and z[0] < head:
                    self.issue('CLEAR_ZONE', loc + ' vs ' + label)
        for loc, o in openings:
            if o['kind'] != 'swing' or o.get('swing') != 'in':
                continue
            left, right = o['u']
            hinge_left = o.get('hinge') == 'left'
            for label, (x, y, X, Y), z in solids:
                if not overlap(z, o['z']):
                    continue
                # Local coordinates: distance along wall and inward normal.
                lo, hi, inward = {'N': (x, X, d-Y), 'S': (w-X, w-x, y),
                                  'W': (y, Y, x), 'E': (d-Y, d-y, w-X)}[o['wall']]
                if hi <= left or lo >= right:
                    continue
                along = max(0, lo-left if hinge_left else right-hi)
                if math.hypot(along, inward) < right-left:
                    self.issue('SWING_HIT', loc + ' vs ' + label)


def validate(project) -> list[dict]:
    """Inspect decoded JSON without modifying it. Any error blocks generation."""
    check = _Check()
    try:
        check.project(project)
    except _TooManyIssues:
        check.issues.append(dict(severity='error', code='LIMIT', detail='issue limit 256'))
    return check.issues
