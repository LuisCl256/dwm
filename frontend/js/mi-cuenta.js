'use strict';
(() => {
  const S = window.FlorSession;
  const $ = id => document.getElementById(id);
  const form = $('profile-form'), status = $('status'), result = $('result');
  const protectedButtons = ['profile-button','admin-button','tamper-button','logout-button'];
  let busy = false;
  function state(profile=null) {
    const active=!!S.read();
    $('register-card').hidden=active; $('login-card').hidden=active;
    $('session-state').textContent=active?'Sesión iniciada. Consulta y edita tu perfil.':'Inicia sesión para consultar tu perfil.';
    protectedButtons.forEach(id=>{$(id).disabled=!active||busy;});
    if (!active) { form.reset(); form.hidden=true; }
    if (profile && active) {
      form.elements.email.value=profile.email||''; form.elements.nombre.value=profile.nombre||'';
      form.elements.telefono.value=profile.telefono||''; form.hidden=false;
    }
  }
  function report(label,r) {
    status.textContent=`${label}: HTTP ${r.status}${r.trace?' · trace '+r.trace:''}`;
    const detail=typeof r.data?.detail==='string'?r.data.detail:null;
    result.textContent=r.ok ? 'Operación completada por el servidor.' : (detail || 'No se pudo completar la solicitud. Revisa los datos e inténtalo nuevamente.');
    if (r.status===401 && !S.read()) result.textContent+=' Inicia sesión nuevamente.';
  }
  async function loadProfile() {
    if(!S.read()) {state();return;}
    const r=await S.request('/api/clients/clients/me',{auth:true});
    report('Mi perfil',r); state(r.ok?r.data:null);
    if(!r.ok){form.reset();form.hidden=true;}
  }
  function guarded(fn) { return async e=>{
    e?.preventDefault(); if(busy)return; busy=true;
    document.querySelectorAll('main button').forEach(b=>b.disabled=true);
    try { await fn(e); } catch {status.textContent='No fue posible completar la solicitud';result.textContent='Comprueba la conexión con el Gateway y vuelve a intentar.';}
    finally {busy=false;document.querySelectorAll('main button').forEach(b=>b.disabled=false);state();}
  };}
  $('register-form').addEventListener('submit',guarded(async e=>{
    const reg=e.target, values=Object.fromEntries(new FormData(reg));
    try {const r=await S.request('/auth/register',{method:'POST',body:values}); report('Registro',r); if(r.ok){$('login-form').elements.email.value=values.email;reg.reset();}}
    finally{reg.elements.password.value='';}
  }));
  $('login-form').addEventListener('submit',guarded(async e=>{
    const login=e.target, values=Object.fromEntries(new FormData(login));
    try {const r=await S.request('/auth/login',{method:'POST',body:values});report('Inicio de sesión',r);if(r.ok){S.save(r.data);state();await loadProfile();}}
    finally{login.elements.password.value='';}
  }));
  $('profile-button').addEventListener('click',guarded(loadProfile));
  form.addEventListener('submit',guarded(async()=>{
    const body={nombre:form.elements.nombre.value.trim(),telefono:form.elements.telefono.value.trim()||null};
    const r=await S.request('/api/clients/clients/me',{auth:true,method:'PATCH',body});report('Guardar perfil',r);if(r.ok)state(r.data);
  }));
  $('admin-button').addEventListener('click',guarded(async()=>report('Control administrativo',await S.request('/api/clients/clients',{auth:true}))));
  $('tamper-button').addEventListener('click',guarded(async()=>{
    const parts=S.read()?.token.split('.'); if(!parts||parts.length!==3)return;
    parts[2]=(parts[2][0]==='A'?'B':'A')+parts[2].slice(1);
    report('Control JWT inválido',await S.request('/api/clients/clients/me',{auth:true,testToken:parts.join('.')}));
  }));
  $('logout-button').addEventListener('click',()=>{S.clear();state();status.textContent='Sesión cerrada';result.textContent='Inicia sesión para volver a consultar tu perfil.';});
  window.addEventListener('flor-session-change',()=>state());
  window.addEventListener('pageshow',e=>{if(e.persisted){state();if(S.read())guarded(loadProfile)();}});
  state(); if(S.read())guarded(loadProfile)();
})();
