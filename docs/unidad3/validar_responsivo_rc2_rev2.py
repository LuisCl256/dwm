"""UI01–UI05, real local Docker. Captures only fictional accounts and no credentials."""
import argparse, getpass, json, secrets, re, sys, hashlib
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect
# Este instrumento complementario vive fuera de scripts/ para no alterar la huella RC2.
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import control_rc2 as control

REVISION='2.0'
INSTRUMENT_SHA256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
API='http://127.0.0.1:8000'; UI='http://127.0.0.1:8080'
DEST=ROOT/'evidencias'/'responsivo_RC2'; ORD='/api/orders/orders'; PROD='/api/inventory/products/ramo-aurora'

def dump(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def check(r,status):
    assert r.status==status, f'HTTP {r.status}, esperado {status}'
    return r.json()

def run(browser,w,h,executor,admin,employee):
    folder=DEST/(f'{w}x{h}_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'));folder.mkdir(parents=True)
    report={'version':'U3-RC2','revision_prueba':REVISION,'instrumento_sha256':INSTRUMENT_SHA256,'viewport':{'width':w,'height':h},'ejecutor':executor,'fecha':datetime.now().astimezone().isoformat(),'navegador':browser.version,'estado':'fallida','medidas':[],'restauracion':'Pendiente','limitacion':'Emulación de viewport, no dispositivo físico; capturas y revisión humana pendientes.'}
    ctx=browser.new_context(viewport={'width':w,'height':h},reduced_motion='reduce');page=ctx.new_page();token=None;step='precondiciones'
    def screen(label,selector=None):
        # Measure actual document rather than hiding horizontal overflow.
        if selector:
            el=page.locator(selector).first;expect(el).to_be_visible(timeout=20000);el.scroll_into_view_if_needed();box=el.bounding_box()
        else:
            page.evaluate("window.scrollTo({top:0,left:0,behavior:'instant'})");box=None
        d=page.evaluate('''() => ({viewport:innerWidth,documento:document.documentElement.scrollWidth,body:document.body.scrollWidth,alto:innerHeight})''')
        d.update(pantalla=label,control_dentro=box is None or (box['x']>=-1 and box['x']+box['width']<=w+1))
        d['sin_desborde']=d['viewport']==w and max(d['documento'],d['body'])<=w+1
        page.screenshot(path=folder/(label+'.png'),full_page=False,mask=[page.locator('input[type=password]')],animations='disabled')
        report['medidas'].append(d);dump(folder/'registro.json',report)
        assert d['sin_desborde'] and d['control_dentro'],label+' desborde/control fuera'
    def menu(label):
        page.evaluate("window.scrollTo({top:0,left:0,behavior:'instant'})")
        if w<=1200:
            b=page.locator('.nav-toggle');expect(b).to_be_visible();b.click();expect(b).to_have_attribute('aria-expanded','true');expect(page.locator('.nav-links a').first).to_be_visible();screen(label+'_menu','.nav-links');b.click();expect(b).to_have_attribute('aria-expanded','false')
        else:expect(page.locator('.nav-links a').first).to_be_visible();screen(label+'_menu','.nav-links')
    def login(email,pw):
        page.goto(UI+'/mi-cuenta.html');expect(page.locator('#login-form')).to_be_visible(timeout=20000)
        page.locator('#login-form [name=email]').fill(email);page.locator('#login-form [name=password]').fill(pw)
        with page.expect_response(lambda r:r.url==API+'/auth/login' and r.request.method=='POST',timeout=25000) as e:page.locator('#login-form button').click()
        t=check(e.value,200)['access_token'];expect(page.locator('#profile-form')).to_be_visible(timeout=20000);return t
    def logout():
        page.goto(UI+'/mi-cuenta.html');expect(page.locator('#logout-button')).to_be_enabled(timeout=20000);page.locator('#logout-button').click();expect(page.locator('#login-form')).to_be_visible()
    def direct(method,path,status,body=None):
        return check(ctx.request.fetch(API+path,method=method,headers={'Authorization':'Bearer '+token} if token else {},**({'data':body} if body is not None else {})),status)
    try:
        assert direct('GET',PROD,200)['stock']==20
        step='inicio';page.goto(UI+'/index.html');menu('inicio');screen('inicio')
        step='catálogo: carga';page.goto(UI+'/catalogo.html');expect(page.locator('[data-pedir="ramo-aurora"]')).to_be_visible(timeout=20000)
        step='catálogo: menú';menu('catalogo')
        step='catálogo: buscador';search=page.locator('[data-action="toggle-search"]');search.click();expect(page.locator('#buscar-header')).to_be_visible();screen('catalogo_busqueda','#buscar-header');search.click();expect(search).to_have_attribute('aria-expanded','false')
        step='catálogo: filtro Ramos';chip=page.locator('[data-filter-bar] button[data-categoria="ramos"]');expect(chip).to_have_count(1);chip.click();expect(chip).to_have_attribute('aria-pressed','true');expect(page.locator('[data-pedir="ramo-aurora"]')).to_be_visible();assert page.locator('[data-product-grid] article:not([data-categoria="ramos"])').count()==0;screen('catalogo_filtros','[data-filter-bar]')
        step='cuenta';email='rc2-responsivo-'+uuid4().hex+'@example.org';pw=secrets.token_urlsafe(24)
        direct('POST','/auth/register',201,{'nombre':'Cliente Ficticio RC2','email':email,'password':pw,'telefono':'+56912345678'})
        page.goto(UI+'/mi-cuenta.html');menu('cuenta');screen('cuenta_login','#login-form');token=login(email,pw);screen('cuenta_perfil','#profile-form');screen('cuenta_logout','#logout-button')
        step='pedido';page.goto(UI+'/catalogo.html');page.locator('[data-pedir="ramo-aurora"]').click();expect(page.locator('#tipoArreglo')).to_have_value('ramo-aurora',timeout=20000);expect(page.locator('#form-pedido [type=submit]')).to_be_enabled(timeout=20000)
        page.locator('#cantidad').fill('2');page.locator('#fechaEntrega').fill((datetime.now()+timedelta(days=1)).date().isoformat());page.locator('#direccion').fill('Calle Ficticia 123');page.locator('#terminos').check();screen('pedido_formulario','#fechaEntrega')
        page.locator('#telefono').fill('123');page.locator('#form-pedido [type=submit]').click();expect(page.locator('#telefono').locator('..').locator('.error-msg')).to_be_visible();screen('pedido_error','#telefono');page.locator('#telefono').fill('+56912345678');page.locator('#telefono').blur();screen('pedido_enviar','#form-pedido [type=submit]');page.locator('#form-pedido [type=submit]').click();page.wait_for_url('**/confirmacion.html?pedido=*',timeout=30000)
        step='confirmación';expect(page.locator('[data-confirm-content]')).to_be_visible(timeout=25000);expect(page.locator('[data-email]')).to_have_text(email);expect(page.locator('[data-order-number]')).not_to_be_empty();number=page.locator('[data-order-number]').inner_text();assert direct('GET',ORD+'/'+number,200)['total']==37980;screen('confirmacion_correo','[data-email]');screen('confirmacion_pago','[data-pay]');menu('confirmacion')
        step='pago';page.locator('[data-pay]').click();expect(page.locator('[data-payment]')).to_contain_text('pendiente',timeout=25000);screen('pago_estado','[data-payment]')
        step='historial';page.goto(UI+'/historial.html');expect(page.locator('#history-list')).to_contain_text(number,timeout=20000);screen('historial','#history-list article');card=page.locator('#history-list article').filter(has_text=number);screen('historial_cancelar','#history-list article button');page.once('dialog',lambda d:d.accept());card.get_by_role('button',name='Cancelar pedido').click();expect(page.locator('#history-list article').filter(has_text=number)).to_contain_text('cancelado',timeout=25000);assert direct('GET',PROD,200)['stock']==20
        step='logout';logout();screen('sesion_cerrada','#login-form')
        for role,creds,modules in [('admin',admin,['Productos','Pedidos','Clientes','Pagos simulados','Analítica']),('employee',employee,['Pedidos'])]:
            step='panel '+role;login(*creds);page.goto(UI+'/administracion.html');expect(page.locator('#admin-access')).to_contain_text('Sesión autorizada: '+role,timeout=20000);expect(page.locator('#admin-nav button')).to_have_count(len(modules));expect(page.locator('#admin-status')).to_have_text(re.compile(r'\d+ registros\..*'),timeout=25000);menu('panel_'+role)
            for mod in modules:
                step=role+' '+mod;page.get_by_role('button',name=mod,exact=True).click();expect(page.locator('#admin-title')).to_have_text(mod);expect(page.locator('#admin-status')).not_to_have_text('Cargando…',timeout=25000);expect(page.locator('#admin-status')).to_have_text(re.compile(r'.*HTTP 200.*' if mod=='Analítica' else r'\d+ registros\..*'),timeout=25000);screen('panel_'+role+'_'+mod.replace(' ','_'),'#admin-nav');screen('lista_'+role+'_'+mod.replace(' ','_'),'#admin-list')
            logout()
        report['estado']='aprobada (preliminar, revisar evidencia)'
    except Exception as e:
        report['observado']=step+': '+type(e).__name__
        # No guardar excepciones completas: pueden contener valores de formularios.
        msg=str(e).lower()
        report['diagnostico']=('selector ambiguo (strict mode)' if 'strict mode violation' in msg else 'tiempo de espera agotado' if 'timeout' in msg or 'timed out' in msg else 'aserción no satisfecha' if isinstance(e,AssertionError) else 'error de ejecución; consultar captura y última medición')
        if report['medidas'] and not report['medidas'][-1]['sin_desborde']:
            report['diagnostico']='desbordamiento horizontal medido'
        elif report['medidas'] and not report['medidas'][-1]['control_dentro']:
            report['diagnostico']='control fuera del ancho disponible'
        try:page.screenshot(path=folder/'error.png',mask=[page.locator('input[type=password]')])
        except Exception:pass
    finally:
        try:
            if token:
                for o in direct('GET',ORD,200):
                    if o['estado'] in ('recibido','preparando'):direct('PATCH',ORD+'/'+o['numero_pedido'],200,{'estado':'cancelado'})
            assert direct('GET',PROD,200)['stock']==20;report['restauracion']='stock 20; datos ficticios conservados'
        except Exception:report['restauracion']='FALLÓ; revisar stock y pedidos';report['estado']='fallida'
        ctx.close();dump(folder/'registro.json',report);print(folder.name,report['estado'],report.get('observado',''),report['restauracion'],flush=True)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--viewport',choices=['ambos','escritorio','movil'],default='ambos');a=p.parse_args()
    if input('¿Entorno ficticio flor-vida-u3-test? Se crearán pedidos, pagos ficticios y cuentas [si/no]: ').lower().strip() not in ('si','sí'):raise SystemExit('Cancelado')
    executor=input('Integrante: ').strip();assert executor
    admin=(input('Correo admin ficticio: ').strip(),getpass.getpass('Contraseña admin: '));employee=(input('Correo employee ficticio: ').strip(),getpass.getpass('Contraseña employee: '))
    baseline=control.rc.read(control.rc.BASE);assert control.verify()==baseline['estado'] and control.rc.hashes()==baseline['codigo_sha256'],'Línea base RC2 distinta'
    DEST.mkdir(parents=True,exist_ok=True);reports=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch()
        for w,h in {'ambos':[(390,844),(1440,900)],'escritorio':[(1440,900)],'movil':[(390,844)]}[a.viewport]:
            r=run(b,w,h,executor,admin,employee);reports.append(r)
            if r['restauracion'].startswith('FALLÓ'):break
        b.close()
    assert control.verify()==baseline['estado'] and control.rc.hashes()==baseline['codigo_sha256'],'Línea base RC2 distinta al final'
    print('Línea base RC2 coincide; instrumento responsivo revisión '+REVISION,flush=True)
    if not all(r['estado'].startswith('aprobada') for r in reports):raise SystemExit(1)
