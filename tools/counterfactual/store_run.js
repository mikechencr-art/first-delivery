// After a round ends (window.__datarun.result is set): save its files and entity tracks to IndexedDB.
(async (label) => {
  for (let i = 0; i < 60 && !(window.__datarun && window.__datarun.result); i++) await new Promise(r => setTimeout(r, 1000));
  const d = window.__datarun;
  const files = { ...d.filesNow(), 'entities.jsonl': d.rec.entities.join('\n') + '\n' };
  const db = await new Promise((res, rej) => {
    const q = indexedDB.open('cfrep', 1);
    q.onupgradeneeded = () => q.result.createObjectStore('runs');
    q.onsuccess = () => res(q.result);
    q.onerror = () => rej(q.error);
  });
  const id = JSON.parse(files['run.json']).id;
  await new Promise((res, rej) => {
    const t = db.transaction('runs', 'readwrite');
    t.objectStore('runs').put({ label, files }, id);
    t.oncomplete = res;
    t.onerror = () => rej(t.error);
  });
  return id;
})('A');   // 'A', "A'", 'B' or 'C'
