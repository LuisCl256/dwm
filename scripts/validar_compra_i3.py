"""Real local Docker, UI actions and authorized independent controls. No tokens/passwords in evidence.
Each case uses a fresh fictional account and restores Aurora stock by cancellation; records remain.
"""
import argparse, json, re, secrets, subprocess, time
from pathlib import Path
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit, parse_qs
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]; EVID=ROOT/'evidencias'
API='http://127.0.0.1:8000'; UI='http://127.0.0.1:8080'
ORD='/api/orders/orders'; PAY='/api/payments/payments'; PROD='/api/inventory/products/ramo-aurora'
COMPOSE=['docker','compose','-p','flor-vida-u3-test']
CA={**{f'P{i:02}':'CA04' for i in range(4,8)},'P08':'CA05','P09':'CA05','P10':'CA06','P11':'CA06','P12':'CA06','P19':'CA13','P21':'CA07'}
EXPECTED=dict(P04='201, total 37980, stock 18, número real y persistencia',P05='409, sin pedido ni cambio de stock',P06='mismo ID y una sola reserva al repetir clave/cuerpo',P07='Teléfono, fecha y cantidad inválidos: UI y HTTP 422 sin mutación',P08='201, pago pendiente por 37980, persiste',P09='409 duplicado, un único pago',P10='GraphQL agrega pedido y pago, coincide con REST',P11='fallo visible sin resumen; recuperación',P12='11 alias rechazados',P19='cliente B no accede ni modifica pedido/pago de A',P21='historial y cancelación propia; stock restaurado una vez')
TEST_REVISION='1.5'
CA.update(P30='CA14', P31='CA14', P32='CA13')
EXPECTED.update(P30='Login y pedido reales; recuperación autorizada, 403 sin permiso, 401 identidad inválida o ausente', P31='Trazas Gateway/Auth/Orders/Inventory con un mismo ID, pedido y stock persistentes, URL y artefactos saneados', P32='Sesión conservada desde Mi cuenta hasta confirmación y regreso; recarga y logout')
QUERY='query Resumen($n:String!){orderOverview(orderNumber:$n){order{numeroPedido estado total} payment{id estado monto moneda}}}'
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
def folder_new():
    EVID.mkdir(exist_ok=True); n=1
    while (EVID/f'RUN{n:03d}').exists():n+=1
    p=EVID/f'RUN{n:03d}';p.mkdir();return p

