"""Control aislado del DOM y fetch simulado; no es una prueba E2E ni usa HTTP real."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root = Path(__file__).resolve().parents[2] / 'frontend'
html = (root / 'catalogo.html').read_text().replace('<script src="js/main.js"></script>', '').replace('<script src="js/catalogo.js"></script>', '').replace('<link rel="stylesheet" href="css/style.css">', '')
html = html.replace('</head>', '<style>'+(root/'css/style.css').read_text()+'</style></head>')
products = [dict(id='ramo-aurora',nombre='Ramo Aurora',categoria='ramos',precio=18990,descripcion='Prueba ficticia',stock=20,activo=True),dict(id='caja-test',nombre='<img src=x onerror=alert(1)>',categoria='cajas',precio=5000,descripcion='Prueba ficticia',stock=0,activo=True,imagen='javascript:alert(1)')]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None)
    print('Chromium',browser.version,'; DOM aislado; fetch simulado; no integración HTTP')
    for width,height in [(1440,900),(390,844)]:
        page=browser.new_page(viewport={'width':width,'height':height})
        page.set_content(html,wait_until='domcontentloaded')
        page.evaluate('''data => {window.mock={data,status:200,calls:0}; window.fetch=async (url,opts)=>{ if(url !== 'http://127.0.0.1:8000/api/inventory/products') throw Error('Ruta incorrecta'); mock.calls++; return new Response(JSON.stringify(mock.data),{status:mock.status,headers:{'X-Request-ID':'mock-test','Content-Type':'application/json'}}); };}''',products)
        page.add_script_tag(content=(root/'js/catalogo.js').read_text())
        cards=page.locator('[data-product-id]')
        expect(cards).to_have_count(2)
        expect(page.locator('[data-product-id="ramo-aurora"] [data-price]')).to_have_attribute('data-price','18990')
        expect(page.locator('[data-product-id="ramo-aurora"] [data-stock]')).to_have_text('Stock disponible: 20')
        expect(page.locator('[data-pedir="caja-test"]')).to_be_disabled()
        expect(page.locator('[data-product-id="caja-test"] h3')).to_have_text(products[1]['nombre'])
        assert page.locator('[data-product-id="caja-test"] img').count()==0
        page.locator('[data-catalog-search]').fill('zz-no-existe-987')
        expect(page.locator('[data-empty-state]')).to_be_visible()
        expect(cards).to_have_count(0)
        page.locator('[data-catalog-search]').fill('')
        page.locator('[data-filter-bar] [data-categoria="ramos"]').click()
        expect(cards).to_have_count(1)
        page.evaluate('mock.status=502; cargarCatalogo()')
        expect(page.locator('[data-catalog-message]')).to_contain_text('No pudimos cargar')
        expect(cards).to_have_count(0)
        expect(page.locator('[data-empty-state]')).not_to_be_visible()
        page.evaluate('mock.status=200')
        page.locator('[data-catalog-retry]').click()
        expect(cards).to_have_count(1)
        page.locator('[data-filter-bar] [data-categoria="todos"]').click()
        expect(cards).to_have_count(2)
        page.evaluate('mock.data=[]; cargarCatalogo()')
        expect(page.locator('[data-empty-state]')).to_contain_text('No hay productos disponibles')
        page.evaluate('mock.data=[{id:"malformado"}]; cargarCatalogo()')
        expect(page.locator('[data-catalog-retry]')).to_be_visible()
        page.close()
        print(f'{width}x{height}: OK — render, precio, stock, texto no ejecutable, filtros, error, recuperación, vacío, contrato inválido')
    browser.close()
