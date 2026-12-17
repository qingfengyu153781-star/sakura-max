"""Procedural interiors, millimetres. Local y runs from front to back."""
from math import cos, sin, tau, copysign


_PROP = {'lamp': (196.02776, 434.36307), 'cup': (199.6197, 100.769),
         'vase': (264.1019, 434.9031)}


def furnish(room, item, box, cyl, sphere, mesh, rod):
    x, y, X, Y = item['box']
    z, Z = item['z']
    ox, oy = room['box'][:2]
    cx, cy = ox+(x+X)/2, oy+(y+Y)/2
    a, b = {'S': (1, 0), 'N': (-1, 0), 'E': (0, 1), 'W': (0, -1)}[item.get('front', 'S')]
    w, d = (Y-y, X-x) if b else (X-x, Y-y)
    h = Z-z
    kind = item['kind']
    serial = 0

    def name(label):
        nonlocal serial
        serial += 1
        return f'{label}_{serial:03d}'

    def p(u, v, t):
        i, j = (u-.5)*w, (v-.5)*d
        return cx+a*i-b*j, cy+b*i+a*j, z+t*h

    def block(n, m, l, f, bottom, r, back, top):
        i, j = (r-l)*w, (back-f)*d
        box(name(n), m, j if b else i, i if b else j, (top-bottom)*h,
            *p((l+r)/2, (f+back)/2, bottom))

    def bar(n, m, radius, start, end):
        rod(name(n), m, radius, p(*start), p(*end))

    def skin(n, m, u, v, rx, ry, profile, power=1, lean=0):
        # Closed horizontal rings; signed powers give rounded upholstery corners.
        verts, faces = [], []
        count = 32
        for t, scale in profile:
            base = len(verts)
            for i in range(count):
                q = tau*i/count
                c, s = cos(q), sin(q)
                verts.append(p(u+rx*scale*copysign(abs(c)**power, c),
                               v+ry*scale*copysign(abs(s)**power, s)+lean*(t-profile[0][0]), t))
                if base:
                    j, k = base+i, base+(i+1)%count
                    faces.extend(((j-count, k-count, k), (j-count, k, j)))
        for i in range(1, count-1):
            faces.extend(((0, i+1, i), (base, base+i, base+i+1)))
        mesh(name(n), m, verts, faces)

    def pad(n, m, l, f, bottom, r, back, top, lean=0):
        skin(n, m, (l+r)/2, (f+back)/2, (r-l)/2, (back-f)/2,
             [(bottom+(top-bottom)*t, s) for t, s in
              ((0,.84), (.08,.95), (.24,.994), (.52,1), (.8,.99), (.95,.94), (1,.76))], .29, lean)

    def feet(top, mat='walnut', inset=.08):
        for i in (inset, 1-inset):
            for j in (inset, 1-inset):
                radius = min(w,d,h*top)*.035
                dx, dy = (.5-i)*.08, (.5-j)*.08
                run = ((dx*w)**2+(dy*d)**2)**.5
                lift = radius*run/(run**2+(top*h)**2)**.5/h
                bar('leg', mat, radius, (i+dx*lift/top,j+dy*lift/top,lift),
                    (i+dx,j+dy,top))

    if kind == 'bed':
        feet(.16)
        block('frame','walnut',0,.01,.14,1,.96,.34)
        block('headboard','oak',0,.94,0,1,1,1)
        for i in range(2):
            pad('head_panel','linen',.012+i*.5,.905,.39,.488+i*.5,.94,.978)
        pad('mattress','ivory',.015,.012,.32,.985,.92,.59)
        e = item.get('soft_overhang',0)/w
        pad('quilt','linen',-e,0,.51,1+e,.695,.666)
        pad('turnback','ivory',-e,.59,.653,1+e,.704,.698)
        pad('runner','teal',-e,.10,.655,1+e,.30,.682)
        for j in (.12,.134,.267,.281):
            block('woven_stripe','linen',.015,j,.682,.985,j+.005,.684)
        for i in (.27,.73):
            pad('pillow','ivory',i-.214,.705,.58,i+.214,.905,.748)
            pad('bolster','teal',i-.135,.699,.63,i+.135,.778,.812,.21)
    elif kind in ('bench','stool','chair','sofa'):
        sofa = kind == 'sofa'
        low = kind in ('chair','sofa')
        level = .32 if sofa else .435 if low else .78
        feet(level)
        block('apron','walnut',.05,.05,level-.1,.95,.95,level)
        if sofa:
            block('deck','teal',.01,.01,.17,.99,.98,.33)
            pad('back','teal',.01,.78,.26,.99,1,1)
            for i in (0,.884):
                pad('arm','teal',i,.01,.25,i+.116,.91,.79)
            count = max(2,round(w/740))
            for i in range(count):
                l, r = .116+i*.768/count, .116+(i+1)*.768/count
                pad('seat','teal',l,0,.32,r,.78,.55)
                pad('backrest','teal',l,.59,.52,r,.783,.975,.07)
            for i in (.21,.79):
                pad('scatter','linen',i-.089,.38,.54,i+.089,.581,.94,.19)
        else:
            pad('seat','linen',0,0,level,1,.899 if low else 1,.535 if low else 1)
            if low:
                for i in (.105,.895):
                    bar('stile','walnut',.031*min(w,d),(i,.88,.4),(i,.96,.96))
                pad('crest','walnut',0,.876,.706,1,.963,1,.12)
                pad('lumbar','teal',.08,.815,.735,.92,.885,.969,.12)
            else:
                for j in (.1,.9):
                    bar('stretcher','brass',.018*min(w,d),(.1,j,.32),(.9,j,.32))
    elif kind in ('desk','tea','dining'):
        feet(.92,'iron' if kind == 'desk' else 'walnut')
        block('rail','walnut',.085,.092,.825,.915,.908,.925)
        block('top','stone' if kind == 'tea' else 'oak',0,0,.92,1,1,1)
        if kind == 'tea':
            block('lower_tray','oak',.116,.115,.22,.884,.885,.27)
            for j in (.112,.888):
                bar('support','iron',.013*min(w,d),(.083,j,.21),(.917,j,.21))
        if kind == 'desk':
            for i in (.125,.505):
                block('drawer','oak',i,.061,.786,i+.369,.555,.918)
                block('tab','brass',i+.149,.045,.848,i+.22,.063,.869)
    elif kind in ('wardrobe','base','island','nightstand'):
        tall = kind == 'wardrobe'
        side = .04 if kind == 'island' else 0
        block('plinth','walnut',.06,.14,0,.94,.94,.102)
        block('case','oak',side,.085,.1,1-side,1-side,.969)
        block('cap','stone' if kind in ('base','island') else 'walnut',0,0,.967,1,1,1)
        cols = max(1,round(w/520))
        rows = 2 if kind == 'nightstand' else 1
        for i in range(cols):
            l = side+i*(1-2*side)/cols
            span = (1-2*side)/cols
            for j in range(rows):
                t = .106+j*.858/rows
                block('panel','ivory',l+.005*span,.043,t,l+.995*span,.085,t+.849/rows)
                if tall:
                    block('inset','oak',l+.055*span,.034,t+.029,l+.945*span,.043,t+.82)
                    u = l+span*(.88 if not i%2 else .12)
                    block('pull','brass',u-.009*span,0,.38,u+.009*span,.035,.59)
                else:
                    block('pull','brass',l+.35*span,0,t+.66/rows,l+.65*span,.044,t+.69/rows)
    elif kind == 'shelf':
        rows, cols = max(1,round(h/355)), max(1,round(w/690))
        tw, th = min(.06/cols,22/w), min(.09/rows,22/h)
        block('back','walnut',0,.962,0,1,1,1)
        for i in range(cols+1):
            l = i*(1-tw)/cols
            block('upright','oak',l,0,0,l+tw,.962,1)
        for j in range(rows+1):
            t = j*(1-th)/rows
            block('shelf','oak',0,0,t,1,.962,t+th)
            if j == rows:
                break
            for i in range(cols):
                l = i*(1-tw)/cols+tw
                span = (1-tw)/cols-tw
                if (i+j)%3 == 1:
                    for k in range(3):
                        block('folio',('linen','teal','ivory')[k],l+.14*span,.16,t+th+k*.11/rows,
                              l+(.77+.035*k)*span,.86,t+th+(k+1)*.11/rows)
                else:
                    for k in range(6):
                        u = l+(.07+.086*k)*span
                        top = t+th+(.49+.056*((k*7+j)%5))/rows
                        block('book',('teal','ivory','clay','linen')[(k+i+j)%4],u,.18,t+th,u+.084*span,.89,top)
                        block('spine','brass',u,.17,top-.12/rows,u+.084*span,.18,top-.10/rows)
    elif kind == 'mirror':
        block('frame','brass',0,.14,0,1,1,1)
        block('silver','mirror',.025,0,.012,.975,.14,.988)
    elif kind == 'screen':
        for i in (.07,.93):
            block('foot','walnut',i-.035,0,0,i+.035,1,.035)
        for j in (.035,.94):
            block('rail','walnut',0,.35,j,1,.65,j+.06)
        count = max(4,round(w/65))
        for i in range(count):
            block('batten','oak',i/count,.42,.095,(i+.46)/count,.58,.94)
    elif kind == 'plant':
        skin('pot','clay',.5,.5,.31,.31,[(0,.68),(.024,.73),(.32,.94),(.33,1),(.365,1)])
        cyl(name('soil'),'walnut',min(w,d)*.286,.009*h,*p(.5,.5,.365))
        for i in range(17):
            q = i*2.39996
            length = .48-.022*i
            top = .56+.0275*i
            def leaf(t, offset=0, rise=0):
                return (.5+length*t*cos(q)-offset*sin(q),.5+length*t*sin(q)+offset*cos(q),
                        .37+(top-.37)*t+(.13-.007*i)*sin(t*3.14159)+rise)
            bar('stem','green',min(w,d,h)*.006,leaf(0),leaf(.45))
            verts = [p(*leaf(t,o,r)) for t,o,r in ((.39,0,0),(.68,-.069,0),(1,0,0),(.68,.069,0),(.68,0,.036),(.68,0,-.016))]
            mesh(name('leaf'),'green',verts,[(j,(j+1)%4,4) for j in range(4)]+[((j+1)%4,j,5) for j in range(4)])
    else:
        raise ValueError(f'Unsupported furniture: {kind}')

    for prop in item.get('props', ()):
        # CAD centers are plan offsets from SW, not front-relative coordinates.
        u, v = prop['center']
        cx, cy = ox+x+u, oy+y+v
        key = prop['asset']
        w, h = _PROP[key]
        d, z = prop['depth'], Z
        if key == 'lamp':
            skin('foot','brass',.5,.5,.34,.34,[(0,1),(.035,1),(.052,.78)])
            cyl(name('stem'),'brass',min(w,d)*.036,h*.62,*p(.5,.5,.05))
            sphere(name('bulb'),'glow',w*.19,d*.19,h*.122,*p(.5,.5,.696))
            skin('shade','linen',.5,.5,.5,.5,[(.63,1),(.64,1),(.99,.62),(1,.62)])
            skin('binding','brass',.5,.5,.5,.5,[(.626,1),(.637,1)])
        elif key == 'cup':
            skin('saucer','ceramic',.5,.5,.5,.5,[(0,.58),(.08,.89),(.145,1),(.17,1),(.135,.66)])
            skin('cup','ivory',.46,.5,.302,.32,[(.135,.58),(.26,.72),(.94,1),(1,1),(.998,.93),(.86,.91)])
            skin('tea','walnut',.46,.5,.274,.291,[(.86,1),(.89,1)])
            for l,r in zip(((.74,.83),(.88,.81),(.91,.55),(.83,.36)),((.88,.81),(.91,.55),(.83,.36),(.68,.35))):
                bar('handle','ceramic',.031*min(w,d,h),(l[0],.5,l[1]),(r[0],.5,r[1]))
        else:
            skin('vase','ceramic',.5,.5,.5,.5,[(0,.52),(.06,.64),(.23,.94),(.36,1),(.48,.93),(.67,.48),(.75,.33),(.945,.32),(.98,.38),(1,.38),(.999,.32),(.92,.27)])
            skin('band','teal',.5,.5,.5,.5,[(.748,.335),(.796,.333)])
