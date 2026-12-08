"""Complementos RC1, sin modificar aplicación ni RUN originales.
Solo entorno ficticio. Credenciales en memoria, nunca en artefactos.
"""
import argparse, json, secrets, subprocess, time, sys, re
from datetime import datetime, timedelta, timezone
from getpass import getpass
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
import control_rc1 as rc
import control_rc1_p07 as p07
API='http://127.0.0.1:8000'; UI='http://127.0.0.1:8080'
COMPOSE=rc.COMPOSE; PROD='/api/inventory/products'; ORD='/api/orders/orders'; PAY='/api/payments/payments'; CLI='/api/clients/clients'; SUMMARY='/api/analytics/analytics/summary'; TOP='/api/analytics/analytics/products/top?limit=20'
DEST=rc.EVID/'complementos_RC1'
CA={'C09_11':'CA09/CA11','C12':'CA12'}
EXPECTED={'C09_11':'Employee: solo Pedidos, transición a preparando 200, pago ajeno PATCH 403 sin mutación','C12':'Outbox confirmado con consumidor detenido, recuperación con mismos event_id, deltas y logs de transporte'}
def new_folder(case,viewport=None):
    DEST.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    f=DEST/(case+'_'+(str(viewport['width'])+'_' if viewport else '')+stamp);f.mkdir();return f

def baseline():
    control,_=p07.check_original()
    old=rc.read(p07.BASE)['control']
    if control!=old:raise SystemExit('Línea base original o registros modificados; detener.')
    report=rc.read(p07.DEST/'resumen_preliminar.json')
    if not report['linea_base_coincide'] or report['estado']!='Aprobada preliminar':raise SystemExit('P07 no consolidada.')
    return control

def db(service,code,*args):
    return json.loads(rc.cmd([*COMPOSE,'exec','-T',service,'python','-c',code,*args]))

def r08(executor):
    f=new_folder('C08'); rows=[]
    rec={'ID':f.name,'version':'U3-RC1','criterio':'CA08','prueba_complementaria':'C08','ejecutor':executor,'fecha_hora':datetime.now().astimezone().isoformat(),'estado':'fallida','observado':'pendiente','limitacion':'Consulta privada de solo lectura sobre dos fixtures históricos.'}
    try:
        for run in ('RUN158','RUN166'):
            expected=rc.read(rc.EVID/run/'producto_editado.json')['body'];pid=expected['id']
            actual=db('inventory',"import json,sys; from app.common import mongo_db; print(json.dumps(mongo_db().products.find_one({'id':sys.argv[1]},{'_id':0,'id':1,'activo':1,'precio':1,'stock':1})))",pid)
            rows.append({'RUN_origen':run,'esperado':{'id':pid,'activo':False,'precio':expected['precio'],'stock':expected['stock']},'observado':actual})
        rc.dump(f/'productos_persistentes.json',rows)
        assert all(x['esperado']==x['observado'] for x in rows)
        rec['estado']='aprobada (preliminar, revisar evidencia)';rec['observado']='Dos documentos originales conservados con activo=false, precio y stock coincidentes'
    except Exception as e:rec['observado']=type(e).__name__+'; revisar productos_persistentes.json'
    rc.dump(f/'registro.json',rec);print(f.name,rec['estado'],rec['observado']);return rec['estado'].startswith('aprobada')

KEYS=set('id numero_pedido estado total monto moneda stock precio quantity product_id subtotal items role activo nombre categoria pedidos_creados importe_pedidos_clp pagos_aprobados ingresos_simulados_clp unidades importe_pedido_clp event_id event_type count'.split())
def clean(x):
    if isinstance(x,list):return [clean(v) for v in x]
    if isinstance(x,dict):return {k:clean(v) for k,v in x.items() if k in KEYS}
    return x

