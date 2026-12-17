"""One request, one fresh output. Only the installed script enters Max."""
import argparse, hashlib, json, os, shutil, subprocess, sys, traceback, zipfile, struct
from pathlib import Path
from preflight import validate
ROOT=Path(__file__).resolve().parents[1]
def write(f,data): f.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def launch(out,exe,mode,scene):
    env=dict(os.environ,SAKURA_JOB=str(out),SAKURA_PHASE=mode,SAKURA_DIR=str(scene))
    with (out/(mode+'.log')).open('wb') as log:
        result=subprocess.run([str(exe),str(ROOT/'engine'/'max_scene.py')],env=env,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=3200)
    require(not result.returncode and (out/(mode+'.json')).is_file(),f'{mode}: see {mode}.log and failure.txt')
    return json.loads((out/(mode+'.json')).read_text(encoding='utf8'))
def run(a):
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    info=dict(action=a.action,status='blocked',issues=[],manual_review=True)
    try:
        if a.action=='init':
            shutil.copyfile(ROOT/'examples/detail.json',out/'project.json');info['status']='template';return
        require(a.project and a.project.is_file() and a.project.stat().st_size<2000000,'Provide an existing project JSON under 2 MB')
        raw=a.project.read_bytes();project=json.loads(raw.decode('utf-8-sig'),parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite '+x)))
        info['input_sha256']=hashlib.sha256(raw).hexdigest();info['issues']=validate(project)
        if any(i['severity']=='error' for i in info['issues']):return
        write(out/'project.json',project)
        if a.action=='check':info['status']='checked';return
        exe=Path(os.environ.get('SAKURA_MAX_BATCH','C:/Program Files/Autodesk/3ds Max 2026/3dsmaxbatch.exe'))
        require(exe.is_absolute() and exe.name.lower()=='3dsmaxbatch.exe' and exe.is_file(),'Set SAKURA_MAX_BATCH to installed 3dsmaxbatch.exe')
        scene=out/'scene';scene.mkdir()
        for f in (ROOT/'assets').glob('*.jpg'):shutil.copyfile(f,scene/f.name)
        write(out/'request.json',{'action':a.action});build=launch(out,exe,'build',scene)
        info['model']='scene/interior.max';info['geometry']=build['geometry']
        files=[scene/'interior.max']+[scene/n for n in build['maps']]
        require(all(f.is_file() and f.parent.resolve()==scene and f.stat().st_size>0 for f in files),'missing assets')
        manifest={f.name:sha(f) for f in files};write(out/'manifest.json',manifest)
        archive=out/'interior.zip';trial=out/'reopen';trial.mkdir()
        with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED) as z:
            for f in files+[out/'project.json',out/'manifest.json',out/'build.json']:z.write(f,f.name)
        with zipfile.ZipFile(archive) as z:
            require(z.testzip() is None,'CRC');z.extractall(trial)
        require(all(sha(trial/n)==v for n,v in manifest.items()),'archive mismatch')
        check=launch(out,exe,'recheck',trial)
        require(check['maps']==build['maps'] and check['geometry']==build['geometry'],'scene changed at reopen')
        info['renders']=check['renders'];info['archive']='interior.zip';info['maps']=len(build['maps'])
        if a.action in ('publish','preview'):
            require(len(check['renders'])==len(project['rooms']),'incomplete views')
            for f in check['renders']:
                data=(out/f).read_bytes();require(data[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',data[16:24])==((1920,1080) if a.action=='publish' else (880,495)) and b'IEND' in data[-16:],'invalid render '+f)
        info['status']='review'
    except Exception as e:
        info['issues'].append(dict(severity='error',code='ENGINE',detail=str(e)));(out/'trace.txt').write_text(traceback.format_exc(),encoding='utf8')
    finally:
        write(out/'report.json',info);print(json.dumps(dict(status=info['status'],report=str(out/'report.json'),issues=len(info['issues']),errors=[x for x in info['issues'] if x['severity']=='error'][:6],archive=info.get('archive'),renders=info.get('renders'))))
        if info['status']=='blocked':raise SystemExit(1)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['init','check','build','preview','publish']);p.add_argument('output',type=Path);p.add_argument('--project',type=Path);run(p.parse_args())
