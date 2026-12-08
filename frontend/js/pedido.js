/* U3-I3: pedido autenticado, catálogo real y clave de reintento. */
const form = document.querySelector('#form-pedido');
const selectedBox = document.querySelector('[data-selected-product]');
const tipoArregloSelect = document.querySelector('#tipoArreglo');
const fechaInput = document.querySelector('#fechaEntrega');
const statusBox = document.querySelector('[data-form-status]');

const REGEX_EMAIL = /^[^\s@]+@[^\s@]+\.[a-zA-Z]{2,}$/;
const REGEX_TELEFONO = /^(\+?56)?\s?9\s?\d{4}\s?\d{4}$/; // celular chileno, con o sin +56

const S = window.FlorSession;
const submit = form.querySelector('[type=submit]');
let products = [], busy = false, ready = false;
const today = () => new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Santiago',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
const clp = n=>new Intl.NumberFormat('es-CL',{style:'currency',currency:'CLP'}).format(n);
let operation = null;
function status(message){ statusBox.textContent=message;statusBox.classList.add('is-visible'); }
function updateProduct(){const p=products.find(x=>x.id===tipoArregloSelect.value);selectedBox.hidden=!p;if(p){selectedBox.querySelector('[data-selected-name]').textContent=p.nombre;selectedBox.querySelector('[data-selected-price]').textContent=clp(p.precio)+' · stock '+p.stock;}}
async function init(){submit.disabled=true;fechaInput.min=today();try{
 const r=await S.request('/api/inventory/products');if(!r.ok||!Array.isArray(r.data))throw Error();products=r.data;
 for(const p of products){const o=new Option(p.nombre+' — '+clp(p.precio),p.id);o.disabled=p.stock===0;tipoArregloSelect.add(o);}
 const id=new URLSearchParams(location.search).get('product_id');if(products.some(p=>p.id===id&&p.stock>0))tipoArregloSelect.value=id;updateProduct();
 if(!S.read()){status('Debes iniciar sesión para enviar un pedido.');return;}
 const profile=await S.request('/api/clients/clients/me',{auth:true});if(!profile.ok){status('Inicia sesión nuevamente.');return;}
 for(const k of ['nombre','email','telefono'])form.elements[k].value=profile.data[k]||'';
 ready=true;submit.disabled=false;
 }catch{status('No se pudo cargar el catálogo o perfil. Recarga para reintentar.');}}
tipoArregloSelect.addEventListener('change',updateProduct);
// Utilidades de validación / mensajes
function marcarError(campo, mensaje) {
  const wrapper = campo.closest('.field');
  wrapper.classList.add('has-error');
  wrapper.querySelector('.error-msg').textContent = mensaje;
}

function limpiarError(campo) {
  const wrapper = campo.closest('.field');
  wrapper.classList.remove('has-error');
}

function validarCampo(campo) {
  limpiarError(campo);
  const valor = campo.value.trim();

  if (campo.hasAttribute('required')) {
    if (campo.type === 'checkbox' && !campo.checked) {
      marcarError(campo, 'Debes aceptar las condiciones para continuar.');
      return false;
    }
    if (campo.type !== 'checkbox' && valor === '') {
      marcarError(campo, 'Este campo es obligatorio.');
      return false;
    }
  }

  if (campo.id === 'nombre' && valor.length > 0 && valor.length < 3) {
    marcarError(campo, 'Ingresa un nombre de al menos 3 letras.');
    return false;
  }

  if (campo.id === 'email' && valor !== '' && !REGEX_EMAIL.test(valor)) {
    marcarError(campo, 'Ingresa un correo con formato válido (ej: nombre@correo.com).');
    return false;
  }

  if (campo.id === 'telefono' && valor !== '' && !REGEX_TELEFONO.test(valor)) {
    marcarError(campo, 'Ingresa un celular chileno válido (ej: +56 9 1234 5678).');
    return false;
  }

  if (campo.id === 'direccion' && valor.length > 0 && valor.length < 6) {
    marcarError(campo, 'Ingresa una dirección más específica.');
    return false;
  }

  if (campo.id === 'fechaEntrega' && valor !== '') {
    const hoy = today();
    if (valor < hoy) {
      marcarError(campo, 'La fecha de entrega no puede ser anterior a hoy.');
      return false;
    }
  }

  if(campo.id==='cantidad' && (!Number.isInteger(Number(valor)) || Number(valor)<1 || Number(valor)>50)){marcarError(campo,'Cantidad entre 1 y 50.');return false;}
  return true;
}

// Envío del formulario
function initValidacionEnVivo() {
  form.querySelectorAll('input, select, textarea').forEach((campo) => {
    campo.addEventListener('blur', () => validarCampo(campo));
  });
}

function initEnvio(){form.addEventListener('submit',async event=>{
 event.preventDefault();if(busy||!ready)return;if(!S.read()){status('Inicia sesión nuevamente.');return;}
 if(!Array.from(form.querySelectorAll('input,select,textarea')).map(validarCampo).every(Boolean)){status('Revisa los campos marcados en rojo antes de continuar.');return;}
 const body={nombre:form.nombre.value.trim(),email:form.email.value.trim(),telefono:form.telefono.value.trim(),items:[{product_id:tipoArregloSelect.value,quantity:Number(form.cantidad.value)}],fecha:fechaInput.value,direccion:form.direccion.value.trim(),mensaje:form.mensaje.value.trim()||null};
 const serialized=JSON.stringify(body);
 // Keep same operation key on timeout/retry within this page; changing data during an ambiguous result is blocked.
 if(operation&&operation.body!==serialized){status('El resultado anterior es incierto. Reintenta con los mismos datos o consulta Mis pedidos antes de iniciar otro.');return;}
 if(!operation)operation={body:serialized,key:crypto.randomUUID()};
 busy=true;submit.disabled=true;status('Enviando pedido…');
 try{const r=await S.request('/api/orders/orders',{method:'POST',auth:true,body:{...body,idempotency_key:operation.key}});
 if(r.ok&&r.data?.numero_pedido){location.href='confirmacion.html?pedido='+encodeURIComponent(r.data.numero_pedido);return;}
 if(r.status===422 || (r.status===409 && typeof r.data?.detail==='string' && r.data.detail.includes('Stock insuficiente')) || r.status===404)operation=null;
 status((typeof r.data?.detail==='string'?r.data.detail:'No se pudo completar el pedido.')+' '+(r.trace?'Referencia: '+r.trace:''));
 }catch{status('No se confirmó la respuesta. Reintenta con los mismos datos; no crees otro pedido sin consultar el historial.');}
 finally{busy=false;submit.disabled=false;}
 });}
initValidacionEnVivo();initEnvio();init();
