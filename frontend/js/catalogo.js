/* U3-I1: Inventory es la única fuente de datos comerciales del catálogo. */
const API = 'http://127.0.0.1:8000';
const CATEGORIAS = {todos:'Todos', ramos:'Ramos', cajas:'Cajas florales', bodas:'Bodas & Eventos', plantas:'Plantas'};
const grid = document.querySelector('[data-product-grid]');
const filterBar = document.querySelector('[data-filter-bar]');
const emptyState = document.querySelector('[data-empty-state]');
const searchInput = document.querySelector('[data-catalog-search]');
const statusBox = document.querySelector('[data-catalog-status]');
const statusText = document.querySelector('[data-catalog-message]');
const retry = document.querySelector('[data-catalog-retry]');
let productos = [];
let categoriaActiva = 'todos';
let estado = 'loading';
const precioCLP = new Intl.NumberFormat('es-CL', {style:'currency', currency:'CLP', maximumFractionDigits:0});

function elemento(tag, clase, texto) {
  const el = document.createElement(tag);
  if (clase) el.className = clase;
  if (texto !== undefined) el.textContent = texto;
  return el;
}

function productoValido(p) {
  return p && typeof p.id === 'string' && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(p.id)
    && typeof p.nombre === 'string' && typeof p.categoria === 'string'
    && typeof p.descripcion === 'string' && Number.isSafeInteger(p.precio) && p.precio >= 0
    && Number.isSafeInteger(p.stock) && p.stock >= 0 && p.activo === true;
}

function crearTarjeta(p) {
  const article = elemento('article', 'card product-card');
  article.dataset.productId = p.id;
  article.dataset.categoria = p.categoria;
  article.dataset.nombre = p.nombre.toLowerCase();
  const color = typeof p.color === 'string' && /^#[0-9a-f]{6}$/i.test(p.color) ? p.color : '#AEBBA2';
  const media = elemento('div', 'product-card__media');
  media.style.backgroundColor = color + '33';
  // Solo rutas locales de imagen; ningún HTML ni URL arbitraria proveniente de la API.
  const placeholder = () => media.replaceChildren(elemento('span','product-card__placeholder','✿'));
  if (typeof p.imagen === 'string' && /^img\/[a-z0-9_-]+\.(?:jpg|jpeg|png|webp)$/i.test(p.imagen)) {
    const img = elemento('img'); img.src = p.imagen; img.alt = p.nombre; img.loading = 'lazy';
    img.addEventListener('error', placeholder, {once:true}); media.append(img);
  } else placeholder();
  const body = elemento('div','product-card__body');
  const categoria = Object.hasOwn(CATEGORIAS,p.categoria) ? CATEGORIAS[p.categoria] : p.categoria;
  const stock = elemento('p','product-card__stock',p.stock > 0 ? `Stock disponible: ${p.stock}` : 'Sin stock');
  stock.dataset.stock = String(p.stock);
  const footer = elemento('div','product-card__footer');
  const price = elemento('span','product-card__price',precioCLP.format(p.precio));
  price.dataset.price = String(p.precio);
  const btn = elemento('button','btn btn--outline',p.stock > 0 ? 'Pedir este' : 'Agotado');
  btn.type = 'button'; btn.dataset.pedir = p.id; btn.disabled = p.stock === 0;
  footer.append(price,btn);
  body.append(elemento('span','product-card__tag',categoria),elemento('h3','product-card__name',p.nombre),elemento('p','product-card__desc',p.descripcion),stock,footer);
  article.append(media,body);
  return article;
}

function aplicarFiltros() {
  if (estado !== 'ready') return;
  const termino = searchInput.value.trim().toLocaleLowerCase('es-CL');
  const filtrados = productos.filter(p => (categoriaActiva === 'todos' || p.categoria === categoriaActiva) && p.nombre.toLocaleLowerCase('es-CL').includes(termino));
  grid.replaceChildren(...filtrados.map(crearTarjeta));
  emptyState.textContent = productos.length === 0 ? 'No hay productos disponibles en el catálogo.' : 'No encontramos arreglos que coincidan con tu búsqueda. Prueba con otro término o categoría.';
  emptyState.classList.toggle('is-visible',filtrados.length === 0);
}

function mostrarEstado(nuevo, mensaje = '') {
  estado = nuevo;
  statusBox.hidden = nuevo === 'ready';
  statusText.textContent = mensaje;
  retry.hidden = nuevo !== 'error';
  retry.disabled = nuevo !== 'error';
  grid.setAttribute('aria-busy', String(nuevo === 'loading'));
  if (nuevo !== 'ready') {
    productos = [];
    grid.replaceChildren();
    emptyState.classList.remove('is-visible');
  }
}

async function cargarCatalogo() {
  mostrarEstado('loading','Cargando catálogo…');
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 16000);
  try {
    const response = await fetch(`${API}/api/inventory/products`, {method:'GET', cache:'no-store', signal:controller.signal});
    const trace = response.headers.get('X-Request-ID');
    if (!response.ok) throw new Error(`HTTP ${response.status}${trace ? ` · referencia ${trace}` : ''}`);
    const data = await response.json();
    if (!Array.isArray(data) || !data.every(productoValido)) throw new Error('Contrato de catálogo inválido');
    productos = data;
    mostrarEstado('ready');
    aplicarFiltros();
  } catch (err) {
    console.warn('No se pudo consultar Inventory:', err.message);
    mostrarEstado('error','No pudimos cargar el catálogo. Comprueba la conexión e intenta nuevamente.');
  } finally { clearTimeout(timer); }
}

filterBar.addEventListener('click', event => {
  const chip = event.target.closest('[data-categoria]');
  if (!chip) return;
  categoriaActiva = chip.dataset.categoria;
  filterBar.querySelectorAll('[data-categoria]').forEach(el => el.setAttribute('aria-pressed',String(el === chip)));
  aplicarFiltros();
});
searchInput.addEventListener('input',aplicarFiltros);
retry.addEventListener('click',cargarCatalogo);
grid.addEventListener('click',event => {
  const boton = event.target.closest('[data-pedir]');
  if (!boton || estado !== 'ready') return;
  const p = productos.find(item => item.id === boton.dataset.pedir);
  if (!p || p.stock <= 0) return;
  const destino = new URL('pedido.html',window.location.href);
  destino.searchParams.set('product_id',p.id);
  window.location.href = destino.toString();
});
searchInput.value = new URLSearchParams(window.location.search).get('buscar') || '';
cargarCatalogo();
