"""P22–P28 and P20, local fictional data only. Real browser + independent API checks.
Run after creating admin account with private admin_cli. No credentials saved.
"""
import argparse, json, secrets, subprocess, time
from datetime import datetime, timedelta
from getpass import getpass
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]; API='http://127.0.0.1:8000'; UI='http://127.0.0.1:8080'
COMPOSE=['docker','compose','-p','flor-vida-u3-test']; PROD='/api/inventory/products'; ORD='/api/orders/orders'; PAY='/api/payments/payments'; CLI='/api/clients/clients'; SUMMARY='/api/analytics/analytics/summary'; TOP='/api/analytics/analytics/products/top?limit=20'
CA={'P20':'CA13', **{f'P{n}':f'CA{c:02}' for n,c in [(22,8),(23,9),(24,10),(25,11),(26,11),(27,12),(28,12)]}}
EXPECTED={'P20':'Panel restringido; POST producto y PATCH pago 403, sin efectos','P22':'CRUD 201/200/200 y 404 público tras desactivar','P23':'Transiciones válidas persistentes, salto inválido 409','P24':'Cliente desactivado, sin hash, nuevo login y JWT previo 401','P25':'Aprobación única; 409 repetición; un evento','P26':'Rechazo persistente sin evento de aprobación','P27':'Recuperación de consumidor: +1 pedido, +1 pago, +37980, +2 Aurora','P28':'Analytics 502 visible y recuperación 200'}
KEYS=set('id numero_pedido estado total monto moneda stock precio quantity product_id subtotal items role activo nombre categoria pedidos_creados importe_pedidos_clp pagos_aprobados ingresos_simulados_clp unidades importe_pedido_clp event_id event_type count'.split())
def clean(x):
    if isinstance(x,list):return [clean(v) for v in x]
    if isinstance(x,dict):return {k:clean(v) for k,v in x.items() if k in KEYS}
    return x