def run(browser,case,viewport,executor,email,pw,employee_email,employee_pw):
    folder=new_folder(case,viewport); ctx=browser.new_context(viewport=viewport); page=ctx.new_page()
    rec=dict(ID=folder.name,prueba_complementaria=case,criterio=CA[case],version='U3-RC1',revision_prueba='C1.0',fecha_hora=datetime.now().astimezone().isoformat(),ejecutor=executor,navegador=f'Chromium {browser.version}',viewport=viewport,emulacion=viewport['width']==390,entorno='Docker local flor-vida-u3-test',rol='admin, cliente ficticio y employee cuando corresponde',esperado=EXPECTED[case],estado='bloqueada',observado='',correlaciones=[],limitacion='Preparación mediante API; acciones administrativas desde UI, controles negativos directos; datos ficticios retenidos; revisión humana pendiente.')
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
    def screen(label): page.screenshot(path=folder/(label+'.png'),full_page=False,mask=[page.locator('input[type=password]')])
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
    since=datetime.now(timezone.utc).isoformat()
    def outbox(service,collection,number):
        code="import json,sys; from app.common import mongo_db; d=mongo_db()[sys.argv[1]].find_one({'numero_pedido':sys.argv[2]},{'_id':0,'_outbox':1}); o=(d or {}).get('_outbox',{}); e=o.get('event',{}); print(json.dumps({'event_id':e.get('event_id'),'event_type':e.get('event_type'),'numero_pedido':e.get('numero_pedido'),'total':e.get('total'),'sent_at':str(o['sent_at']) if 'sent_at' in o else None}))"
        return db(service,code,collection,number)
    def transport_logs():
        raw=rc.cmd([*COMPOSE,'logs','--no-color','--since',since,'order_producer','payment_producer','analytics_consumer'])
        # Logs existentes son agregados, no contienen ID de evento. Solo extraer mensajes seguros.
        matches=[]
        for line in raw.splitlines():
            m=re.search(r'(Eventos confirmados: [0-9]+|Evento almacenado|Evento duplicado|Consumidor conectado a /queue/flor_orders_events)\s*$',line)
            if m and any(x in line.split('|')[0] for x in ('order_producer','payment_producer','analytics_consumer')):matches.append(line.split('|')[0].strip()+' | '+m.group(0).strip())
        (folder/'transporte.txt').write_text('Ventana desde '+since+'; mensajes agregados sin event_id.\n'+'\n'.join(matches),encoding='utf-8')
        return matches
    try:
        token=login(email,pw);assert direct('GET',CLI+'/me','rol_admin')['role']=='admin';page.goto(UI+'/administracion.html');expect(page.locator('#admin-access')).to_contain_text('admin');expect(page.locator('#admin-status')).to_contain_text('registros',timeout=20000);started=True
        if case=='C09_11':
            step='crear fixture independiente';pid,b=new_product();product=pid;direct('POST',PROD,'fixture_producto',201,b);number=fixture_order(pid)
            payment=direct('POST',PAY,'fixture_pago',201,{'numero_pedido':number},t=client)['id']; before=direct('GET',PAY+'/'+payment,'pago_antes');assert before['estado']=='pendiente'
            step='login employee y menú';employee=login(employee_email,employee_pw);assert direct('GET',CLI+'/me','rol_employee',t=employee)['role']=='employee';page.goto(UI+'/administracion.html');expect(page.locator('#admin-access')).to_contain_text('employee');expect(page.locator('#admin-status')).to_contain_text('registros',timeout=20000);expect(page.locator('#admin-nav button')).to_have_count(1);expect(page.locator('#admin-nav button')).to_have_text('Pedidos');screen('menu_employee')
            step='consulta y transición UI employee';assert direct('GET',ORD+'/'+number,'pedido_employee',t=employee)['estado']=='recibido';c=open_detail(number);click_action(c,'Cambiar a preparando',ORD+'/'+number,'PATCH','preparando_employee');assert direct('GET',ORD+'/'+number,'pedido_independiente')['estado']=='preparando';open_detail(number);screen('pedido_employee_preparando')
            step='denegación pago employee';direct('PATCH',PAY+'/'+payment,'pago_employee_denegado',403,{'estado':'aprobado'},t=employee);after=direct('GET',PAY+'/'+payment,'pago_despues');assert clean(before)==clean(after) and after['estado']=='pendiente'
        else:
            step='métricas antes y detener consumidor';select('Analítica');expect(page.locator('#admin-status')).to_contain_text('Datos asincrónicos');before=direct('GET',SUMMARY,'metricas_antes');top0=direct('GET',TOP,'ranking_antes');assert direct('GET',PROD+'/ramo-aurora','stock_antes',public=True)['stock']==20;stopped='analytics_consumer';compose('stop',stopped);number=fixture_order('ramo-aurora',2)
            step='aprobar pago como admin';p=direct('POST',PAY,'fixture_pago',201,{'numero_pedido':number},t=client);payment=p['id'];select('Pagos simulados');c=open_detail(payment);click_action(c,'Aprobar pago',PAY+'/'+payment,'PATCH','resolver_pago');assert direct('GET',PAY+'/'+payment,'pago_independiente')['estado']=='aprobado'
            step='confirmación outbox y ausencia de eventos en Analytics';deadline=time.monotonic()+75
            while True:
                sent=[outbox('orders','orders',number),outbox('payments','payments',number)]
                if all(x['sent_at'] and x['event_id'] for x in sent):break
                if time.monotonic()>deadline:raise AssertionError('outbox no confirmado')
                time.sleep(2)
            dump('outbox_confirmado',sent);assert {x['event_type'] for x in sent}=={'order.created','payment.approved'} and all(x['numero_pedido']==number and x['total']==37980 for x in sent);assert not events(number,'eventos_detenido');compose('start',stopped);stopped=None
            step='recuperación e igualdad de eventos';stored=wait_events(number,1);assert len(stored)==2 and {x['event_id'] for x in stored}=={x['event_id'] for x in sent};dump('eventos_correlacionados',stored)
            after=direct('GET',SUMMARY,'metricas_despues');top1=direct('GET',TOP,'ranking_despues');assert all(after[k]-before[k]==v for k,v in {'pedidos_creados':1,'pagos_aprobados':1,'importe_pedidos_clp':37980,'ingresos_simulados_clp':37980}.items());units=lambda rows:next((x['unidades'] for x in rows if x['product_id']=='ramo-aurora'),0);assert units(top1)-units(top0)==2
            select('Analítica');expect(page.locator('#admin-status')).to_contain_text('Datos asincrónicos');screen('metricas_recuperadas');step='logs agregados de transporte';logs=transport_logs();assert all(any(service in line and msg in line for line in logs) for service,msg in [('order_producer','Eventos confirmados:'),('payment_producer','Eventos confirmados:'),('analytics_consumer','Evento almacenado')])
        rec['estado']='aprobada (preliminar, revisar evidencia)';rec['observado']=EXPECTED[case]
    except Exception as e:
        rec['estado']='fallida' if started else 'bloqueada';rec['observado']=step+': '+type(e).__name__;rec['diagnostico_etapa']=step
        try:screen('error')
        except Exception:pass
    finally:
        try:
            if stopped:compose('start',stopped)
            if order:
                o=direct('GET',ORD+'/'+order,'limpieza_pedido')
                if o['estado'] in ['recibido','preparando']:direct('PATCH',ORD+'/'+order,'limpieza_cancelacion',200,{'estado':'cancelado'})
            if product and token:
                assert direct('GET',PROD+'/'+product,'limpieza_stock_fixture',public=True)['stock']==3
                direct('DELETE',PROD+'/'+product,'limpieza_producto');direct('GET',PROD+'/'+product,'limpieza_oculto',404,public=True)
            if case=='C12' and order:assert direct('GET',PROD+'/ramo-aurora','limpieza_stock',public=True)['stock']==20
            rec['restauracion']='Stock restaurado; fixtures desactivados/cancelados; registros y eventos ficticios conservados.'
        except Exception:rec['restauracion']='FALLÓ: revisar entorno';rec['estado']='fallida'
        if case=='C12' and not (folder/'transporte.txt').exists():
            try:transport_logs()
            except Exception:pass
        dump('registro',rec);ctx.close();print(f"{folder.name}: {rec['estado']} — {rec['observado']}",flush=True)
    return rec['estado'].startswith('aprobada')

