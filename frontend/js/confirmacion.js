'use strict';
(()=>{
const S=window.FlorSession, $=s=>document.querySelector(s), content=$('[data-confirm-content]'), empty=$('[data-empty-order]'), status=$('[data-order-status]'), pay=$('[data-pay]');
const number=new URLSearchParams(location.search).get('pedido');
const query='query Resumen($n:String!){orderOverview(orderNumber:$n){order{numeroPedido estado fecha total items{nombre quantity subtotal}} payment{id estado monto moneda}}}';
const clp=n=>new Intl.NumberFormat('es-CL',{style:'currency',currency:'CLP'}).format(n);
let busy=false;
function set(k,v){$(`[data-${k}]`).textContent=v??'—';}
async function load(){content.hidden=true;empty.hidden=true;pay.hidden=true;status.textContent='Cargando resumen…';if(!S.read()||!number){empty.hidden=false;status.textContent='Se requiere sesión y un pedido.';return;}
try{const r=await S.request('/graphql',{auth:true,method:'POST',body:{query,variables:{n:number}}});const overview=r.data?.data?.orderOverview;
if(!r.ok||r.data?.errors?.length||!overview?.order){status.textContent='No se pudo completar el resumen. Comprueba el acceso o reintenta.';return;}
const detail=await S.request('/api/orders/orders/'+encodeURIComponent(number),{auth:true});if(!detail.ok||detail.data?.numero_pedido!==overview.order.numeroPedido){status.textContent='No se pudo comprobar el detalle del pedido.';return;}
const o=overview.order,p=overview.payment,d=detail.data;set('order-number',o.numeroPedido);set('producto',o.items.map(i=>`${i.nombre} × ${i.quantity}`).join(', '));set('fecha',o.fecha);set('total',clp(o.total));set('state',o.estado);set('payment',p?`${p.estado} · ${clp(p.monto)} ${p.moneda}`:'Sin pago registrado');for(const k of ['nombre','email','telefono','direccion','mensaje'])set(k,d[k]);pay.hidden=!!p||o.estado==='cancelado';content.hidden=false;status.textContent='Resumen actualizado.';
}catch{status.textContent='Servicio no disponible. Reintenta el resumen.';}}
async function run(action){if(busy)return;busy=true;pay.disabled=true;$('[data-retry-order]').disabled=true;try{await action();}finally{busy=false;pay.disabled=false;$('[data-retry-order]').disabled=false;}}
$('[data-retry-order]').addEventListener('click',()=>run(load));pay.addEventListener('click',()=>run(async()=>{try{const r=await S.request('/api/payments/payments',{auth:true,method:'POST',body:{numero_pedido:number}});if(r.ok||r.status===409){await load();return;}status.textContent='No se pudo registrar el pago. Reintenta.';}catch{status.textContent='Respuesta incierta. Actualiza el resumen antes de reintentar.';}}));run(load);
})();
