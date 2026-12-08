"""P01–P03 contra la instalación REAL de prueba. No ejecutar sobre producción.
Interrumpe únicamente Inventory del proyecto flor-vida-u3-test y lo restaura.
Los registros deben revisarse antes de actualizar la matriz formal.
"""
import json
import subprocess
import time
import urllib.request
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / 'evidencias'
API = 'http://127.0.0.1:8000/api/inventory/products'
URL = 'http://127.0.0.1:8080/catalogo.html'
COMPOSE = ['docker','compose','-p','flor-vida-u3-test']
EXPECTED = {'P01':'GET 200, 9 productos, Aurora 18990 CLP y stock 20; recarga y lectura independiente','P02':'Búsqueda sin resultados, limpiar 9 tarjetas, Ramos 3 coincidentes con API','P03':'502 con mensaje y sin tarjetas obsoletas; reintento 200 y 9 tarjetas tras iniciar Inventory'}

def compose(*args):
    return subprocess.run([*COMPOSE,*args], cwd=ROOT, check=True, capture_output=True, text=True, timeout=90).stdout

def get(suffix=''):
    with urllib.request.urlopen(API+suffix, timeout=20) as r:
        return json.load(r)

def ready():
    for _ in range(30):
        try: return get()
        except Exception: time.sleep(2)
    raise RuntimeError('Inventory no volvió a responder')

def precondition():
    data = get()
    assert len(data)==9 and all(p['stock']==20 and p['activo'] for p in data), 'Catálogo inicial distinto de protocolo; no se modificará automáticamente'
    assert next(p for p in data if p['id']=='ramo-aurora')['precio']==18990
    return data

def next_dir():
    n=1
    while (EVID/f'RUN{n:03d}').exists(): n+=1
    folder=EVID/f'RUN{n:03d}'; folder.mkdir(parents=True)
    return folder

def dump(path,obj): path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

def response_evidence(resp,folder,label,record):
    trace=resp.header_value('x-request-id')
    body=resp.json()
    dump(folder/f'{label}_http.json',{'method':resp.request.method,'url':resp.url,'status':resp.status,'X-Request-ID':trace,'body':body})
    record['correlaciones'].append(trace)
    if not trace: raise AssertionError('Respuesta sin identificador de correlación')
    return body

