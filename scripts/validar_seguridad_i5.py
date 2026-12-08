"""P18 and P29 on real local Docker. P30–P32 reuse validar_compra_i3.py.
P18 temporarily recreates only the gateway with a 20-second TTL and restores it.
Never saves raw tokens, passwords, container configuration or HTTP headers.
"""
import argparse
import base64
import json
import os
import secrets
import subprocess
import time
from datetime import datetime, timezone
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect
from validar_compra_i3 import ROOT, API, UI, COMPOSE, folder_new, dump, run as purchase

ME='/api/clients/clients/me'

def docker(args, env=None):
    return subprocess.run(args,cwd=ROOT,env=env,check=True,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180).stdout.strip()

def gateway_ttl(seconds):
    env={**os.environ,'FLOR_JWT_TTL_SECONDS':str(seconds)}
    docker([*COMPOSE,'up','-d','--no-deps','--force-recreate','gateway'],env)

def check_gateway(ctx):
    for _ in range(40):
        try:
            if ctx.request.get(API+'/health',timeout=3000).status==200:return
        except Exception:pass
        time.sleep(1)
    raise AssertionError('Gateway no disponible')

def run(browser, viewport, case, executor):
    folder=folder_new();ctx=browser.new_context(viewport=viewport);page=ctx.new_page()
    rec=dict(RUN=folder.name,prueba=case,criterio='CA13' if case=='P18' else 'CA14',version='U3-RC2',revision_prueba='1.0',fecha_hora=datetime.now().astimezone().isoformat(),ejecutor=executor,navegador=f'Chromium {browser.version}',viewport=viewport,emulacion=viewport['width']==390,entorno='Docker local flor-vida-u3-test',rol='cliente ficticio' if case=='P18' else 'operador/visitante',estado='bloqueada',esperado='JWT genuino expira; 401, sesión local eliminada, relogin exitoso, TTL restaurado' if case=='P18' else 'Solo 8000/8080 localhost; 4 redes internas; rutas internas 404',correlaciones=[],limitacion='Entorno local y datos ficticios; revisión humana pendiente')
    step='precondiciones';started=False;ttl_changed=False
    def record(r,label,code):
        trace=r.headers.get('x-request-id');dump(folder/(label+'.json'),{'status':r.status,'trace':trace})
        if trace:rec['correlaciones'].append(trace)
        assert r.status==code, label
    def screen(label):page.screenshot(path=folder/(label+'.png'),full_page=True,mask=[page.locator('input[type=password]')])
    try:
        check_gateway(ctx);started=True
        if case=='P18':
            step='TTL temporal';ttl_changed=True;gateway_ttl(20);check_gateway(ctx)
            email='u3i5-'+uuid4().hex+'@example.org';pw=secrets.token_urlsafe(24)
            r=ctx.request.post(API+'/auth/register',data={'nombre':'Cliente Ficticio TTL','email':email,'password':pw});record(r,'registro',201)
            page.goto(UI+'/mi-cuenta.html')
            def login(label,ttl):
                expect(page.locator('#login-form')).to_be_visible(timeout=20000)
                page.locator('#login-form [name=email]').fill(email);page.locator('#login-form [name=password]').fill(pw)
                with page.expect_response(lambda r:r.url==API+'/auth/login' and r.request.method=='POST',timeout=25000) as event:page.locator('#login-form button').click()
                r=event.value;record(r,label,200);data=r.json();assert data['expires_in']==ttl
                payload=data['access_token'].split('.')[1];claims=json.loads(base64.urlsafe_b64decode(payload+'='*(-len(payload)%4)))
                assert claims['exp']-claims['iat']==ttl
                expect(page.locator('#profile-form')).to_be_visible(timeout=15000)
                dump(folder/(label+'_tiempos.json'),{'iat':claims['iat'],'exp':claims['exp'],'ttl':ttl})
                return claims['exp']
            step='login genuino';expiry=login('login_ttl',20);screen('sesion_valida')
            step='esperar expiración y recargar';time.sleep(max(0,expiry-time.time()+2))
            with page.expect_response(lambda r:r.url==API+ME and r.request.method=='GET',timeout=25000) as event:page.reload()
            record(event.value,'perfil_expirado',401);expect(page.locator('#login-form')).to_be_visible();expect(page.locator('#profile-form')).to_be_hidden();assert not page.evaluate('Boolean(window.FlorSession.read())');screen('expirado')
            dump(folder/'expiracion.json',{'exp':expiry,'observado_epoch':time.time(),'session_storage_eliminado':True})
            step='restaurar TTL y relogin';gateway_ttl(1800);check_gateway(ctx);login('relogin_normal',1800);screen('recuperacion');page.locator('#logout-button').click();expect(page.locator('#login-form')).to_be_visible();ttl_changed=False;rec['restauracion']='TTL normal 1800 verificado mediante nuevo login'
        else:
            step='catálogo y puertos';page.goto(UI+'/catalogo.html');expect(page.locator('[data-pedir="ramo-aurora"]')).to_be_visible(timeout=20000);screen('catalogo')
            ids=docker([*COMPOSE,'ps','-aq']).splitlines();assert ids
            # Filter inspect at source, never output Env or mounts.
            template='{{index .Config.Labels "com.docker.compose.service"}} {{json .HostConfig.PortBindings}}'
            bindings={}
            for ident in ids:
                row=docker(['docker','inspect','--format',template,ident]);name,val=row.split(' ',1);bindings[name]=json.loads(val) or {}
            assert bindings['frontend']=={'80/tcp':[{'HostIp':'127.0.0.1','HostPort':'8080'}]}
            assert bindings['gateway']=={'8000/tcp':[{'HostIp':'127.0.0.1','HostPort':'8000'}]}
            assert 'secret_manager' in bindings and all(not v for k,v in bindings.items() if k not in ('frontend','gateway'))
            dump(folder/'puertos.json',bindings)
            step='redes internas';nets={name:docker(['docker','network','inspect','--format','{{.Internal}}','flor-vida-u3-test_'+name])=='true' for name in ('edge','private_api','private_data','private_messaging','private_secrets')}
            assert not nets['edge'] and all(nets[n] for n in nets if n!='edge');dump(folder/'redes.json',nets)
            step='rutas privadas';record(ctx.request.post(API+'/api/inventory/internal/reserve',data={}), 'ruta_interna',404);record(ctx.request.get(API+'/api/secret_manager/v1/secrets/jwt_private.pem'),'ruta_secretos',404)
            rec['restauracion']='Sin cambios'
        rec['estado']='aprobada (preliminar, revisar evidencia)';rec['observado']=rec['esperado']
    except Exception as e:
        rec['estado']='fallida' if started else 'bloqueada';rec['observado']=f'{step}: {type(e).__name__}; revisar registros'
        try:screen('error')
        except Exception:pass
    finally:
        if ttl_changed:
            try:gateway_ttl(1800);check_gateway(ctx);rec['restauracion']='TTL 1800 restaurado; relogin no necesariamente verificado'
            except Exception:rec['restauracion']='FALLÓ: restaurar Gateway con TTL 1800 antes de continuar';rec['estado']='fallida'
        ctx.close();dump(folder/'registro.json',rec);print(f"{folder.name} {case} {viewport}: {rec['estado']} — {rec['observado']}",flush=True)
    return rec

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--caso',choices=['P18','P29','P30','P31','P32']);parser.add_argument('--viewport',choices=['escritorio','movil','ambos'],default='ambos');args=parser.parse_args()
    if input('¿Entorno ficticio flor-vida-u3-test? Se recreará Gateway y se crearán/cancelarán pedidos ficticios [si/no]: ').strip().lower() not in ('si','sí'):raise SystemExit('Cancelado')
    executor=input('Integrante: ').strip();assert executor
    results=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        for w,h in {'escritorio':[(1440,900)],'movil':[(390,844)],'ambos':[(1440,900),(390,844)]}[args.viewport]:
            for case in ([args.caso] if args.caso else ['P29','P30','P31','P32','P18']):
                fn=purchase if case in ('P30','P31','P32') else run
                r=fn(browser,{'width':w,'height':h},case,executor);results.append(r)
                if r.get('restauracion','').startswith('FALLÓ'):raise SystemExit('Restauración fallida, revisar antes de continuar')
        browser.close()
    if any(not r['estado'].startswith('aprobada') for r in results):raise SystemExit(1)
