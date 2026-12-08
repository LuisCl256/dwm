"""P13–P17. Real Docker; creates unique fictional clients; no credentials in artifacts.
Run from root. P18 genuine expiry and P19/P20 complete controls are deferred.
"""
import json
import secrets
import subprocess
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
EVID=ROOT/'evidencias'
API='http://127.0.0.1:8000'
UI='http://127.0.0.1:8080'
ME='/api/clients/clients/me'
COMPOSE=['docker','compose','-p','flor-vida-u3-test']
CA={'P13':'CA02','P14':'CA02','P15':'CA03','P16':'CA03','P17':'CA13'}
EXPECTED={'P13':'201 registro, 200 login y perfil, sesión tras navegar/recargar', 'P14':'401 credenciales incorrectas y GET protegido sin sesión 401', 'P15':'PATCH 200; nombre y teléfono persistentes tras recarga y nueva sesión', 'P16':'nombre corto bloqueado por UI, PATCH 422, perfil sin cambios', 'P17':'logout, recarga sin perfil, GET protegido sin token 401'}

def dump(path,obj): path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def folder_new():
    n=1
    while (EVID/f'RUN{n:03d}').exists():n+=1
    p=EVID/f'RUN{n:03d}';p.mkdir(parents=True);return p

def execute(browser,viewport,case,executor):
    folder=folder_new(); ctx=browser.new_context(viewport=viewport); page=ctx.new_page()
    email=f'u3i2-{uuid4().hex[:16]}@example.org'; password=secrets.token_urlsafe(24)
    rec=dict(RUN=folder.name,prueba=case,criterio=CA[case],version='U3-RC2',fecha_hora=datetime.now().astimezone().isoformat(),ejecutor=executor,navegador=f'Chromium {browser.version}',viewport=viewport,emulacion=viewport['width']==390,entorno='Docker local flor-vida-u3-test',rol='visitante/cliente',estado='bloqueada',esperado=EXPECTED[case],observado='',correlaciones=[],fixture=email,limitacion='Cuentas ficticias nuevas, no eliminadas automáticamente; revisión humana pendiente; emulación de viewport')
    step='precondiciones'; started=False
    def capture(response,label,code):
        trace=response.header_value('x-request-id') if hasattr(response,'header_value') else response.headers.get('x-request-id')
        data=response.json(); allowed=('id','email','nombre','telefono','role','activo','direcciones','detail','expires_in','token_type')
        safe={k:v for k,v in data.items() if k in allowed and (k!='detail' or isinstance(v,str))} if isinstance(data,dict) else {}
        # Detail from all endpoints is restricted to generic text in I2; record no input or secrets.
        if isinstance(data,dict) and 'detail' in data: safe['detail']='[mensaje de error omitido; consultar HTTP y captura]'
        dump(folder/f'{label}_http.json',dict(status=response.status,url=response.url,trace=trace,body=safe))
        if trace:rec['correlaciones'].append(trace)
        assert response.status==code,f'{label}: HTTP esperado {code}, observado {response.status}'
        assert trace,f'{label}: sin correlación'
        if isinstance(data,dict) and label!='login' and label!='relogin':assert 'password_hash' not in data and 'access_token' not in data and 'password' not in data,'campo sensible inesperado'
        return data
    def from_ui(path,method,action,label,code):
        with page.expect_response(lambda r:r.url==API+path and r.request.method==method,timeout=25000) as event:action()
        return capture(event.value,label,code)
    def login(label='login',pw=None,code=200):
        page.locator('#login-form [name=email]').fill(email)
        page.locator('#login-form [name=password]').fill(password if pw is None else pw)
        if code==200:
            with page.expect_response(lambda r:r.url==API+ME and r.request.method=='GET',timeout=25000) as profile:
                data=from_ui('/auth/login','POST',lambda:page.locator('#login-form button').click(),label,code)
            assert data['role']=='client'; capture(profile.value,label+'_perfil',200)
            expect(page.locator('#profile-form')).to_be_visible()
            return data['access_token']
        from_ui('/auth/login','POST',lambda:page.locator('#login-form button').click(),label,code)
        expect(page.locator('#status')).to_contain_text('HTTP 401')
    def direct(method,path,label,code,token=None,data=None):
        kwargs={'headers':{'Authorization':f'Bearer {token}'} if token else {}}
        if data is not None:kwargs['data']=data
        r=ctx.request.fetch(API+path,method=method,**kwargs)
        return capture(r,label,code)
    def screenshot(label):
        page.screenshot(path=folder/f'{label}.png',full_page=True,mask=[page.locator('input[type=password]')])
    try:
        page.goto(UI+'/mi-cuenta.html',wait_until='domcontentloaded');expect(page.locator('#register-form')).to_be_visible()
        started=True;step='registro'
        page.locator('#register-form [name=nombre]').fill('Cliente A de prueba');page.locator('#register-form [name=email]').fill(email);page.locator('#register-form [name=password]').fill(password)
        registered=from_ui('/auth/register','POST',lambda:page.locator('#register-form button').click(),'registro',201)
        assert registered['email']==email and registered['role']=='client'
        expect(page.locator('#status')).to_contain_text('HTTP 201')
        if case=='P14':
            step='login inválido';login(pw='incorrecta-'+secrets.token_hex(10),code=401)
            expect(page.locator('#profile-form')).to_be_hidden();direct('GET',ME,'sin_sesion',401);screenshot('rechazo')
        else:
            step='login';token=login();initial=direct('GET',ME,'perfil_independiente',200,token);assert initial['id']==registered['id'] and initial['email']==email
            expect(page.locator('#profile-form [name=email]')).to_have_value(email)
            if case=='P13':
                step='navegación';page.goto(UI+'/catalogo.html');expect(page.locator('[data-account-link]').first).to_contain_text('sesión')
                page.goto(UI+'/mi-cuenta.html');expect(page.locator('#profile-form [name=email]')).to_have_value(email);page.reload();expect(page.locator('#profile-form [name=email]')).to_have_value(email);screenshot('sesion_persistente')
                # Complementary controls, NOT full P19/P20 or P18.
                step='controles complementarios';from_ui('/api/clients/clients','GET',lambda:page.locator('#admin-button').click(),'control_rol',403)
                from_ui(ME,'GET',lambda:page.locator('#tamper-button').click(),'control_jwt',401)
                expect(page.locator('#profile-form')).to_be_visible();screenshot('jwt_rechazado')
            elif case=='P15':
                step='edicion';page.locator('#profile-form [name=nombre]').fill('Cliente A Editado');page.locator('#profile-form [name=telefono]').fill('+56911112222')
                from_ui(ME,'PATCH',lambda:page.locator('#profile-form button').click(),'edicion',200)
                expect(page.locator('#status')).to_contain_text('HTTP 200');page.reload();expect(page.locator('#profile-form [name=nombre]')).to_have_value('Cliente A Editado')
                page.locator('#logout-button').click();token=login('relogin');after=direct('GET',ME,'nueva_sesion',200,token)
                assert after['nombre']=='Cliente A Editado' and after['telefono']=='+56911112222';expect(page.locator('#profile-form [name=telefono]')).to_have_value('+56911112222');screenshot('persistencia')
            elif case=='P16':
                step='validacion';page.locator('#profile-form [name=nombre]').fill('X');page.locator('#profile-form button').click();assert not page.locator('#profile-form').evaluate('(f)=>f.checkValidity()')
                direct('PATCH',ME,'invalido',422,token,{'nombre':'X'});after=direct('GET',ME,'sin_cambios',200,token);assert initial==after;screenshot('validacion')
            elif case=='P17':
                step='logout';page.locator('#logout-button').click();expect(page.locator('#profile-form')).to_be_hidden();page.reload();expect(page.locator('#profile-form')).to_be_hidden();expect(page.locator('#login-form')).to_be_visible();direct('GET',ME,'sin_sesion',401);screenshot('sesion_cerrada')
        step='trazas';raw=subprocess.run([*COMPOSE,'logs','--no-color','--tail','500','gateway','auth','clients'],cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60).stdout
        lines=[l for l in raw.splitlines() if any(f'trace={t}' in l for t in rec['correlaciones'])]
        (folder/'trazas.txt').write_text('\n'.join(lines),encoding='utf-8');assert all(any(f'trace={t}' in l and 'gateway-' in l for l in lines) for t in rec['correlaciones']),'Faltan trazas Gateway'
        rec['estado']='aprobada (preliminar, revisar evidencia)';rec['observado']=EXPECTED[case]
    except Exception as exc:
        # Do not persist exception details, which may include HTTP headers or values.
        rec['estado']='fallida' if started else 'bloqueada';rec['observado']=f'Paso {step}: {type(exc).__name__}; revisar capturas y HTTP saneados'
        try:screenshot('observacion_error')
        except Exception:pass
    finally:
        ctx.close();dump(folder/'registro.json',rec);print(f"{folder.name} {case} {viewport}: {rec['estado']} — {rec['observado']}",flush=True)
    return rec

if __name__=='__main__':
    if input('¿Confirmas entorno ficticio flor-vida-u3-test y creación de cuentas ficticias? [si/no]: ').strip().lower() not in ('si','sí'):raise SystemExit('Cancelado')
    executor=input('Identificador del integrante (sin datos sensibles): ').strip()
    if not executor:raise SystemExit('Identificador requerido')
    with sync_playwright() as pw:
        browser=pw.chromium.launch();results=[execute(browser,{'width':w,'height':h},case,executor) for w,h in [(1440,900),(390,844)] for case in CA];browser.close()
    print('Revisar evidencias; P18–P20 se ejecutan en otras suites; resultados RC2 sujetos a revisión humana.')
    if any(not r['estado'].startswith('aprobada') for r in results):raise SystemExit(1)