def execute(browser,viewport,case,executor):
    folder=next_dir()
    record={'RUN':folder.name,'prueba':case,'criterio':'CA01','version':'U3-RC2','fecha_hora':datetime.now().astimezone().isoformat(),'ejecutor':executor,'navegador':f'Chromium {browser.version}','viewport':viewport,'emulacion':viewport['width']==390,'entorno':'Docker local flor-vida-u3-test','rol':'visitante','estado':'bloqueada','esperado':EXPECTED[case],'correlaciones':[],'observado':'','limitacion':'Control de viewport, no dispositivo físico; revisión de evidencias pendiente'}
    page=None; stopped=False; started_test=False
    try:
        dump(folder/'estado_inicial.json',precondition())
        page=browser.new_page(viewport=viewport)
        started_test=True
        if case=='P03':
            stopped=True
            compose('stop','inventory')
        with page.expect_response(lambda r:r.url==API and r.request.method=='GET',timeout=25000) as event:
            page.goto(URL,wait_until='domcontentloaded',timeout=25000)
        resp=event.value
        body=response_evidence(resp,folder,'carga',record)
        cards=page.locator('[data-product-id]')
        if case=='P03':
            assert resp.status==502, f'HTTP esperado 502, observado {resp.status}'
            expect(page.locator('[data-catalog-message]')).to_contain_text('No pudimos cargar')
            expect(cards).to_have_count(0)
            page.screenshot(path=folder/'fallo.png',full_page=True)
            compose('start','inventory'); ready(); stopped=False
            with page.expect_response(lambda r:r.url==API and r.request.method=='GET',timeout=25000) as recovered:
                page.locator('[data-catalog-retry]').click()
            response_evidence(recovered.value,folder,'recuperacion',record)
            assert recovered.value.status==200
            expect(cards).to_have_count(9)
            dump(folder/'consulta_independiente.json',get())
            page.screenshot(path=folder/'recuperacion.png',full_page=True)
            record['observado']='502, mensaje visible, cero tarjetas; reintento HTTP 200, nueve tarjetas'
        else:
            assert resp.status==200 and len(body)==9
            expect(cards).to_have_count(9)
            for p in body:
                card=page.locator(f'[data-product-id="{p["id"]}"]')
                expect(card.locator('h3')).to_have_text(p['nombre'])
                expect(card.locator('[data-price]')).to_have_attribute('data-price',str(p['precio']))
                expect(card.locator('[data-stock]')).to_have_attribute('data-stock',str(p['stock']))
            if case=='P01':
                page.screenshot(path=folder/'catalogo.png',full_page=True)
                with page.expect_response(lambda r:r.url==API and r.request.method=='GET',timeout=25000) as again:
                    page.reload(wait_until='domcontentloaded')
                response_evidence(again.value,folder,'recarga',record)
                assert again.value.status==200
                expect(cards).to_have_count(9)
                expect(page.locator('[data-product-id="ramo-aurora"] [data-price]')).to_have_attribute('data-price','18990')
                expect(page.locator('[data-product-id="ramo-aurora"] [data-stock]')).to_have_text('Stock disponible: 20')
                independent=get('/ramo-aurora'); assert independent['precio']==18990 and independent['stock']==20
                dump(folder/'consulta_independiente.json',{'producto':independent,'lista':get()})
                page.screenshot(path=folder/'recarga.png',full_page=True)
                record['observado']='GET 200, 9 productos, precios y stock coinciden; recarga y consulta independiente correctas'
            else:
                page.locator('[data-catalog-search]').fill('zz-no-existe-987')
                expect(cards).to_have_count(0)
                expect(page.locator('[data-empty-state]')).to_be_visible()
                page.screenshot(path=folder/'filtro_vacio.png',full_page=True)
                page.locator('[data-catalog-search]').fill('')
                expect(cards).to_have_count(9)
                page.locator('[data-filter-bar] [data-categoria="ramos"]').click()
                expect(cards).to_have_count(3)
                independent=get('?category=ramos'); assert len(independent)==3
                assert sorted(cards.evaluate_all('(els)=>els.map(e=>e.dataset.productId)'))==sorted(p['id'] for p in independent)
                dump(folder/'consulta_independiente.json',independent)
                page.screenshot(path=folder/'ramos.png',full_page=True)
                record['observado']='Búsqueda vacía: cero tarjetas y mensaje; limpiar: nueve; Ramos: tres, IDs coinciden con API'
        raw=compose('logs','--no-color','--tail','300','gateway','inventory')
        traces=[t for t in record['correlaciones'] if t]
        lines=[l for l in raw.splitlines() if any(f'trace={t}' in l for t in traces)]
        (folder/'trazas.txt').write_text('\n'.join(lines),encoding='utf-8')
        assert all(any(f'trace={t}' in line and 'gateway-' in line for line in lines) for t in traces), 'Faltan trazas Gateway'
        successful = traces[1:] if case=='P03' else traces
        assert all(any(f'trace={t}' in line and 'inventory listado' in line for line in lines) for t in successful), 'Faltan trazas Inventory'
        record['estado']='aprobada (preliminar, revisar evidencia)'
    except Exception as e:
        record['observado']=str(e)
        record['estado']='fallida' if started_test else 'bloqueada'
        if page:
            try: page.screenshot(path=folder/'observacion_error.png',full_page=True)
            except Exception: pass
    finally:
        if stopped:
            try: compose('start','inventory'); ready()
            except Exception as e:
                record['restauracion_error']=str(e)
                print('ATENCIÓN: revisar Inventory manualmente')
        if record['correlaciones'] and not (folder/'trazas.txt').exists():
            try:
                raw=compose('logs','--no-color','--tail','300','gateway','inventory')
                lines=[line for line in raw.splitlines() if any(t and f'trace={t}' in line for t in record['correlaciones'])]
                (folder/'trazas.txt').write_text('\n'.join(lines),encoding='utf-8')
            except Exception as e: record['error_recoleccion_trazas']=str(e)
        if page: page.close()
        dump(folder/'registro.json',record)
        print(f"{folder.name} {case} {viewport}: {record['estado']}",flush=True)
    return record

if __name__=='__main__':
    if input('¿Confirmas que flor-vida-u3-test es el entorno ficticio y que se puede detener Inventory? [si/no]: ').strip().lower() not in ('si','sí'):
        raise SystemExit('Cancelado sin cambios')
    executor=input('Identificador del integrante ejecutor (sin datos sensibles): ').strip()
    if not executor: raise SystemExit('Se necesita identificar la ejecución')
    precondition()
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        results=[]
        for w,h in [(1440,900),(390,844)]:
            for case in ('P01','P02','P03'):
                r=execute(browser,{'width':w,'height':h},case,executor); results.append(r)
                if r.get('restauracion_error'): raise SystemExit('Restauración fallida; verificar Inventory')
        browser.close()
    print('Revisar los registros y capturas de evidencias/RUNnnn; resultados RC2 sujetos a revisión humana.')
    if any(not r['estado'].startswith('aprobada') for r in results): raise SystemExit(1)
