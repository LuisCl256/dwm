"""Control local de campaña U3-RC1. No modifica RUN anteriores ni lee secretos.
La clasificación es automática preliminar: exige revisión de evidencias humana.
"""
import argparse
import csv
import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
EVID=ROOT/'evidencias'; DEST=EVID/'campana_RC1'; BASE=DEST/'inicio.json'
VERSION='U3-RC1'; COMPOSE=['docker','compose','-p','flor-vida-u3-test']
CASES=[f'P{i:02d}' for i in range(1,33)]
VIEWS={'1440x900','390x844'}
SERVICES={'analytics','analytics_consumer','auth','broker','clients','frontend','gateway','graphql','inventory','mongo','order_producer','orders','payment_producer','payments','secret_manager'}

def dump(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def cmd(args):return subprocess.run(args,cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=90).stdout.strip()
def hashes():
    files=[ROOT/'compose.yaml']
    for folder in ('backend','frontend','mongo-init','rabbitmq','scripts','tests'):
        files.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and not any(part in ('__pycache__','.venv','node_modules','.git','secrets','.pytest_cache') for part in p.relative_to(ROOT).parts) and p.suffix not in ('.pyc','.pyo') and p.name!='.env')
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(files))}
def state():
    # Only image IDs and status; no Env, Mounts, headers or credentials.
    result={}
    for cid in cmd([*COMPOSE,'ps','-aq']).splitlines():
        row=cmd(['docker','inspect','--format','{{index .Config.Labels "com.docker.compose.service"}}|{{.Image}}|{{.State.Status}}|{{.State.ExitCode}}',cid]);name,img,status,exitcode=row.split('|')
        result[name]={'image':img,'status':status,'exit':int(exitcode)}
    if set(result)!=SERVICES|{'mongo_provision'} or any(result[n]['status']!='running' for n in SERVICES) or result['mongo_provision']['status']!='exited' or result['mongo_provision']['exit']!=0:
        raise SystemExit('Servicios no coinciden con la línea base esperada. Revisar docker compose ps -a.')
    ttl=cmd([*COMPOSE,'exec','-T','gateway','python','-c',"import os; print(os.getenv('JWT_TTL_SECONDS','1800'))"])
    if ttl!='1800':raise SystemExit('TTL no es 1800; restaurar configuración antes de continuar.')
    with urllib.request.urlopen('http://127.0.0.1:8000/api/inventory/products',timeout=20) as r: products=json.load(r)
    if len(products)!=9 or any(p['stock']!=20 or not p['activo'] for p in products) or not any(p['id']=='ramo-aurora' and p['precio']==18990 for p in products):raise SystemExit('Catálogo inicial distinto del protocolo. No se cambiará stock automáticamente.')
    return {'services':result,'ttl_env':ttl,'catalogo':sorted([{'id':p['id'],'stock':p['stock'],'precio':p['precio']} for p in products],key=lambda p:p['id'])}
def folders():return {p.name for p in EVID.glob('RUN*') if p.is_dir() and p.name[3:].isdigit()}
def start():
    if BASE.exists():raise SystemExit('Campaña ya iniciada. No se sobrescribe su línea base.')
    s=state(); DEST.mkdir(parents=True,exist_ok=True)
    dump(BASE,{'version':VERSION,'fecha':datetime.now().astimezone().isoformat(),'codigo_sha256':hashes(),'estado':s,'runs_previos':sorted(folders()),'alcance':'Código local y huellas de imágenes en momentos de control; no prueba por sí solo que la imagen se construyó desde ese código.'})
    print('Campaña RC1 registrada. 32 casos x 2 viewports = 64 ejecuciones previstas.')
def summary():
    b=read(BASE);s=state();same=hashes()==b['codigo_sha256'] and s==b['estado']
    if not same:raise SystemExit('Cambió código, imagen, TTL o catálogo respecto a inicio. No consolidar como misma campaña.')
    groups={(c,v):[] for c in CASES for v in VIEWS};issues=[];rows=[]
    for name in sorted(folders()-set(b['runs_previos']),key=lambda n:int(n[3:])):
        p=EVID/name/'registro.json'
        try:r=read(p);v=f"{r['viewport']['width']}x{r['viewport']['height']}";c=r['prueba'];status=r['estado'];assert r['RUN']==name and r['version']==VERSION and (c,v) in groups
        except (OSError,ValueError,KeyError,TypeError,AssertionError):issues.append(name+' registro faltante, inválido o fuera de RC1');continue
        groups[c,v].append((name,status));rows.append({'RUN':name,'Prueba':c,'Viewport':v,'Estado':status,'Version':r['version'],'Fecha':r.get('fecha_hora',''),'Ejecutor':r.get('ejecutor',''),'Observado':r.get('observado',''),'Registro':p.relative_to(ROOT).as_posix(),'Revision humana':'Pendiente'})
    results=[]
    for c in CASES:
        g=[groups[c,v] for v in sorted(VIEWS)]; flat=[s for group in g for _,s in group]
        if any(s.startswith('fallida') for s in flat):status='Fallida (incluye intermitencia)'
        elif any(s.startswith('bloqueada') for s in flat):status='Bloqueada'
        elif all(group and all(s.startswith('aprobada') for _,s in group) for group in g):status='Aprobada preliminar'
        else:status='Incompleta/no ejecutada'
        results.append({'prueba':c,'estado':status,'escritorio':groups[c,'1440x900'],'movil':groups[c,'390x844']})
    report={'version':VERSION,'fecha':datetime.now().astimezone().isoformat(),'linea_base_coincide':True,'ejecuciones_validas':len(rows),'pares_cubiertos':sum(bool(g) for g in groups.values()),'incidencias_registro':issues,'conteos':{k:sum(r['estado']==k for r in results) for k in ['Aprobada preliminar','Fallida (incluye intermitencia)','Bloqueada','Incompleta/no ejecutada']},'casos':results,'revision_humana':'Pendiente; no constituye indicador definitivo de logro.'}
    dump(DEST/'resumen_preliminar.json',report)
    with (DEST/'ejecuciones_preliminares.csv').open('w',encoding='utf-8-sig',newline='') as f:
        fields=['RUN','Prueba','Viewport','Estado','Version','Fecha','Ejecutor','Observado','Registro','Revision humana'];w=csv.DictWriter(f,fieldnames=fields,delimiter=';');w.writeheader();w.writerows(rows)
    print(json.dumps({k:v for k,v in report.items() if k!='casos'},ensure_ascii=False,indent=2))
    for r in results:
        if r['estado']!='Aprobada preliminar':print(r['prueba'],r['estado'],r['escritorio'],r['movil'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('accion',choices=['iniciar','resumen']);a=p.parse_args();start() if a.accion=='iniciar' else summary()