def main():
    p=argparse.ArgumentParser();p.add_argument('--caso',choices=['C08','C09_11','C12','todos'],default='todos');p.add_argument('--viewport',choices=['escritorio','movil','ambos'],default='ambos');a=p.parse_args()
    if input('¿Entorno ficticio flor-vida-u3-test? Se crearán/cancelarán fixtures y se detendrá consumidor si corresponde [si/no]: ').strip().lower()!='si':return
    executor=input('Integrante: ').strip();start=baseline();DEST.mkdir(parents=True,exist_ok=True);batch=new_folder('control');rc.dump(batch/'inicio.json',{'control':start,'fecha':datetime.now().astimezone().isoformat(),'instrumento_sha256':p07.fingerprint(Path(__file__))})
    ok=True
    if a.caso in ('todos','C08'):ok=r08(executor)
    if ok and a.caso!='C08':
        email=input('Correo admin ficticio: ').strip();pw=getpass('Contraseña admin: ');ee=ep=None
        if a.caso in ('todos','C09_11'):ee=input('Correo employee ficticio: ').strip();ep=getpass('Contraseña employee: ')
        with sync_playwright() as s:
            b=s.chromium.launch()
            try:
                for case in (['C09_11','C12'] if a.caso=='todos' else [a.caso]):
                    for vp in ([{'width':1440,'height':900},{'width':390,'height':844}] if a.viewport=='ambos' else [{'width':1440,'height':900} if a.viewport=='escritorio' else {'width':390,'height':844}]):
                        ok=run(b,case,vp,executor,email,pw,ee,ep)
                        if not ok:break
                    if not ok:break
            finally:b.close()
    end=baseline();rc.dump(batch/'fin.json',{'linea_base_coincide':start==end,'aprobacion_automatizada':ok,'fecha':datetime.now().astimezone().isoformat(),'nota':'No recalifica ni agrega casos al protocolo original; revisión humana pendiente.'});print('Control de línea base:',start==end,'; complemento preliminar:',ok)
    if not ok:raise SystemExit(1)
if __name__=='__main__':main()
