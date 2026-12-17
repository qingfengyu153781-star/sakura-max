"""Executed only inside an isolated 3ds Max Batch process."""
import os, sys, json, math, traceback, random
from pathlib import Path
from pymxs import runtime as r
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
out=Path(os.environ['SAKURA_JOB']);folder=Path(os.environ['SAKURA_DIR']);phase=os.environ['SAKURA_PHASE']
scene=folder/'interior.max';P=r.Point3
layers={};materials={};prefix='';parts=[];rng=random.Random(221)
def need(ok,detail):
    if not ok:raise RuntimeError(detail)
def store(name,data): (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def material(k,c,rough=.58,tex=None,size=1000,metal=0):
    m=r.PhysicalMaterial();m.name='Sakura / '+k;m.base_color=r.color(*c);m.roughness=rough;m.metalness=metal
    if tex:
        for idx,prop in enumerate(['base_color_map','bump_map','roughness_map']):
            t=tex if idx==0 else 'indigo' if tex in ['aizome','flax'] else tex
            name=t+['_color','_height','_satin'][idx]+'.jpg' if idx or t not in ['aizome','flax'] else t+'.jpg'
            path=folder/name;need(path.is_file(),name)
            a=r.Bitmaptexture(filename=str(path));a.coords.blur=.56
            if idx:a.bitmap=r.openBitmap(str(path),gamma=1.0)
            setattr(m,prop,a);setattr(m,prop+'_on',True)
        m.bump_map_amt=.14;m.reflectivity=.33
    materials[k]=(m,size if tex else 0,c)
    return m
def palette():
    material('oak',(225,204,175),tex='wood',size=1620);material('walnut',(168,138,114),tex='wood',size=1080)
    material('plaster',(249,246,239),tex='wall',size=1850);material('stone',(142,142,137),tex='wall',size=720)
    material('linen',(246,242,229),tex='flax',size=155);material('teal',(223,240,236),tex='aizome',size=175)
    material('iron',(46,47,51),.35,metal=.6);material('brass',(186,140,76),.29,metal=.75)
    material('ivory',(232,227,211),.69);material('clay',(155,84,59));material('ceramic',(159,188,167),.2);material('green',(57,104,68))
    material('mirror',(240,240,240),.025,metal=1)
    m=material('glass',(241,246,249),.05);m.transparency=.98;m.trans_ior=1.52;m.trans_roughness=.025
    shade=material('shade',(255,224,177));shade.emission=.7;shade.emit_color=r.color(255,215,158);shade.emit_luminance=175
    m=material('glow',(255,238,191));m.emission=1.;m.emit_color=r.color(255,225,179);m.emit_luminance=350

def layer(o,name):
    if name not in layers:layers[name]=r.LayerManager.newLayerFromName(name)
    layers[name].addNode(o)
    return o

def attach(o,name,k,bevel=0):
    if prefix and name.startswith('shade_'):k='shade'
    label=prefix+name;need(len(parts)<25000,'scene too large');parts.append(label)
    o.name=f'{len(parts):05} '+label;layer(o,' · '.join(label.split('/')[:2]));m,size,color=materials[k];o.material=m;o.wirecolor=r.color(*color)
    if bevel>.12:
        a=r.Chamfer();a.amount=bevel;a.segments=3;r.addModifier(o,a)
    if size:
        u=r.UVWMap();u.maptype=4;u.width=u.height=u.length=size*rng.uniform(.92,1.08);r.addModifier(o,u)
        x,y,z=tuple(o.max-o.min)
        if k in ('oak','walnut'):
            if z>max(x,y):u.gizmo.rotation=r.quat(90,P(0,1,0))
            elif y>x:u.gizmo.rotation=r.quat(90,P(0,0,1))
        u.gizmo.position=P(*(rng.uniform(-.4,.4)*size for _ in range(3)))
    return o

def box(name,k,w,d,h,x,y,z):
    need(min(w,d,h)>0,name+' nonpositive size')
    bevel=min(2,min(w,d,h)*.07) if k not in ('linen','teal') else min(16,min(w,d,h)*.16)
    if not prefix and '/floor/' in name:bevel=.36
    return attach(r.Box(width=w,length=d,height=h,pos=P(x,y,z)),name,k,bevel)
def cyl(name,k,radius,h,x,y,z):return attach(r.Cylinder(radius=radius,height=h,sides=32,heightsegs=1,pos=P(x,y,z)),name,k)
def sphere(name,k,rx,ry,rz,x,y,z):
    o=r.Sphere(radius=rx,segs=28,pos=P(x,y,z));o.scale=P(1,ry/rx,rz/rx);return attach(o,name,k)
def rod(name,k,radius,start,end):
    v=P(*end)-P(*start);o=cyl(name,k,radius,r.length(v),*start);o.dir=r.normalize(v);return o
def mesh(name,k,verts,faces):
    o=r.mesh(vertices=[P(*v) for v in verts],faces=[P(a+1,b+1,c+1) for a,b,c in faces]);r.update(o);r.centerPivot(o);return attach(o,name,k)

def setup(room):
    rid=room['id'];x,y,X,Y=room['box'];w=X-x;d=Y-y;h=room['height'];cx=(x+X)/2;cy=(y+Y)/2
    def panel(tag,pos,axis,width,height,power,col):
        o=r.CR灯光();o.name=rid+'/'+tag;o.pos=P(*pos);o.dir=P(*axis);o.shape=1;o.width=width;o.height=height;o.color=r.color(*col);o.intensity=power;o.visibledirectly=False;o.visibleRefr=False;o.visibleRefl=True;o.occludeOtherLights=False;o.twosidedEmission=False;layer(o,rid+' · lighting')
    import envelope
    for op in room.get('openings',[]):
        if op['kind']!='window':continue
        ox,oy,dx,dy,_=envelope._frame(room,op['wall']);a,b=op['u'];z,Z=op['z'];u=(a+b)/2
        panel(op['id'],(ox+dx*u+dy*36,oy+dy*u-dx*36,(z+Z)/2),(-dy,dx,0),b-a,Z-z,13,(225,239,255))
    panel('bounce',(cx,cy,h-48),(0,0,1),w*.55,d*.42,2.8,(255,237,212))
    for i,(a,b,diameter) in enumerate(room.get('lights',[])):
        t=layer(r.targetObject(pos=P(x+a,y+b,0)),rid+' · lighting');o=r.TargetSpot(pos=P(x+a,y+b,h-36),target=t);o.name=rid+f'/spot{i}';o.multiplier=.24;o.rgb=r.color(255,230,196);o.hotspot=28;o.falloff=64;o.castShadows=True;layer(o,rid+' · lighting')
    for item in room.get('items',[]):
        for j,prop in enumerate(item.get('props',[])):
            if prop['asset']!='lamp':continue
            a,b=prop['center'];z=item['z'][1]+265
            panel(item['id']+f'/reading_{j}',(x+item['box'][0]+a,y+item['box'][1]+b,z),(0,0,1),162,162,25,(255,205,150))
    def rank(v):
        a,b=v;return min([math.hypot(max(i['box'][0]-a,0,a-i['box'][2]),max(i['box'][1]-b,0,b-i['box'][3])) for i in room.get('items',[]) if i['z'][1]>750] or [w+d])
    corners=[(a*w,b*d) for b in [.085,.915] for a in [.085,.915]]
    corners.sort(key=rank,reverse=True)
    for j,(a,b) in enumerate(corners[:2]):
        t=layer(r.targetObject(pos=P(cx+(cx-x-a)*.20,cy+(cy-y-b)*.20,h*.385)),rid+' · cameras')
        o=r.TargetCamera(pos=P(x+a,y+b,h*.46),target=t,fov=84);o.name=f'CAM_{rid}_{j+1}';o.farClip=100000;layer(o,rid+' · cameras')

def build(project):
    global prefix
    import envelope,furniture
    r.resetMaxFile(r.Name('noPrompt'));r.units.SystemType=r.Name('Millimeters');r.units.SystemScale=1.;r.units.DisplayType=r.Name('Metric')
    r.renderers.current=r.CoronaRenderer();r.renderers.current.progressive_passLimit=24;r.renderers.current.progressive_timeLimit=0;r.renderWidth=1920;r.renderHeight=1080
    r.backgroundColor=r.color(201,220,240);r.useEnvironmentMap=False;palette();args=(box,cyl,sphere,mesh,rod)
    envelope.build(project,*args);counts={}
    for room in project['rooms']:
        for item in room.get('items',[]):
            prefix=room['id']+'/furniture/'+item['id']+'/';n=len(parts);furniture.furnish(room,item,*args);need(len(parts)>n,'empty '+prefix);counts[prefix]=len(parts)-n
        prefix='';setup(room)
    for t in r.getClassInstances(r.Bitmaptexture):t.filename=Path(t.filename).name
    need(r.saveMaxFile(str(scene)),'save failed');return counts

def run():
    project=json.loads((out/'project.json').read_text(encoding='utf8'));action=json.loads((out/'request.json').read_text())['action']
    if phase=='build':counts=build(project)
    else:
        need(r.loadMaxFile(str(scene),quiet=True),'load failed');counts=json.loads((out/'build.json').read_text(encoding='utf8'))['items']
    names=[o.name for o in r.geometry];need(len(names)==len(set(names)) and names,'geometry names')
    for k,n in counts.items():need(sum(v.split(' ',1)[-1].startswith(k) for v in names)==n,k+' count')
    maps=set()
    for t in r.getClassInstances(r.Bitmaptexture):
        f=Path(t.filename);maps.add(f.name);need((folder/f.name).is_file(),'missing '+str(f))
        if phase!='build':need(Path(r.mapPaths.getFullFilePath(t.filename)).resolve()==folder/f.name and t.bitmap and t.bitmap.width>0,'unresolved '+str(f))
    need(maps and str(r.units.SystemType).lower()=='millimeters','units/maps')
    renders=[];cams=[o.name for o in r.cameras if o.name.startswith('CAM_')];need(len(cams)==2*len(project['rooms']),'cameras')
    if phase!='build' and action in ('preview','publish'):
        high=action=='publish';R=r.renderers.current;R.progressive_passLimit=16 if high else 5;R.adaptivity_enable=False
        for room in project['rooms']:
            key='CAM_'+room['id']+'_1';name=key+'.png';r.render(camera=r.getNodeByName(key),outputwidth=1920 if high else 880,outputheight=1080 if high else 495,outputfile=str(out/name),vfb=False);renders.append(name)
    store(phase+'.json',dict(geometry=len(names),items=counts,cameras=cams,maps=sorted(maps),renders=renders,renderer=str(r.classOf(r.renderers.current)),parts=names))
try:run()
except Exception:
    (out/'failure.txt').write_text(traceback.format_exc(),encoding='utf8');raise
