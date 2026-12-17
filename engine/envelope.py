"""Rectangular room shells. World millimetres, finished floor at z=0."""
from collections import defaultdict
from math import ceil, cos, pi


def _frame(room, side):
    # Tangent is viewer's right; positive depth points into the room.
    x, y, X, Y = room['box']
    return {'N': (x, Y, 1, 0, X-x), 'E': (X, Y, 0, -1, Y-y),
            'S': (X, y, -1, 0, X-x), 'W': (x, y, 0, 1, Y-y)}[side]


def _finish(room, box, cyl):
    x, y, X, Y = room['box']
    w, d, h = X-x, Y-y, room['height']
    prefix = room['id'] + '/'
    cx, cy = (x+X)/2, (y+Y)/2
    box(prefix+'ceiling/slab', 'plaster', w, d, 80, cx, cy, h)
    floor = prefix+'floor/'
    desc = room.get('floor', '木').lower()
    if any(s in desc for s in ('石', '砖', 'stone', 'tile')):
        box(floor+'slab', 'stone', w, d, 40, cx, cy, -40)
    else:
        box(floor+'underlay', 'walnut', w, d, 28, cx, cy, -40)
        pitch = room.get('pitch', 150)
        if pitch <= 0:
            raise ValueError('pitch must be positive')
        for i in range(ceil(d/pitch)):
            bottom = y+i*pitch
            depth = min(pitch, Y-bottom)
            start = x-(i % 3)*600
            for j in range(ceil((X-start)/1800)):
                left, right = max(x, start+j*1800), min(X, start+(j+1)*1800)
                if right-left > 1 and depth > 1:
                    box(floor+f'plank_{i}_{j}', 'oak', right-left-1, depth-1,
                        12, (left+right)/2, bottom+depth/2, -12)
    for i, (a, b, diameter) in enumerate(room.get('lights', [])):
        name = prefix+f'light/downlight_{i}_'
        r = diameter/2
        cyl(name+'housing', 'iron', r, 22, x+a, y+b, h-22)
        cyl(name+'trim', 'brass', r, 4, x+a, y+b, h-26)
        cyl(name+'diffuser', 'glow', r*.86, 2, x+a, y+b, h-28)


def _curtains(prefix, point, a, b, height, mesh, rod, sphere):
    top = height-85
    rod(prefix+'rail', 'brass', 11, point(a, 115, top), point(b, 115, top))
    for i, edge in enumerate((a, b)):
        sphere(prefix+f'end_{i}', 'brass', 17, 17, 17, *point(edge, 115, top))
        # Closed pleated fabric; expand the hem slightly below each gather.
        verts, faces = [], []
        for j in range(49):
            t = j/48
            u = edge+(1-2*i)*(b-a)*(.022+.195*t)
            v = 115+30*cos(12*pi*t)
            hem = u+(1-2*i)*.025*t*(b-a)
            verts.extend([point(hem, v-2, 20), point(hem, v+2, 20),
                          point(u, v+2, top-8), point(u, v-2, top-8)])
            if j:
                for k in range(4):
                    p, q = 4*j+k, 4*j+(k+1)%4
                    faces.extend([(p-4, q-4, q), (p-4, q, p)])
        n = len(verts)-4
        faces.extend([(0, 2, 1), (0, 3, 2), (n, n+1, n+2), (n, n+2, n+3)])
        # (u, inward, z) is left handed; second panel also reverses u.
        if i == 0:
            faces = [(p, r, q) for p, q, r in faces]
        mesh(prefix+f'drape_{i}', 'linen', verts, faces)


