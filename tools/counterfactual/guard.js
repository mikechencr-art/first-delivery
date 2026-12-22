// Keep recordings in the page: block non-GET requests (uploads, dev-save) and download links.
(() => {
  if (window.__guard) return 'already';
  const originalFetch = window.fetch;
  window.fetch = function (url, opts) {
    const method = ((opts && opts.method) || 'GET').toUpperCase();
    if (method !== 'GET') {
      (window.__blocked = window.__blocked || []).push(method + ' ' + String(url));
      return Promise.resolve(new Response('blocked', { status: 403 }));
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
  window.__guard = true;
  return 'ok';
})();
