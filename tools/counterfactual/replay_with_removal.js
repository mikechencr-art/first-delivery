// Run C: replay A's recorded inputs with inj-1 removed. Paste right after the page loads (includes guard.js).
(() => {
  if (window.__guard) return 'already';
  const A_ID = '20261217-052501-s7001-bot-steady';   // run A's id, as stored by store_run.js
  const loadA = (async () => {
    const db = await new Promise((res, rej) => {
      const q = indexedDB.open('cfrep', 1);
      q.onsuccess = () => res(q.result);
      q.onerror = () => rej(q.error);
    });
    return await new Promise((res, rej) => {
      const t = db.transaction('runs').objectStore('runs').get(A_ID);
      t.onsuccess = () => res(t.result.files);
      t.onerror = () => rej(t.error);
    });
  })();
  const originalFetch = window.fetch;
  window.fetch = function (url, opts) {
    const method = ((opts && opts.method) || 'GET').toUpperCase();
    const s = String(url);
    if (method !== 'GET') {
      (window.__blocked = window.__blocked || []).push(method + ' ' + s);
      return Promise.resolve(new Response('blocked', { status: 403 }));
    }
    const m = s.match(/\/__datarun\/runs\/([^/]+)\/(inputs\.jsonl|frames\.csv|run\.json)$/);
    if (m) {
      (window.__served = window.__served || []).push(m[2]);
      return loadA.then(F => new Response(F[m[2]], { status: 200 }));
    }
    return originalFetch.apply(this, arguments);
  };
  const originalClick = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (this.download) {
      (window.__blocked = window.__blocked || []).push('download ' + this.download);
      return;
    }
    return originalClick.apply(this, arguments);
  };
  let held;
  Object.defineProperty(window, '__datarun', {
    configurable: true,
    get() { return held; },
    set(v) {
      held = v;
      try {
        const before = v.scenario.challenges.map(c => c.id);
        v.scenario.challenges = v.scenario.challenges.filter(c => c.id !== 'inj-1');
        window.__removed = { before, after: v.scenario.challenges.map(c => c.id), mode: v.mode };
      } catch (e) {
        window.__removed = { error: String(e) };
      }
    },
  });
  window.__guard = true;
  return 'ok';
})();
