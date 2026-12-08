/* Session per tab for the local academic deployment. Never log or display JWT. */
(() => {
  'use strict';
  const KEY = 'florvida.session.v1';
  const API = 'http://127.0.0.1:8000';
  function read() {
    try { const s = JSON.parse(sessionStorage.getItem(KEY)); return s && typeof s.token === 'string' ? s : null; }
    catch { return null; }
  }
  function notify() { window.dispatchEvent(new Event('flor-session-change')); }
  function clear() { sessionStorage.removeItem(KEY); notify(); }
  function save(payload) {
    if (!payload.access_token || !Number.isFinite(payload.expires_in) || payload.expires_in <= 0) throw Error('Respuesta de sesión inválida');
    sessionStorage.setItem(KEY, JSON.stringify({token: payload.access_token, expiresAt: Date.now()+payload.expires_in*1000})); notify();
  }
  async function request(path, {method='GET', body, auth=false, testToken}={}) {
    const headers = {};
    const s = read();
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    if (auth && (testToken || s?.token)) headers.Authorization = `Bearer ${testToken || s.token}`;
    const r = await fetch(API+path, {method, headers, body:body===undefined?undefined:JSON.stringify(body), cache:'no-store', signal:AbortSignal.timeout(18000)});
    const data = await r.json().catch(()=>null);
    // A failed diagnostic request with a deliberately altered JWT must not destroy the valid session.
    if (auth && !testToken && r.status===401) clear();
    return {ok:r.ok, status:r.status, trace:r.headers.get('x-request-id'), data};
  }
  window.FlorSession = {read,clear,save,request,API};
  function render() {
    const s=read();
    document.querySelectorAll('[data-account-link]').forEach(a=>{a.textContent=s&&s.expiresAt>Date.now()?'Mi cuenta · sesión':'Mi cuenta';});
  }
  window.addEventListener('flor-session-change',render);
  document.addEventListener('DOMContentLoaded',render);
  window.addEventListener('pageshow',render);
})();
