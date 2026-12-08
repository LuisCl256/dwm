"""Prueba de interfaz con API simulada; NO acredita integración real P01–P03.
Ejecutar desde raíz: python tests/frontend/catalogo_aislado.py
Requiere playwright y Chromium (python -m playwright install chromium).
CHROMIUM_PATH opcional para usar navegador ya instalado.
"""
import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
PRODUCTS = [
    dict(id='ramo-aurora', nombre='Ramo Aurora', categoria='ramos', precio=18990,
         descripcion='Producto ficticio', stock=20, activo=True, imagen='img/ramo-aurora.jpg'),
    dict(id='caja-test', nombre='<img src=x onerror=alert(1)>', categoria='cajas', precio=5000,
         descripcion='Texto literal', stock=0, activo=True, imagen='javascript:alert(1)')]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(ROOT / 'frontend')))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/catalogo.html'
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
        print('Chromium', browser.version)
        for width, height in [(1440,900),(390,844)]:
            page = browser.new_page(viewport={'width':width,'height':height})
            state = {'status':200,'data':PRODUCTS,'calls':0}
            def api(route):
                state['calls'] += 1
                route.fulfill(status=state['status'], content_type='application/json',
                              headers={'Access-Control-Allow-Origin':'*','Access-Control-Expose-Headers':'X-Request-ID','X-Request-ID':'mock-test'},
                              body=json.dumps(state['data']))
            page.route('http://127.0.0.1:8000/api/inventory/products', api)
            page.goto(url)
            cards = page.locator('[data-product-id]')
            expect(cards).to_have_count(2)
            assert state['calls'] == 1
            expect(page.locator('[data-product-id="ramo-aurora"] [data-price]')).to_have_attribute('data-price','18990')
            expect(page.locator('[data-product-id="ramo-aurora"] [data-stock]')).to_have_text('Stock disponible: 20')
            expect(page.locator('[data-pedir="caja-test"]')).to_be_disabled()
            expect(page.locator('[data-product-id="caja-test"] h3')).to_have_text(PRODUCTS[1]['nombre'])
            assert page.locator('[data-product-id="caja-test"] img').count() == 0
            page.locator('[data-catalog-search]').fill('zz-no-existe-987')
            expect(page.locator('[data-empty-state]')).to_be_visible()
            expect(cards).to_have_count(0)
            page.locator('[data-catalog-search]').fill('')
            page.locator('[data-filter-bar] [data-categoria="ramos"]').click()
            expect(cards).to_have_count(1)
            state.update(status=502,data={'detail':'Servicio interno no disponible'})
            page.reload()
            expect(page.locator('[data-catalog-message]')).to_contain_text('No pudimos cargar')
            expect(cards).to_have_count(0)
            expect(page.locator('[data-empty-state]')).not_to_be_visible()
            state.update(status=200,data=PRODUCTS)
            page.locator('[data-catalog-retry]').click()
            expect(cards).to_have_count(2)
            state['data'] = []
            page.reload()
            expect(page.locator('[data-empty-state]')).to_contain_text('No hay productos disponibles')
            state['data'] = [{'id':'malformado'}]
            page.reload()
            expect(page.locator('[data-catalog-retry]')).to_be_visible()
            state['data'] = PRODUCTS
            page.locator('[data-catalog-retry]').click()
            expect(cards).to_have_count(2)
            page.locator('[data-pedir="ramo-aurora"]').click()
            expect(page).to_have_url(__import__('re').compile(r'pedido\.html\?product_id=ramo-aurora&'))
            page.close()
            print(f'{width}x{height}: OK (API simulada: carga, precio, stock, filtro, error, recuperación, contrato, navegación)')
        browser.close()
finally:
    server.shutdown()
    server.server_close()
