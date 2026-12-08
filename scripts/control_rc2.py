"""RC2: separate baseline and summary; RC1 originals remain unchanged."""
import argparse, hashlib, json, urllib.request
import control_rc1 as rc

rc.VERSION='U3-RC2'; rc.DEST=rc.EVID/'campana_RC2'; rc.BASE=rc.DEST/'inicio.json'
OLD=rc.EVID/'campana_RC1'/'inicio.json'

def verify():
    old=rc.read(OLD)
    now=rc.hashes()
    # Functional backend and infrastructure must not change for this UI-only increment.
    prefixes=('backend/','mongo-init/','rabbitmq/','tests/')
    keep=lambda d:{k:v for k,v in d.items() if k=='compose.yaml' or k.startswith(prefixes)}
    if keep(now)!=keep(old['codigo_sha256']):raise SystemExit('Backend/infraestructura distinto de RC1; detener campaña.')
    st=rc.state()
    for k,v in old['estado']['services'].items():
        if k!='frontend' and st['services'][k]['image']!=v['image']:raise SystemExit('Imagen no frontend distinta de RC1: '+k)
    for path in ('css/style.css','mi-cuenta.html'):
        with urllib.request.urlopen('http://127.0.0.1:8080/'+path,timeout=20) as r: data=r.read()
        if hashlib.sha256(data).hexdigest()!=now['frontend/'+path]:raise SystemExit('Frontend desplegado no coincide: '+path)
    return st

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('accion',choices=['iniciar','resumen']);a=p.parse_args()
    verify()
    if a.accion=='iniciar':
        if rc.BASE.exists():raise SystemExit('Campaña RC2 ya iniciada; no se sobrescribe su línea base.')
        rc.DEST.mkdir(parents=True,exist_ok=True)
        rc.dump(rc.BASE,{'version':rc.VERSION,'fecha':rc.datetime.now().astimezone().isoformat(),'codigo_sha256':rc.hashes(),'estado':rc.state(),'runs_previos':sorted(rc.folders()),'alcance':'Corrección visual; backend e imágenes no frontend coinciden con RC1. CSS y HTML modificados verificados por HTTP.'})
        print('Campaña RC2 registrada. 32 casos x 2 viewports = 64 ejecuciones previstas; validación responsiva separada.')
    else:rc.summary()