def run(browser,viewport,case,executor):
    folder=folder_new();ctx=browser.new_context(viewport=viewport);page=ctx.new_page()
    rec=dict(RUN=folder.name,prueba=case,criterio=CA[case],version='U3-RC2',revision_prueba=TEST_REVISION,fecha_hora=datetime.now().astimezone().isoformat(),ejecutor=executor,navegador=f'Chromium {browser.version}',viewport=viewport,emulacion=viewport['width']==390,entorno='Docker local flor-vida-u3-test',rol='cliente ficticio',esperado=EXPECTED[case],estado='bloqueada',observado='',correlaciones=[],limitacion='Restauración lógica de stock; registros ficticios conservados. Revisión humana pendiente.')
    since=datetime.now(timezone.utc).isoformat(); token=None;number=None;before=None;step='precondiciones';started=False; stopped=False
    def record_response(status,trace,data,label,code=None):
        # Only record safe fields, not raw headers, requests or error messages. Fictional IDs are retained.
        keys={'id','numero_pedido','numeroPedido','estado','total','monto','moneda','stock','precio','quantity','product_id','subtotal','items','data','orderOverview','order','payment','role'}
        def safe(x):
            if isinstance(x,list):return [safe(v) for v in x]
            if isinstance(x,dict):return {k:safe(v) for k,v in x.items() if k in keys}|({'errors_count':len(x['errors'])} if isinstance(x.get('errors'),list) else {})
            return x
        dump(folder/f'{label}.json',dict(status=status,trace=trace,body=safe(data)))
        if trace:rec['correlaciones'].append(trace)
        if code is not None:assert status==code,f'{label}: {status} != {code}'
        return data
    def capture(r,label,code=None):
        return record_response(r.status,r.headers.get('x-request-id'),r.json(),label,code)
    def direct(method,path,label,code=None,body=None,as_token=None,public=False):
        t=as_token if as_token is not None else token
        kw={'headers':{'Authorization':'Bearer '+t} if t and not public else {}}
        if body is not None:kw['data']=body
        return capture(ctx.request.fetch(API+path,method=method,**kw),label,code)
    def ui(path,method,action,label,code):
        with page.expect_response(lambda r:r.url==API+path and r.request.method==method,timeout=30000) as e:action()
        return capture(e.value,label,code),e.value.request.post_data_json if method=='POST' else None
    def screen(label):page.screenshot(path=folder/f'{label}.png',full_page=True,mask=[page.locator('input[type=password]')])
    def account(label):
        email=f'u3i3-{uuid4().hex}@example.org';pw=secrets.token_urlsafe(24)
        direct('POST','/auth/register',label+'_registro',201,{'nombre':'Cliente Ficticio','email':email,'password':pw,'telefono':'+56912345678'},public=True)
        page.goto(UI+'/mi-cuenta.html');page.locator('#login-form [name=email]').fill(email);page.locator('#login-form [name=password]').fill(pw)
        result,_=ui('/auth/login','POST',lambda:page.locator('#login-form button').click(),label+'_login',200)
        expect(page.locator('#profile-form')).to_be_visible(timeout=20000);return result['access_token']
    def stock(label):return direct('GET',PROD,label,200,public=True)['stock']
    def reservation(number,label,state):
        # Read-only verification in the local Inventory container with its own DB identity.
        code="import json,sys; from app.common import mongo_db; r=mongo_db().reservations.find_one({'_id':sys.argv[1]}); print(json.dumps({'count':mongo_db().reservations.count_documents({'_id':sys.argv[1]}),'state':r.get('state') if r else None,'items':r.get('items') if r else []}))"
        raw=subprocess.run([*COMPOSE,'exec','-T','inventory','python','-c',code,number],cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf-8',timeout=30).stdout
        data=json.loads(raw);dump(folder/f'{label}.json',data);assert data['count']==1 and data['state']==state and data['items']==[{'product_id':'ramo-aurora','quantity':2}]
    def form(qty=2):
        page.goto(UI+'/catalogo.html');page.locator('[data-pedir="ramo-aurora"]').click();expect(page.locator('#tipoArreglo')).to_have_value('ramo-aurora',timeout=20000)
        expect(page.locator('#form-pedido [type=submit]')).to_be_enabled(timeout=20000)
        page.locator('#cantidad').fill(str(qty));page.locator('#fechaEntrega').fill((datetime.now()+timedelta(days=1)).date().isoformat());page.locator('#direccion').fill('Calle Ficticia 123');page.locator('#terminos').check()
    def create(qty=2,code=201):
        nonlocal step
        step='pedido: formulario';form(qty)
        step='pedido: captura POST antes de navegar'
        # Native browser fetch remains unchanged on the wire. Clone the response and
        # acknowledge the test binding BEFORE returning it to the application, which
        # may navigate immediately. No Authorization headers are collected.
        captured=[]
        def receive(_source,payload):
            if captured:return
            data=payload['data'];status=payload['status'];trace=payload.get('trace')
            record_response(status,trace,data,'pedido_post')
            captured.append((status,data,payload['body']))
        page.expose_binding('__flor_test_order_capture',receive)
        page.evaluate('''target => {
            const original=window.fetch;
            window.fetch=async function(input,init){
                const response=await original.apply(this,arguments);
                const url=new URL(typeof input==='string'?input:input.url,location.href).href;
                if(url===target && (init?.method||'GET').toUpperCase()==='POST'){
                    try {
                        const data=await response.clone().json();
                        await window.__flor_test_order_capture({status:response.status,
                            trace:response.headers.get('x-request-id'),data,
                            body:JSON.parse(init.body)});
                    } catch (_) { /* Preserve the application's native response. */ }
                }
                return response;
            };
        }''',API+ORD)
        page.locator('#form-pedido [type=submit]').click()
        deadline=time.monotonic()+30
        while not captured and time.monotonic()<deadline:page.wait_for_timeout(50)
        assert captured,'POST no capturado antes de navegar'
        status,data,body=captured[0]
        assert status==code,f'pedido_post: {status} != {code}'
        if code==201:
            step='pedido: navegación automática'
            page.wait_for_url(UI+'/confirmacion.html?pedido='+data['numero_pedido'],timeout=25000)
        return data,body
    def confirm(n):
        page.goto(UI+'/confirmacion.html?pedido='+n);expect(page.locator('[data-order-number]')).to_have_text(n,timeout=25000);expect(page.locator('[data-confirm-content]')).to_be_visible()
    def payment():
        p,_=ui(PAY,'POST',lambda:page.locator('[data-pay]').click(),'pago_post',201);expect(page.locator('[data-payment]')).to_contain_text('pendiente',timeout=25000);return p
    try:
        before=stock('stock_inicial');assert before==20,'Fixture requiere Aurora stock 20; no modifica datos automáticamente'
        token=account('A');started=True;step='pedido'
        if case=='P05':
            create(21,409);expect(page.locator('[data-form-status]')).to_contain_text('Stock insuficiente');assert stock('stock_posterior')==20 and not direct('GET',ORD,'pedidos',200);screen('rechazo')
        elif case=='P07':
            form()
            tomorrow=(datetime.now()+timedelta(days=1)).date().isoformat();yesterday=(datetime.now()-timedelta(days=1)).date().isoformat()
            data={'nombre':'Cliente Ficticio','email':'fixture@example.org','telefono':'+56912345678','items':[{'product_id':'ramo-aurora','quantity':2}],'fecha':tomorrow,'direccion':'Calle Ficticia 123'}
            for label,field,value,valid,bad in [
                ('telefono','telefono','123','+56912345678',{**data,'telefono':'123'}),
                ('fecha','fechaEntrega',yesterday,tomorrow,{**data,'fecha':yesterday}),
                ('cantidad','cantidad','0','2',{**data,'items':[{'product_id':'ramo-aurora','quantity':0}]})]:
                step='P07: UI '+label
                element=page.locator('#'+field);element.fill(value)
                page.locator('#form-pedido [type=submit]').click()
                expect(element.locator('..')).to_have_class(re.compile(r'\bhas-error\b'),timeout=15000)
                expect(element.locator('..').locator('.error-msg')).to_be_visible();screen('validacion_'+label)
                assert not direct('GET',ORD,'pedidos_ui_'+label,200) and stock('stock_ui_'+label)==20
                element.fill(valid);element.blur()
                expect(element.locator('..')).not_to_have_class(re.compile(r'\bhas-error\b'))
                step='P07: HTTP '+label;direct('POST',ORD,'invalido_'+label,422,bad)
                assert not direct('GET',ORD,'pedidos_'+label,200) and stock('stock_'+label)==20
            assert stock('stock_posterior')==20 and not direct('GET',ORD,'pedidos',200)
        else:
            o,body=create();number=o['numero_pedido'];rec['pedido']=number;step='pedido: importe, estado y stock';assert o['total']==37980 and o['estado']=='recibido' and stock('stock_reservado')==18
            step='pedido: reserva independiente';reservation(number,'reserva_independiente','reserved');step='pedido: resumen tras navegación';expect(page.locator('[data-order-number]')).to_have_text(number,timeout=25000);expect(page.locator('[data-confirm-content]')).to_be_visible();step='pedido: persistencia tras recarga';page.reload();expect(page.locator('[data-order-number]')).to_have_text(number,timeout=25000);assert 'nombre=' not in page.url and 'email=' not in page.url and 'direccion=' not in page.url
            step='pedido: consulta independiente';assert direct('GET',ORD+'/'+number,'pedido_independiente',200)['total']==37980;screen('pedido')
            if case=='P30':
                step='secretos: controles de identidad'
                raw=subprocess.run([*COMPOSE,'exec','-T','inventory','python','-m','app.secret_probe'],cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf-8',timeout=30).stdout
                probe=json.loads(raw);dump(folder/'control_secretos.json',probe)
                assert probe=={k:{'status':v,'value_present':k=='own'} for k,v in {'own':200,'forbidden':403,'spoofed':401,'anonymous':401,'unknown':403}.items()}
                raw=subprocess.run([*COMPOSE,'logs','--no-color','--since',since,'secret_manager'],cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=30).stdout
                rows=[m.group(0) for line in raw.splitlines() if (m:=re.search(r'secret_audit identity=[a-z_]+ name=[a-zA-Z0-9_.-]+ result=\d{3}',line))]
                (folder/'auditoria_secretos.txt').write_text('\n'.join(rows),encoding='utf-8')
                assert any('identity=gateway name=service_token result=200' in l for l in rows)
                assert any('identity=inventory name=jwt_private.pem result=403' in l for l in rows)
                assert any('identity=inventory name=mongo-inventory-password result=200' in l for l in rows)
                assert any('identity=gateway name=jwt_private.pem result=401' in l for l in rows)
            elif case=='P31':
                step='trazabilidad de pedido'
                post=json.loads((folder/'pedido_post.json').read_text(encoding='utf-8')); trace=post['trace'];assert trace
                raw=subprocess.run([*COMPOSE,'logs','--no-color','--since',since,'gateway','auth','orders','inventory'],cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=30).stdout
                lines=[l for l in raw.splitlines() if 'trace='+trace in l]
                (folder/'traza_pedido.txt').write_text('\n'.join(lines),encoding='utf-8')
                assert all(any(service+'-1' in l for l in lines) for service in ['gateway','auth','orders','inventory'])
                assert any('orders persisted pedido='+number in l for l in lines) and any('inventory reserved pedido='+number in l for l in lines)
                assert parse_qs(urlsplit(page.url).query)=={'pedido':[number]}
                forbidden=('access_token','password_hash','authorization','x-internal-secret','jwt_private.pem','bearer ')
                assert all(not any(k in f.read_text(encoding='utf-8').lower() for k in forbidden) for f in list(folder.glob('*.json'))+[folder/'traza_pedido.txt'])
                dump(folder/'control_trazabilidad.json',{'trace':trace,'pedido':number,'url_solo_identificador':True,'campos_sensibles_en_archivos_json_y_traza':False})
            elif case=='P32':
                step='sesión: volver desde confirmación'
                assert page.evaluate("Boolean(window.FlorSession.read())")
                page.goto(UI+'/mi-cuenta.html');expect(page.locator('#profile-form')).to_be_visible(timeout=20000);page.reload();expect(page.locator('#profile-form')).to_be_visible(timeout=20000)
                me=direct('GET','/api/clients/clients/me','perfil_retorno',200);assert me['role']=='client'
                assert page.evaluate("Boolean(window.FlorSession.read())") and not urlsplit(page.url).query
                screen('perfil_retorno');page.locator('#logout-button').click();expect(page.locator('#login-form')).to_be_visible();assert not page.evaluate("Boolean(window.FlorSession.read())");screen('logout')
                dump(folder/'control_sesion.json',{'perfil_rol':'client','sesion_conservada':True,'logout_local':True,'token_exportado':False})
            elif case=='P06':
                step='reintento';again=direct('POST',ORD,'replay',201,body);assert again['numero_pedido']==number and stock('stock_replay')==18 and len(direct('GET',ORD,'pedidos',200))==1;reservation(number,'reserva_replay','reserved')
            elif case=='P21':
                step='historial';page.goto(UI+'/historial.html');expect(page.locator('#history-list')).to_contain_text(number);page.once('dialog',lambda d:d.accept());ui(ORD+'/'+number,'PATCH',lambda:page.get_by_role('button',name='Cancelar pedido').click(),'cancelacion',200);expect(page.locator('#history-list')).to_contain_text('cancelado');page.reload();expect(page.locator('#history-list')).to_contain_text('cancelado');direct('PATCH',ORD+'/'+number,'cancelacion_repetida',409,{'estado':'cancelado'});assert stock('stock_restaurado')==20;reservation(number,'reserva_liberada','released');screen('historial')
            elif case in {'P08','P09','P10','P11','P12','P19'}:
                step='pago';p=payment();assert p['monto']==37980 and p['estado']=='pendiente' and p['moneda']=='CLP';confirm(number);assert direct('GET',PAY+'/by-order/'+number,'pago_independiente',200)['id']==p['id'];screen('pago')
                if case=='P09':
                    direct('POST',PAY,'duplicado',409,{'numero_pedido':number});assert len([x for x in direct('GET',PAY,'pagos',200) if x['numero_pedido']==number])==1
                if case in {'P10','P12'}:
                    step='graphql';g,_=ui('/graphql','POST',lambda:page.locator('[data-retry-order]').click(),'graphql_ui',200);assert not g.get('errors') and g['data']['orderOverview']['order']['total']==37980 and g['data']['orderOverview']['payment']['id']==p['id']
                    if case=='P12':
                        over=direct('POST','/graphql','limite',None,{'query':'{ '+' '.join(f'a{i}: products {{ id }}' for i in range(11))+' }'});assert over.get('errors') and not over.get('data')
                if case=='P11':
                    step='fallo controlado';stopped=True;subprocess.run([*COMPOSE,'stop','payments'],cwd=ROOT,check=True,timeout=90,capture_output=True);ui('/graphql','POST',lambda:page.reload(),'graphql_fallo',200);expect(page.locator('[data-order-status]')).to_contain_text('No se pudo completar',timeout=30000);expect(page.locator('[data-confirm-content]')).to_be_hidden();screen('fallo');subprocess.run([*COMPOSE,'start','payments'],cwd=ROOT,check=True,timeout=90,capture_output=True);stopped=False
                    for i in range(25):
                        try:
                            if ctx.request.get(API+PAY+'/by-order/'+number,headers={'Authorization':'Bearer '+token},timeout=3000).status==200:break
                        except Exception:pass
                        time.sleep(1)
                    page.locator('[data-retry-order]').click();expect(page.locator('[data-payment]')).to_contain_text('pendiente',timeout=30000);screen('recuperacion')
                if case=='P19':
                    step='aislamiento';page.goto(UI+'/mi-cuenta.html');page.locator('#logout-button').click();b=account('B');page.goto(UI+'/confirmacion.html?pedido='+number);expect(page.locator('[data-order-status]')).to_contain_text('No se pudo completar',timeout=25000);expect(page.locator('[data-confirm-content]')).to_be_hidden();screen('rechazo_ajeno');direct('GET',ORD+'/'+number,'ajeno_pedido',403,as_token=b);direct('GET',PAY+'/by-order/'+number,'ajeno_pago',403,as_token=b);direct('PATCH',ORD+'/'+number,'ajeno_cancelar',403,{'estado':'cancelado'},as_token=b);g=direct('POST','/graphql','ajeno_graphql',200,{'query':QUERY,'variables':{'n':number}},as_token=b);assert g.get('errors') and not (g.get('data') or {}).get('orderOverview');assert direct('GET',ORD+'/'+number,'propio_despues',200)['estado']=='recibido' and stock('stock_sin_cambio')==18
        rec['estado']='aprobada (preliminar, revisar evidencia)';rec['observado']=EXPECTED[case]
    except Exception as e:
        rec['estado']='fallida' if started else 'bloqueada';rec['observado']=f'Paso {step}: {type(e).__name__}; revisar registros'
        # No raw exception dump: it may contain credentials or private request details.
        msg=str(e).lower()
        hints={'no resource with given identifier':'cuerpo HTTP ya no disponible','execution context was destroyed':'contexto destruido por navegación','target closed':'navegador/página cerrados','timeout':'tiempo de espera agotado','post no capturado':'POST no capturado por instrumentación','net::err':'error de red'}
        rec['diagnostico']=next((v for k,v in hints.items() if k in msg),'sin detalle seguro; revisar archivos y paso')
        try:screen('error')
        except Exception:pass
    finally:
        if stopped:
            try:subprocess.run([*COMPOSE,'start','payments'],cwd=ROOT,check=True,timeout=90,capture_output=True)
            except Exception:rec['restauracion']='Payments requiere inicio manual'
        # Cancel only own test orders. On ambiguous creation discover own list first.
        if token and before==20:
            try:
                for o in direct('GET',ORD,'limpieza_lista',200):
                    if o['estado'] in ('recibido','preparando'):direct('PATCH',ORD+'/'+o['numero_pedido'],'limpieza_'+o['numero_pedido'],200,{'estado':'cancelado'})
                assert stock('limpieza_stock')==20;rec['restauracion']='stock 20; pedidos cancelados y pagos ficticios conservados'
            except Exception:rec['restauracion']='FALLÓ: revisar stock y no repetir hasta restaurar';rec['estado']='fallida'
        try:
            raw=subprocess.run([*COMPOSE,'logs','--no-color','--tail','800','gateway','auth','orders','payments','graphql','inventory'],cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60).stdout
            lines=[l for l in raw.splitlines() if any(f'trace={t}' in l for t in rec['correlaciones'])];(folder/'trazas.txt').write_text('\n'.join(lines),encoding='utf-8')
        except Exception:rec['limitacion']+='; trazas no recogidas'
        ctx.close();dump(folder/'registro.json',rec);print(f"{folder.name} {case} {viewport}: {rec['estado']} — {rec['observado']}",flush=True)
    return rec
if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Validación U3-RC2, revisión de prueba '+TEST_REVISION)
    parser.add_argument('--caso',choices=list(CA),help='Ejecutar solo una prueba')
    parser.add_argument('--viewport',choices=['escritorio','movil','ambos'],default='ambos')
    args=parser.parse_args()
    if input('¿Confirmas entorno ficticio flor-vida-u3-test, Aurora stock 20, creación y cancelación de pedidos y parada de Payments? [si/no]: ').strip().lower() not in ('si','sí'):raise SystemExit('Cancelado')
    executor=input('Identificador del integrante (sin datos sensibles): ').strip()
    if not executor:raise SystemExit('Identificador requerido')
    results=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        for w,h in {'escritorio':[(1440,900)],'movil':[(390,844)],'ambos':[(1440,900),(390,844)]}[args.viewport]:
            for case in ([args.caso] if args.caso else [c for c in CA if c not in ('P30','P31','P32')]):
                r=run(browser,{'width':w,'height':h},case,executor);results.append(r)
                if r.get('restauracion','').startswith('FALLÓ'):raise SystemExit('Restauración fallida: revisar antes de continuar')
        browser.close()
    print('Revisar registros y evidencias; resultados RC2 sujetos a revisión humana.')
    if any(not r['estado'].startswith('aprobada') for r in results):raise SystemExit(1)