def _opening(room, op, thickness, box, sphere, mesh, rod):
    x, y, dx, dy, length = _frame(room, op['wall'])
    a, b = op['u']
    z, Z = op['z']
    kind = op['kind']
    window = kind == 'window'
    category = 'window' if window else 'door'
    prefix = room['id']+'/'+category+'/'+op['id']+'/'
    mid = -thickness/2

    def point(u, v, h):
        return x+dx*u+dy*v, y+dy*u-dx*v, h

    def part(label, mat, l, r, low, high, depth, v=mid):
        w, d = (r-l, depth) if dx else (depth, r-l)
        box(prefix+label, mat, w, d, high-low, *point((l+r)/2, v, low))

    if not window:
        part('threshold', 'stone', a, b, -40, 0, thickness)
    if kind == 'passage':
        return
    f = min(45, (b-a)/10, (Z-z)/10)
    mat = 'iron' if window or kind == 'slide' else 'walnut'
    depth = min(thickness, 90)
    part('left', mat, a, a+f, z, Z, depth)
    part('right', mat, b-f, b, z, Z, depth)
    a, b = a+f, b-f
    part('head', mat, a, b, Z-f, Z, depth)
    Z -= f
    c = (a+b)/2
    if window:
        part('sill', 'stone', a, b, z, z+f, thickness)
        z += f
        part('mullion', mat, c-f/2, c+f/2, z, Z, depth*.7)
        part('glass_L', 'glass', a, c-f/2, z, Z, min(10, depth))
        part('glass_R', 'glass', c+f/2, b, z, Z, min(10, depth))
        _curtains(room['id']+'/curtain/'+op['id']+'/', point,
                  max(20, a-210), min(length-20, b+210), room['height'], mesh, rod, sphere)
    elif kind == 'slide':
        for i, (l, r) in enumerate(((a, c+f/2), (c-f/2, b))):
            v = mid+(2*i-1)*depth/4
            for label, left, right in [('left', l, l+f), ('right', r-f, r)]:
                part(f'{i}_{label}', mat, left, right, z, Z, depth*.4, v)
            part(f'{i}_glass', 'glass', l+f, r-f, z, Z, depth*.12, v)
    elif kind == 'swing':
        sign = 1 if op.get('swing', 'in') == 'in' else -1
        leaf = min(42, depth)
        v = mid+sign*(depth-leaf)/2
        part('leaf', 'oak', a, b, z+min(8, f), Z, leaf, v)
        hand = 1 if op.get('hinge') == 'left' else -1
        latch = c+hand*(b-a)*.39
        h = z+min(1000, (Z-z)*.52)
        for i, side in enumerate((-1, 1)):
            face = v+side*leaf/2
            grip = face+side*55
            rod(prefix+f'stem_{i}', 'brass', 12, point(latch, face, h), point(latch, grip, h))
            rod(prefix+f'lever_{i}', 'brass', 9, point(latch, grip, h),
                point(latch-hand*min(115, (b-a)/3), grip, h))
    else:
        raise ValueError('unknown opening: '+kind)


def build(project, box, cyl, sphere, mesh, rod):
    """Union collinear wall runs before subtracting openings on either face."""
    t = project['wall_mm']
    walls = defaultdict(list)
    seen = set()
    for room in project['rooms']:
        _finish(room, box, cyl)
        for side in 'NESW':
            x, y, dx, dy, length = _frame(room, side)
            # Horizontal runs own the corner squares, not the vertical runs.
            axis = 0 if dx else 1
            origin = x if dx else y
            direction = dx or dy
            plane = y+dx*t/2 if dx else x-dy*t/2
            lo, hi = sorted((origin, origin+direction*length))
            cuts = []
            for op in room.get('openings', []):
                if op['wall'] != side:
                    continue
                l, r = sorted(origin+direction*u for u in op['u'])
                cuts.append((l, r, *op['z']))
                key = (axis, plane, l, r, *op['z'])
                if key not in seen:
                    _opening(room, op, t, box, sphere, mesh, rod)
                    seen.add(key)
            pad = t if dx else 0
            walls[axis, plane].append((lo-pad, hi+pad, room, side, cuts, lo, hi, dy or -dx))

    for (axis, plane), runs in walls.items():
        holes = {cut for run in runs for cut in run[4]}
        edges = {u for run in runs for u in (*run[:2], *run[5:7])}
        edges.update(u for cut in holes for u in cut[:2])
        edges = sorted(edges)
        for i, (l, r) in enumerate(zip(edges, edges[1:])):
            active = [run for run in runs if run[0] <= l and r <= run[1]]
            if not active:
                continue
            owner = max(active, key=lambda run: run[2]['height'])
            height = owner[2]['height']
            gaps = sorted((z, Z) for a, b, z, Z in holes if a <= l and r <= b)

            def segment(run, name, mat, depth, center, bottom, top):
                prefix = run[2]['id']+'/wall/'+run[3]+f'_{i}_'
                w, d = r-l, depth
                x, y = (l+r)/2, center
                if axis:
                    w, d, x, y = d, w, y, x
                box(prefix+name, mat, w, d, top-bottom, x, y, bottom)

            bottom = 0
            for j, (z, Z) in enumerate(gaps+[(height, height)]):
                if bottom < min(z, height):
                    segment(owner, f'body_{j}', 'plaster', t, plane, bottom, min(z, height))
                bottom = max(bottom, Z)
            for run in active:
                skirt = min(run[2].get('skirting', 80), gaps[0][0] if gaps else height)
                if skirt > 0 and run[5] <= l and r <= run[6]:
                    center = plane+run[7]*(t/2+6)
                    segment(run, 'skirting', 'walnut', 12, center, 0, skirt)
