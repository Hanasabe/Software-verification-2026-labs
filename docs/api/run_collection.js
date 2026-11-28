// Запуск коллекции Insomnia (atelier.insomnia.yaml) без интерфейса Insomnia и формирование отчёта.
// Реализует часть API скриптов Insomnia: insomnia.test, expect, response, environment, cookie jar, {{ _.var }}.
// Установка: npm i js-yaml chai@4     Запуск: node docs/api/run_collection.js [report.html]
const fs = require('fs');
const path = require('path');
const yaml = require('js-yaml');
const { expect } = require('chai');

const dir = __dirname;
const doc = yaml.load(fs.readFileSync(path.join(dir, 'atelier.insomnia.yaml'), 'utf8'));
const env = { ...doc.environments.data };
const jar = {};
const rows = [];

const render = (s) => String(s).replace(/\{\{\s*_\.(\w+)\s*\}\}/g, (_, k) => env[k] ?? '');
const flat = (items) => items.flatMap((i) => (i.children ? flat(i.children) : [i]));
const folderOf = (items) => items.flatMap((f) => (f.children || []).map((r) => [f.name, r]));

async function send(req, tests) {
  const pre = req.scripts && req.scripts.preRequest;
  const ctx = { environment: { get: (k) => env[k], set: (k, v) => { env[k] = v; } }, test: () => {}, expect };
  if (pre) new Function('insomnia', pre)(ctx);
  const url = render(req.url).replace(/\?(.*)$/, (_, q) => '?' + encodeURI(decodeURI(q)));
  const headers = {};
  (req.headers || []).forEach((h) => { headers[h.name] = render(h.value); });
  const opts = { method: req.method, redirect: req.settings.followRedirects === 'on' ? 'follow' : 'manual', headers };
  if (req.body && req.body.params) {
    opts.body = new URLSearchParams(req.body.params.map((p) => [p.name, render(p.value)])).toString();
    headers['Content-Type'] = 'application/x-www-form-urlencoded';
  }
  const cookie = Object.entries(jar).map(([k, v]) => `${k}=${v}`).join('; ');
  if (cookie) headers.Cookie = cookie;
  const t0 = Date.now();
  const res = await fetch(url, opts);
  const body = await res.text();
  const setCookies = res.headers.getSetCookie();
  setCookies.forEach((c) => { const [kv] = c.split(';'); const i = kv.indexOf('='); jar[kv.slice(0, i)] = kv.slice(i + 1); });
  const response = {
    code: res.status, text: () => body, json: () => JSON.parse(body),
    headers: { get: (n) => (n.toLowerCase() === 'set-cookie' ? setCookies.join('; ') : res.headers.get(n)) },
  };
  const after = req.scripts && req.scripts.afterResponse;
  if (after) {
    const api = { ...ctx, response, test: (name, fn) => { try { fn(); tests.push({ name, ok: true }); } catch (e) { tests.push({ name, ok: false, error: e.message }); } } };
    new Function('insomnia', after)(api);
  }
  return { status: res.status, ms: Date.now() - t0 };
}

(async () => {
  for (const [folder, req] of folderOf(doc.collection)) {
    const tests = [];
    let info;
    try { info = await send(req, tests); } catch (e) { info = { status: 0, ms: 0 }; tests.push({ name: 'Запрос выполнен', ok: false, error: e.message }); }
    rows.push({ folder, name: req.name, method: req.method, url: render(req.url), status: info.status, ms: info.ms, tests });
    console.log(`${tests.every((t) => t.ok) ? 'PASS' : 'FAIL'}  ${req.method} ${req.name} [${info.status}]`);
    tests.filter((t) => !t.ok).forEach((t) => console.log(`      - ${t.name}: ${t.error}`));
  }
  const all = rows.flatMap((r) => r.tests);
  const failed = all.filter((t) => !t.ok).length;
  const summary = { requests: rows.length, tests: all.length, passed: all.length - failed, failed };
  console.log(summary);
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const html = `<!doctype html><meta charset="utf-8"><title>Отчёт запуска коллекции</title>
<h1>Отчёт запуска коллекции Insomnia</h1><p>Запросов: ${summary.requests}, проверок: ${summary.tests}, пройдено: ${summary.passed}, провалено: ${summary.failed}</p>
<table border="1" cellpadding="4" style="border-collapse:collapse"><tr><th>Папка</th><th>Запрос</th><th>Код</th><th>мс</th><th>Проверки</th></tr>
${rows.map((r) => `<tr><td>${esc(r.folder)}</td><td>${r.method} ${esc(r.name)}</td><td>${r.status}</td><td>${r.ms}</td><td>${r.tests.map((t) => (t.ok ? '+ ' : '<b>- ') + esc(t.name) + (t.ok ? '' : ': ' + esc(t.error) + '</b>')).join('<br>')}</td></tr>`).join('\n')}</table>`;
  fs.writeFileSync(process.argv[2] || path.join(dir, 'report.html'), html);
  fs.writeFileSync(path.join(dir, 'report.json'), JSON.stringify({ summary, rows }, null, 1));
  process.exit(failed ? 1 : 0);
})();