def run(browser,case,viewport,executor,email,pw):
    from validar_compra_i3 import folder_new
    folder=folder_new(); ctx=browser.new_context(viewport=viewport); page=ctx.new_page()
    rec=dict(RUN=folder.name,prueba=case,criterio=CA[case],version='U3-RC2',revision_prueba='1.4',fecha_hora=datetime.now().astimezone().isoformat(),ejecutor=executor,navegador=f'Chromium {browser.version}',viewport=viewport,emulacion=viewport['width']==390,entorno='Docker local flor-vida-u3-test',rol='admin y cliente ficticio',esperado=EXPECTED[case],estado='bloqueada',observado='',correlaciones=[],limitacion='Preparación mediante API; acciones administrativas desde UI, controles negativos directos; datos ficticios retenidos; revisión humana pendiente.')
    token=None; client=None; client_mail=None; client_password=None; order=None; product=None; stopped=None; step='login admin'; started=False
    def dump(label,obj): (folder/(label+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    def check(r,label,code):
        data=r.json(); trace=r.headers.get('x-request-id'); dump(label,{'status':r.status,'trace':trace,'body':clean(data),'hash_expuesto':has_hash(data)})
        if trace:rec['correlaciones'].append(trace)
        assert r.status==code,f'{label}: HTTP {r.status} != {code}'
        return data
    def has_hash(d):
        if isinstance(d,dict):return 'password_hash' in d or any(has_hash(v) for v in d.values())
        if isinstance(d,list):return any(has_hash(v) for v in d)
        return False
    def direct(method,path,label,code=200,body=None,t=None,public=False):
        auth=t or token; kw={'headers':{'Authorization':'Bearer '+auth} if auth and not public else {}}
        if body is not None:kw['data']=body
        return check(ctx.request.fetch(API+path,method=method,**kw),label,code)
    def ui(path,method,action,label,code=200):
        with page.expect_response(lambda r:r.url==API+path and r.request.method==method,timeout=25000) as e:action()
        return check(e.value,label,code)
    def screen(label): page.screenshot(path=folder/(label+'.png'),full_page=True,mask=[page.locator('input[type=password]')])
    def login(mail,password):
        page.goto(UI+'/mi-cuenta.html');
        # During profile hydration the logout button is temporarily disabled.
        # Wait for either an anonymous login form or a usable logout control.
        page.wait_for_function("""() => {
            const card=document.querySelector('#login-card'), out=document.querySelector('#logout-button');
            return (card && !card.hidden && card.getClientRects().length>0) ||
                   (out && !out.disabled && out.getClientRects().length>0);
        }""",timeout=25000)
        if not page.locator('#login-card').is_visible():
            expect(page.locator('#logout-button')).to_be_enabled(timeout=20000)
            page.locator('#logout-button').click()
        expect(page.locator('#login-card')).to_be_visible(timeout=20000)
        page.locator('#login-form [name=email]').fill(mail);page.locator('#login-form [name=password]').fill(password)
        d=ui('/auth/login','POST',lambda:page.locator('#login-form button').click(),'login_'+str(len(rec['correlaciones'])))
        expect(page.locator('#profile-form')).to_be_visible(timeout=20000);return d['access_token']
    def select(name):
        page.get_by_role('button',name=name,exact=True).click();expect(page.locator('#admin-title')).to_have_text(name);expect(page.locator('#admin-status')).not_to_have_text('Cargando…',timeout=25000)
        # Record status/HTTP without storing credentials or full page content.
        status=page.locator('#admin-status').inner_text()
        dump('vista_'+str(len(list(folder.glob('vista_*.json')))),{'modulo':name,'estado_ui':status})
    def open_detail(id):
        page.locator('#admin-id').fill(id);page.locator('#admin-lookup button').click();expect(page.locator('#admin-detail article')).to_contain_text(id,timeout=20000)
        return page.locator('#admin-detail article')
    def click_action(card,label,path,method,out):
        page.once('dialog',lambda d:d.accept()); d=ui(path,method,lambda:card.get_by_role('button',name=label,exact=True).click(),out);expect(page.locator('#admin-status')).to_contain_text('operación confirmada',timeout=20000);return d
    def new_client():
        mail=f'u3i4-{uuid4().hex}@example.org'; password=secrets.token_urlsafe(24)
        d=direct('POST','/auth/register','fixture_cliente',201,{'nombre':'Cliente Ficticio I4','email':mail,'password':password,'telefono':'+56912345678'},public=True)
        c=direct('POST','/auth/login','fixture_login',200,{'email':mail,'password':password},public=True)['access_token']
        return d['id'],mail,password,c
    def new_product():
        id='ramo-prueba-u3-'+uuid4().hex[:10];body={'id':id,'nombre':'Ramo prueba U3','categoria':'ramos','descripcion':'Producto ficticio para validación','precio':1000,'stock':3};return id,body
    def fixture_order(pid,qty=1):
        nonlocal client,order,client_mail,client_password
        _,mail,client_password,client=new_client();client_mail=mail;o=direct('POST',ORD,'fixture_pedido',201,{'nombre':'Cliente Ficticio I4','email':mail,'telefono':'+56912345678','items':[{'product_id':pid,'quantity':qty}],'fecha':(datetime.now()+timedelta(days=1)).date().isoformat(),'direccion':'Calle Ficticia 123','idempotency_key':str(uuid4())},t=client);order=o['numero_pedido'];rec['pedido']=order;return order
    def events(number,label):
        code="import json,sys; from app.common import mongo_db; print(json.dumps(list(mongo_db().events.find({'numero_pedido':sys.argv[1]},{'_id':0,'event_id':1,'event_type':1,'total':1,'items':1}))))"
        r=subprocess.run([*COMPOSE,'exec','-T','analytics','python','-c',code,number],cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf-8',timeout=30)
        data=json.loads(r.stdout);dump(label,data);return data
    def wait_events(number,approved):
        deadline=time.monotonic()+60; i=0
        while time.monotonic()<deadline:
            data=events(number,f'eventos_{i}');i+=1
            kinds=[x['event_type'] for x in data]
            if kinds.count('order.created')==1 and kinds.count('payment.approved')==approved:return data
            time.sleep(2)
        raise AssertionError('eventos esperados no convergen')
    def compose(action,service):subprocess.run([*COMPOSE,action,service],cwd=ROOT,check=True,capture_output=True,timeout=90)
    try:
        token=login(email,pw);assert direct('GET',CLI+'/me','rol_admin')['role']=='admin';page.goto(UI+'/administracion.html');expect(page.locator('#admin-access')).to_contain_text('admin');expect(page.locator('#admin-status')).to_contain_text('registros',timeout=20000);started=True;step=case
        if case=='P22':
            pid,body=new_product();product=pid;f=page.locator('#admin-create form')
            for k,v in body.items():f.locator('[name='+k+']').fill(str(v))
            ui(PROD,'POST',lambda:f.get_by_role('button',name='Crear producto').click(),'crear',201);expect(page.locator('#admin-status')).to_contain_text('Producto creado');assert direct('GET',PROD+'/'+pid,'producto_creado',public=True)['precio']==1000
            c=open_detail(pid);c.locator('[name=precio]').fill('1500');ui(PROD+'/'+pid,'PATCH',lambda:c.get_by_role('button',name='Guardar cambios').click(),'editar');expect(page.locator('#admin-status')).to_contain_text('Producto actualizado');assert direct('GET',PROD+'/'+pid,'producto_editado',public=True)['precio']==1500;screen('producto_editado')
            c=open_detail(pid);click_action(c,'Desactivar producto',PROD+'/'+pid,'DELETE','desactivar');direct('GET',PROD+'/'+pid,'producto_oculto',404,public=True);assert not any(x['id']==pid for x in direct('GET',PROD,'catalogo_independiente',public=True));page.goto(UI+'/catalogo.html');expect(page.locator('[data-pedir="ramo-aurora"]')).to_be_visible(timeout=20000);assert page.locator(f'[data-pedir="{pid}"]').count()==0;screen('catalogo');product=None
        elif case=='P24':
            cid,mail,password,old_token=new_client();select('Clientes');assert not has_hash(direct('GET',CLI,'clientes'));c=open_detail(cid);assert not has_hash(direct('GET',CLI+'/'+cid,'cliente_antes'));screen('cliente_antes');click_action(c,'Desactivar cliente',CLI+'/'+cid,'DELETE','desactivar');assert direct('GET',CLI+'/'+cid,'cliente_despues')['activo'] is False;direct('POST','/auth/login','login_denegado',401,{'email':mail,'password':password},public=True);direct('GET',CLI+'/me','token_previo_revocado',401,t=old_token);screen('cliente_desactivado')
        elif case=='P28':
            step='P28: cargar analítica antes del fallo';select('Analítica');expect(page.locator('#admin-status')).to_contain_text('Datos asincrónicos');screen('antes');step='P28: detener y comprobar HTTP 502';stopped='analytics';compose('stop',stopped);page.locator('#admin-refresh').click();expect(page.locator('#admin-status')).to_contain_text('HTTP 502',timeout=25000);assert page.locator('#admin-list article').count()==0;direct('GET',SUMMARY,'fallo',502);screen('fallo');step='P28: iniciar y comprobar recuperación';compose('start',stopped);stopped=None
            for i in range(30):
                try:
                    if ctx.request.get(API+SUMMARY,headers={'Authorization':'Bearer '+token},timeout=3000).status==200:break
                except Exception:pass
                time.sleep(1)
            page.locator('#admin-refresh').click();expect(page.locator('#admin-status')).to_contain_text('Datos asincrónicos',timeout=25000);direct('GET',SUMMARY,'recuperacion');screen('recuperacion')
        else:
            if case=='P27':
                step='P27: cargar métricas iniciales';select('Analítica');expect(page.locator('#admin-status')).to_contain_text('Datos asincrónicos');before=direct('GET',SUMMARY,'metricas_antes');top0=direct('GET',TOP,'ranking_antes');assert direct('GET',PROD+'/ramo-aurora','stock_antes',public=True)['stock']==20;step='P27: detener consumidor y crear pedido';stopped='analytics_consumer';compose('stop',stopped);number=fixture_order('ramo-aurora',2)
            else:
                pid,b=new_product();product=pid;direct('POST',PROD,'fixture_producto',201,b);number=fixture_order(pid)
            if case=='P23':
                select('Pedidos');c=open_detail(number);click_action(c,'Cambiar a preparando',ORD+'/'+number,'PATCH','preparando');assert direct('GET',ORD+'/'+number,'pedido_preparando')['estado']=='preparando';direct('PATCH',ORD+'/'+number,'salto_rechazado',409,{'estado':'entregado'});assert direct('GET',ORD+'/'+number,'pedido_sin_cambio')['estado']=='preparando'
                for state in ['despachado','entregado']:
                    c=open_detail(number);click_action(c,'Cambiar a '+state,ORD+'/'+number,'PATCH',state);assert direct('GET',ORD+'/'+number,'pedido_'+state)['estado']==state
                open_detail(number);screen('pedido_entregado')
            else:
                p=direct('POST',PAY,'fixture_pago',201,{'numero_pedido':number},t=client);payment=p['id']
                if case=='P20':
                    # Use actual frontend login for customer.
                    step='P20: cambiar sesión de admin a cliente';login(client_mail,client_password);step='P20: verificar panel y permisos HTTP';page.goto(UI+'/administracion.html');expect(page.locator('#admin-access')).to_contain_text('Acceso restringido');expect(page.locator('#admin-panel')).to_be_hidden();screen('panel_denegado');_,b=new_product();direct('POST',PROD,'producto_denegado',403,b,t=client);direct('GET',PROD+'/'+b['id'],'producto_no_creado',404,public=True);direct('PATCH',PAY+'/'+payment,'pago_denegado',403,{'estado':'aprobado'},t=client);assert direct('GET',PAY+'/'+payment,'pago_sin_cambio')['estado']=='pendiente';assert direct('GET',PROD+'/'+pid,'stock_sin_cambio',public=True)['stock']==2
                else:
                    select('Pagos simulados');c=open_detail(payment);state='rechazado' if case=='P26' else 'aprobado';click_action(c,'Rechazar pago' if state=='rechazado' else 'Aprobar pago',PAY+'/'+payment,'PATCH','resolver_pago');q=direct('GET',PAY+'/'+payment,'pago_independiente');assert q['estado']==state and q['monto']==p['monto'];open_detail(payment);screen('pago_resuelto');direct('PATCH',PAY+'/'+payment,'segundo_intento',409,{'estado':'aprobado'});assert direct('GET',PAY+'/'+payment,'pago_final')['estado']==state
                    if case=='P27':
                        step='P27: comprobar cola y recuperación';select('Analítica');screen('consumidor_detenido');assert not events(number,'eventos_detenido');compose('start',stopped);stopped=None;wait_events(number,1);step='P27: comparar métricas y ranking';after=direct('GET',SUMMARY,'metricas_despues');top1=direct('GET',TOP,'ranking_despues');assert all(after[k]-before[k]==v for k,v in {'pedidos_creados':1,'pagos_aprobados':1,'importe_pedidos_clp':37980,'ingresos_simulados_clp':37980}.items());units=lambda rows:next((x['unidades'] for x in rows if x['product_id']=='ramo-aurora'),0);assert units(top1)-units(top0)==2;page.locator('#admin-refresh').click();expect(page.locator('#admin-status')).to_contain_text('Datos asincrónicos');expect(page.locator('#admin-list')).to_contain_text('Pedidos creados');screen('metricas_recuperadas')
                    else:wait_events(number,1 if case=='P25' else 0)
        rec['estado']='aprobada (preliminar, revisar evidencia)';rec['observado']=EXPECTED[case]
    except Exception as e:
        rec['estado']='fallida' if started else 'bloqueada';rec['observado']=f'{step}: {type(e).__name__}; revisar evidencias'
        rec['diagnostico_etapa']=step
        try:screen('error')
        except Exception:pass
    finally:
        try:
            if stopped:compose('start',stopped)
            if order:
                o=direct('GET',ORD+'/'+order,'limpieza_pedido')
                if o['estado'] in ['recibido','preparando']:direct('PATCH',ORD+'/'+order,'limpieza_cancelacion',200,{'estado':'cancelado'})
            if product and token:
                r=ctx.request.delete(API+PROD+'/'+product,headers={'Authorization':'Bearer '+token});check(r,'limpieza_producto',r.status);assert r.status in (200,404)
            if case=='P27' and order:assert direct('GET',PROD+'/ramo-aurora','limpieza_stock',public=True)['stock']==20
            rec['restauracion']='Servicios reiniciados si procede; fixtures desactivados/cancelados cuando permitido; eventos y pagos ficticios conservados; P23 entregado consume solo producto de prueba.'
        except Exception:rec['restauracion']='FALLÓ: revisar entorno antes de repetir';rec['estado']='fallida'
        try:
            raw=subprocess.run([*COMPOSE,'logs','--no-color','--tail=600','gateway','inventory','orders','clients','payments','analytics','analytics_consumer'],cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=30).stdout
            traces=set(rec['correlaciones']); matches=[line for line in raw.splitlines() if any('trace='+t in line for t in traces)];(folder/'trazas.txt').write_text('\n'.join(matches),encoding='utf-8')
        except Exception:rec['limitacion']+='; trazas no recuperadas'
        dump('registro',rec);ctx.close();print(f"{folder.name} {case} {viewport}: {rec['estado']} — {rec['observado']}",flush=True)
    return rec.get('restauracion','').startswith('FALLÓ')

def main():
    p=argparse.ArgumentParser();p.add_argument('--caso',choices=list(CA));p.add_argument('--viewport',choices=['escritorio','movil'],default='escritorio');a=p.parse_args()
    if input('¿Entorno ficticio flor-vida-u3-test? Se crearán registros y se detendrán Analytics/consumidor [si/no]: ').strip().lower()!='si':return
    executor=input('Integrante: ').strip();email=input('Correo de admin ficticio: ').strip();pw=getpass('Contraseña admin (no se guarda): ')
    with sync_playwright() as s:
        b=s.chromium.launch();vp={'width':1440,'height':900} if a.viewport=='escritorio' else {'width':390,'height':844}
        try:
            for c in [a.caso] if a.caso else ['P22','P23','P24','P25','P26','P27','P28','P20']:
                if run(b,c,vp,executor,email,pw):break
        finally:b.close()
if __name__=='__main__':main()
