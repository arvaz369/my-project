#!/usr/bin/env node
// Машинный пакет ДО любого показа автору и ДО любой выкладки (закон первой версии, правила 3 и 7).
// Ловит то, что автор не должен находить сам: длина экрана, слова на экран, горизонтальный вылет,
// битые и раздутые картинки, текст поверх картинки, ошибки консоли и битые запросы, видео без постера,
// ролики-петли без сторожа или играющие за экраном, декор поверх видео-плеера (15.10.2026).
// Режим «поменяй X = только X»: --snimok сохраняет отпечаток каждого экрана, --sverka показывает,
// какие экраны изменились, и валит проверку, если изменился экран вне списка --pravka.
//
// Запуск:
//   node pre-show-check.mjs <url|файл.html> [--out DIR] [--max-ekran 1.5] [--max-slov 60]
//        [--snimok DIR] [--sverka DIR --pravka id1,id2]
// Исключения по месту (решение автора, причина обязательна):
//   <section data-dlinniy-ok="причина">   экран длиннее предела, автор принял
//   <section data-mnogo-slov-ok="причина"> экран со словами сверх предела (FAQ, оферта)
// Код выхода: 0 = чисто или только предупреждения, 1 = есть FAIL (показ и выкладка запрещены), 2 = нет playwright
// Playwright ищется: $WEBSITE_PLAYWRIGHT_DIR -> node_modules вверх от файла -> npm root -g
import { createRequire } from 'module';
import { execSync } from 'child_process';
import fs from 'fs';
import path from 'path';
import crypto from 'crypto';

const argv = process.argv.slice(2);
const opt = (k, d) => { const i = argv.indexOf(k); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const VALUED = new Set(['--out', '--max-ekran', '--max-ekran-tel', '--max-slov', '--snimok', '--sverka', '--pravka', '--ves-kb', '--proshlye']);
const target = argv.find((a, i) => !a.startsWith('--') && !(i > 0 && VALUED.has(argv[i - 1])));
if (!target) { console.error('usage: pre-show-check.mjs <url|file> [--out DIR] [--max-ekran 1.5] [--max-slov 60] [--snimok DIR] [--sverka DIR --pravka ids]'); process.exit(2); }
const isUrl = /^https?:\/\//.test(target);
const absFile = isUrl ? null : path.resolve(target);
// файл открываем через свой локальный сервер, а не file://: браузер для file:// режет шрифты и модули (ложный брак)
import http from 'http';
let server = null, url = target;
if (!isUrl) {
  const root = path.dirname(absFile);
  const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
    '.webp': 'image/webp', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2',
    '.mp4': 'video/mp4', '.glb': 'model/gltf-binary', '.bin': 'application/octet-stream', '.ico': 'image/x-icon' };
  server = http.createServer((req, res) => {
    try {
      const p = decodeURIComponent((req.url || '/').split('?')[0].split('#')[0]);
      let f = path.join(root, p.endsWith('/') ? p + 'index.html' : p);
      if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
      const st = fs.statSync(f), type = TYPES[path.extname(f).toLowerCase()] || 'application/octet-stream';
      const range = req.headers.range;
      if (range) { const m = /bytes=(\d*)-(\d*)/.exec(range); const a = m && m[1] ? +m[1] : 0, b = m && m[2] ? +m[2] : st.size - 1;
        res.writeHead(206, { 'Content-Type': type, 'Content-Range': `bytes ${a}-${b}/${st.size}`, 'Accept-Ranges': 'bytes', 'Content-Length': b - a + 1 });
        return fs.createReadStream(f, { start: a, end: b }).pipe(res); }
      res.writeHead(200, { 'Content-Type': type, 'Content-Length': st.size, 'Accept-Ranges': 'bytes' }); fs.createReadStream(f).pipe(res);
    } catch { res.writeHead(500); res.end(); }
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  url = `http://127.0.0.1:${server.address().port}/${path.basename(absFile)}`;
}
const OUT = path.resolve(opt('--out', path.join(isUrl ? process.cwd() : path.dirname(absFile), '_pre-show')));
const MAX_EKRAN = parseFloat(opt('--max-ekran', '1.5'));          // монитор: правило «экран не длиннее 1-1,5 высоты»
const MAX_EKRAN_TEL = parseFloat(opt('--max-ekran-tel', '3'));     // телефон: колонки встают друг под друга, предел мягче
const VES_KB = parseInt(opt('--ves-kb', '500'), 10);               // вес первого экрана на телефоне (до load), КБ
const STROGO = argv.includes('--strogo');                          // застывший кадр и вес = FAIL, а не предупреждение
const POSLE = argv.includes('--posle-vykladki');                   // бой: 3D-холсты крутятся, видео играют
// личный пакет автора (если есть): уровень движения и прошлые сайты. Нет файла = молчаливый пропуск
function ownerPack() {
  const p = process.env.WEBSITE_OWNER_PACK || path.join(process.env.HOME || process.env.USERPROFILE || '', '.business/config/website/owner-pack.yml');
  const o = { zhivoy: false, proshlye: [] };
  try {
    const t = fs.readFileSync(p, 'utf8');
    o.zhivoy = /^uroven_dvizheniya:\s*"?zhivoy/m.test(t);
    const m = t.match(/^proshlye_sayty:\s*\n((?:\s+-\s+.*\n?)+)/m);
    if (m) o.proshlye = m[1].split('\n').map(l => l.replace(/^\s*-\s*/, '').replace(/\s+#.*$/, '').replace(/["']/g, '').trim()).filter(Boolean);
  } catch {}
  return o;
}
const OP = ownerPack();
// ярус экрана из манифеста идеи refs/<id>/_manifest.json: служебный экран (FAQ, оферта, подвал) не обязан двигаться и держать 60 слов
function yarusOf(id) {
  if (!absFile) return '';
  try { return JSON.parse(fs.readFileSync(path.join(path.dirname(absFile), 'refs', id, '_manifest.json'), 'utf8')).yarus || ''; } catch { return ''; }
}
const ZHIVOY = argv.includes('--zhivoy') || OP.zhivoy;
const PROSHLYE = (opt('--proshlye', '') ? opt('--proshlye', '').split(',') : OP.proshlye).map(s => s.trim()).filter(Boolean);

const MAX_SLOV = parseInt(opt('--max-slov', '60'), 10);
const SNIMOK = opt('--snimok', null), SVERKA = opt('--sverka', null);
const PRAVKA = (opt('--pravka', '') || '').split(',').map(s => s.trim()).filter(Boolean);
fs.mkdirSync(OUT, { recursive: true });

function findPlaywright() {
  const cands = [];
  if (process.env.WEBSITE_PLAYWRIGHT_DIR) cands.push(process.env.WEBSITE_PLAYWRIGHT_DIR);
  if (absFile) { let d = path.dirname(absFile); for (let i = 0; i < 8; i++) { cands.push(path.join(d, 'node_modules')); d = path.dirname(d); } }
  try { cands.push(execSync('npm root -g', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim()); } catch {}
  for (const c of cands) {
    try { if (fs.existsSync(path.join(c, 'playwright'))) return createRequire(path.join(c, 'x.js'))('playwright'); } catch {}
  }
  return null;
}
const pw = findPlaywright();
if (!pw) { console.error('нет playwright: задай WEBSITE_PLAYWRIGHT_DIR=<папка node_modules с playwright>'); process.exit(2); }

const VIEWS = [
  { tag: 'tel', w: 390, h: 844, dpr: 3, mobile: true },
  { tag: 'pk', w: 1440, h: 900, dpr: 2, mobile: false },
  { tag: 'big', w: 1728, h: 1117, dpr: 1, mobile: false },
];
const fails = [], warns = [], shots = [];
const F = (v, m) => fails.push(`[${v}] ${m}`), W = (v, m) => warns.push(`[${v}] ${m}`);
const dHashes = [];   // отпечатки экранов текущей страницы для сверки с прошлыми сайтами
const W2 = (v, m) => (STROGO ? F(v, m) : W(v, m));

const browser = await pw.chromium.launch();
let fingerprint = null;
for (const V of VIEWS) {
  const ctx = await browser.newContext({ viewport: { width: V.w, height: V.h }, deviceScaleFactor: V.dpr, isMobile: V.mobile, hasTouch: V.mobile });
  const page = await ctx.newPage();
  const cons = [], bad = [];
  // ошибки чужих фреймов (форма оплаты, виджеты) не наши: судим только свою страницу
  page.on('console', m => { if (m.type() !== 'error') return; const lu = (m.location() || {}).url || ''; if (lu && !lu.startsWith('file:') && origin && !lu.startsWith(origin)) return; cons.push(m.text().slice(0, 160)); });
  page.on('pageerror', e => cons.push('pageerror: ' + String(e.message).slice(0, 160)));
  const origin = new URL(url).origin;
  page.on('response', r => { const u = r.url(); if (r.status() >= 400 && (!origin || u.startsWith(origin) || u.startsWith('file:'))) bad.push(r.status() + ' ' + u.slice(0, 140)); });
  // прерванный запрос (видео ушло с экрана, браузер отменил докачку) браком не считается
  page.on('requestfailed', r => { const u = r.url(), why = (r.failure() || {}).errorText || ''; if (/ERR_ABORTED|aborted/i.test(why)) return; if (u.startsWith('file:') || (origin && u.startsWith(origin))) bad.push('FAIL ' + why + ' ' + u.slice(0, 140)); });
  try { await page.goto(url, { waitUntil: 'load', timeout: 60000 }); } catch (e) { F(V.tag, 'страница не открылась: ' + e.message.slice(0, 100)); await ctx.close(); continue; }
  await page.waitForTimeout(1200);
  if (V.mobile) {
    // вес первого экрана: всё, что скачано до load + 1 с, до прокрутки (локальный сервер отдаёт без сжатия: HTML тяжелее, чем на бою)
    const kb = await page.evaluate(() => { const nav = performance.getEntriesByType('navigation')[0] || {}; const end = (nav.loadEventEnd || performance.now());   // до load: то, что держит первый показ (отложенное после load не считаем)
      let b = nav.transferSize || nav.encodedBodySize || 0; for (const r of performance.getEntriesByType('resource')) if (r.startTime <= end) b += r.transferSize || r.encodedBodySize || 0; return Math.round(b / 1024); });
    if (kb > VES_KB) W2(V.tag, `первый экран весит ${kb} КБ (норма ${VES_KB}): пережать картинки под показ, отложить тяжёлое до прокрутки`);
  }
  // пролистать всю страницу как человек: ленивые картинки и видео грузятся
  const H = await page.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y < H; y += Math.round(V.h * 0.7)) { await page.evaluate(yy => scrollTo(0, yy), y); await page.waitForTimeout(160); }
  await page.waitForTimeout(1500);
  // конечные анимации и переходы доигрывают до замера (снимок посреди перехода цвета выглядит браком, пилот 08.10)
  await page.evaluate(() => Promise.race([Promise.all(document.getAnimations().filter(a => { const t = a.effect && a.effect.getComputedTiming && a.effect.getComputedTiming(); return t && isFinite(t.endTime); }).map(a => a.finished.catch(() => {}))), new Promise(r => setTimeout(r, 4000))])).catch(() => {});
  // медленная сеть (бой через CDN, плохой канал): ждём догрузки картинок до 25 с, браком считаем только то, что так и не загрузилось
  await page.waitForFunction(() => [...document.images].every(im => { const b = im.getBoundingClientRect(); return b.width < 2 || !im.getAttribute('src') && !im.currentSrc || im.complete; }), null, { timeout: 25000 }).catch(() => {});
  const r = await page.evaluate(({ MAX_EKRAN, MAX_SLOV }) => {
    // ширину окна берём от clientWidth/visualViewport: в режиме телефона innerWidth растягивается до ширины содержимого и вылет всегда 0 (слепое пятно, пилот 08.10)
    const vw = Math.min(document.documentElement.clientWidth || innerWidth, (window.visualViewport && visualViewport.width) || innerWidth), vh = innerHeight, out = { secs: [], overflow: 0, imgs: [], videos: [], overlaps: [], vylezli: [], razryv: [] };
    // отпечаток экрана: только текст и структура, без классов состояния, стилей и служебных атрибутов
    function norm(el) { const c = el.cloneNode(true); c.querySelectorAll('*').forEach(n => { [...n.attributes].forEach(a => { if (!/^(id|href|alt)$/.test(a.name)) n.removeAttribute(a.name); }); });
      [...c.attributes].forEach(a => { if (a.name !== 'id') c.removeAttribute(a.name); }); return c.outerHTML.replace(/\s+/g, ' '); }
    window.__normSec = () => [...document.querySelectorAll('body > section, body > main > section, body > header')].map(s => [s.id || (s.className || '').toString().split(' ')[0], norm(s)]);
    out.overflow = document.documentElement.scrollWidth - vw;
    // текст за краем окна и разорванные слова: плакатные заголовки, кнопки, крупный текст
    const big = [...document.querySelectorAll('h1,h2,h3,.go,button,a,summary,strong,b,p,li,small,span')].filter(e => e.offsetParent && (e.innerText || '').trim() && !e.closest('[aria-hidden="true"]'));
    for (const e of big) {
      const b = e.getBoundingClientRect(); if (b.width < 4) continue;
      const cs = getComputedStyle(e); const hiddenParent = (() => { let p = e.parentElement; while (p && p !== document.body) { const c = getComputedStyle(p); if (/(hidden|clip|auto|scroll)/.test(c.overflowX)) return p; p = p.parentElement; } return null; })();
      if (!hiddenParent && (b.right > vw + 1 || b.left < -1)) out.vylezli.push((e.innerText || '').trim().slice(0, 40) + ` (${Math.round(b.left)}..${Math.round(b.right)} при окне ${vw})`);
      const korotkiy = (e.innerText || '').trim().length <= 90;
      if (/^H[1-3]$/.test(e.tagName) || e.matches('.go,button,summary') || (e.tagName === 'LI' && korotkiy)) {
        // слово разорвано: одно слово занимает больше одной строки
        const walker = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let tn;
        while ((tn = walker.nextNode())) {
          const re = /[^\s\u00a0]+/g; let m;
          while ((m = re.exec(tn.data))) {
            if (m[0].length < 4) continue;
            const r = document.createRange(); r.setStart(tn, m.index); r.setEnd(tn, m.index + m[0].length);
            const rows = new Set([...r.getClientRects()].filter(x => x.width > 1).map(x => Math.round(x.top)));
            if (rows.size > 1) out.razryv.push(m[0].slice(0, 30));
          }
        }
      }
    }
    const secs = [...document.querySelectorAll('body > section, body > main > section, body > header')];
    for (const s of secs) {
      const id = s.id || (s.className || '').toString().split(' ')[0] || s.tagName.toLowerCase();
      const words = (s.innerText || '').split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w)).length;
      out.secs.push({ id, h: s.offsetHeight, ratio: +(s.offsetHeight / vh).toFixed(2), words,
        dlinniyOk: s.getAttribute('data-dlinniy-ok'), slovaOk: s.getAttribute('data-mnogo-slov-ok'),
        html: norm(s) });
    }
    for (const im of document.images) {
      const b = im.getBoundingClientRect(); if (b.width < 2) continue;
      const vis = getComputedStyle(im).visibility !== 'hidden' && getComputedStyle(im).display !== 'none';
      // ленивая картинка за краем окна (бегущая лента) ещё не обязана загрузиться: это не брак
      const offX = b.right < 0 || b.left > vw;
      if (!(im.complete && im.naturalWidth > 0) && im.loading === 'lazy' && offX) continue;
      out.imgs.push({ src: (im.currentSrc || im.src).split('/').slice(-2).join('/'), ok: im.complete && im.naturalWidth > 0, nw: im.naturalWidth, w: Math.round(b.width), vis });
    }
    out.phones = [...document.querySelectorAll('.phone, [data-telefon]')].map(e => { const b = e.getBoundingClientRect(); return b.width > 40 && b.height > 40 && getComputedStyle(e).visibility !== 'hidden' ? { cls: (e.className || '').toString().slice(0, 40), r: +(b.height / b.width).toFixed(2) } : null; }).filter(Boolean);
    for (const v of document.querySelectorAll('video')) out.videos.push({ src: (v.currentSrc || v.getAttribute('src') || '').split('/').pop(), poster: !!(v.getAttribute('poster') || v.dataset.poster) });
    // текст поверх картинки: блок текста пересекает видимую картинку того же экрана больше чем на 25% своей площади
    const textEls = [...document.querySelectorAll('h1,h2,h3,p,.sub,.lead')].filter(e => e.offsetParent && (e.innerText || '').trim().length > 3);
    const pics = [...document.querySelectorAll('img,video,canvas')].filter(e => { const b = e.getBoundingClientRect(); return b.width > 60 && b.height > 60 && getComputedStyle(e).visibility !== 'hidden'; });
    for (const t of textEls) {
      const a = t.getBoundingClientRect(); if (a.width * a.height < 200) continue;
      for (const p of pics) {
        if (p.contains(t) || t.contains(p)) continue;
        const b = p.getBoundingClientRect();
        const ix = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left)), iy = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
        if (ix * iy > 0.25 * a.width * a.height) { out.overlaps.push((t.innerText || '').trim().slice(0, 50) + ' ↔ ' + (p.currentSrc || p.src || p.tagName).toString().split('/').pop().slice(0, 40)); break; }
      }
    }
    // столкновение букв соседних строк: надстрочный знак (Й, Ё) следующей строки врезается в выносной элемент предыдущей (пилот 08.10)
    out.stolk = []; out.visyak = [];
    const cv = document.createElement('canvas').getContext('2d');
    for (const e of document.querySelectorAll('h1,h2,h3,.go,button,li')) {
      if (!e.offsetParent || !(e.innerText || '').trim()) continue;
      const cs = getComputedStyle(e), fs = parseFloat(cs.fontSize); if (!fs) continue;
      const lh = cs.lineHeight === 'normal' ? fs * 1.2 : parseFloat(cs.lineHeight);
      const rows = [...new Set([...(() => { const r = document.createRange(); r.selectNodeContents(e); return r.getClientRects(); })()].filter(x => x.width > 1).map(x => Math.round(x.top)))];
      if (rows.length < 2) continue;
      const txt = (e.innerText || '');
      cv.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
      const up = cv.measureText(txt.toUpperCase() === txt || cs.textTransform === 'uppercase' ? 'ЙЁ' : 'йёЙЁ').actualBoundingBoxAscent;
      const down = cv.measureText(cs.textTransform === 'uppercase' ? 'ДЦЩ' : 'руфдщ').actualBoundingBoxDescent;
      const base = cv.measureText('Н').actualBoundingBoxAscent;
      // между базовыми линиями соседних строк = lh; надстрочник следующей строки поднимается на up, выносной предыдущей опускается на down
      // надстрочник опасен только со второй строки: ищем Й/Ё, стоящие ниже первой строки
      let nizhe = false;
      { const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let tn; const top0 = Math.min(...rows);
        while (!nizhe && (tn = w.nextNode())) { for (let i = 0; i < tn.data.length; i++) { if (!/[ЙЁйё]/.test(tn.data[i])) continue; const rr = document.createRange(); rr.setStart(tn, i); rr.setEnd(tn, i + 1); const b = rr.getBoundingClientRect(); if (b.width && Math.round(b.top) > top0 + 2) { nizhe = true; break; } } } }
      if (nizhe && up + down > lh + 0.5) out.stolk.push(txt.trim().slice(0, 40) + ` (интервал ${(lh / fs).toFixed(2)}, нужно ≥ ${((up + down) / fs).toFixed(2)})`);
      // висячее слово: последняя строка заголовка или пункта из одного короткого слова
      if (/^H[1-3]$/.test(e.tagName) || e.tagName === 'LI') {
        const r = document.createRange(); r.selectNodeContents(e); const rects = [...r.getClientRects()].filter(x => x.width > 1);
        const last = Math.max(...rects.map(x => Math.round(x.top))); const lastW = rects.filter(x => Math.round(x.top) === last).reduce((a, x) => a + x.width, 0);
        const words = txt.trim().split(/\s+/); if (words.length >= 3 && lastW < e.getBoundingClientRect().width * 0.2) out.visyak.push(txt.trim().slice(0, 40) + ` (последняя строка «${words[words.length - 1].slice(0, 15)}»)`);
      }
    }
    return out;
  }, { MAX_EKRAN, MAX_SLOV });
  if (r.overflow > 1) F(V.tag, `горизонтальный вылет ${r.overflow}px`);
  for (const t of [...new Set(r.vylezli)].slice(0, 12)) F(V.tag, `текст за краем окна: ${t}`);
  for (const w of [...new Set(r.razryv)].slice(0, 12)) F(V.tag, `слово разорвано по буквам: «${w}»`);
  for (const t of [...new Set(r.stolk)].slice(0, 8)) F(V.tag, `буквы соседних строк налезают: ${t}`);
  for (const t of [...new Set(r.visyak)].slice(0, 8)) W(V.tag, `висячее слово в конце: ${t}`);
  for (const s of r.secs) {
    const lim = V.mobile ? MAX_EKRAN_TEL : MAX_EKRAN;
    if (s.ratio > lim && !s.dlinniyOk) F(V.tag, `экран «${s.id}» = ${s.ratio} высоты окна (предел ${lim}); сократи или запиши решение автора data-dlinniy-ok`);
    if (V.tag === 'pk' && s.words > MAX_SLOV && !s.slovaOk && yarusOf(s.id) !== 'sluzhebnyi') W(V.tag, `экран «${s.id}»: ${s.words} слов (предел ${MAX_SLOV}); плакат 3-5 слов + строка, остальное в объект`);
  }
  for (const im of r.imgs) {
    if (!im.ok && im.vis) F(V.tag, `картинка не загрузилась: ${im.src}`);
    else if (im.ok && im.nw > im.w * V.dpr * 2.5 && im.nw > 600) W(V.tag, `картинка ${im.src} ${im.nw}px при показе ${im.w}px x${V.dpr}: пережать под показ`);
  }
  for (const v of r.videos) if (!v.poster) W(V.tag, `видео без постера (белый кадр до загрузки): ${v.src}`);
  for (const ph of (r.phones || [])) if (Math.abs(ph.r - 19.5 / 9) / (19.5 / 9) > 0.1) W(V.tag, `телефон «${ph.cls}» в пропорции 1:${ph.r}, а iPhone 1:2.17: сжат или растянут`);
  for (const o of r.overlaps) W(V.tag, `текст поверх картинки: ${o}`);
  for (const c of [...new Set(cons)]) F(V.tag, `ошибка консоли: ${c}`);
  for (const b of [...new Set(bad)]) F(V.tag, `битый запрос: ${b}`);
  // снимки каждого экрана для глаз (смотреть ДО показа, не после)
  for (const s of r.secs) {
    const el = await page.$(`[id="${s.id}"]`).catch(() => null) || await page.$(`body > section.${s.id}`).catch(() => null);
    const file = path.join(OUT, `${V.tag}-${s.id}.png`);
    try { if (el) { await el.scrollIntoViewIfNeeded(); await page.waitForTimeout(500); const a = await page.screenshot(); await el.screenshot({ path: file, timeout: 20000 }).catch(() => page.screenshot({ path: file })); shots.push(file);
      if (V.tag === 'pk') {
        dHashes.push({ id: s.id, b64: a.toString('base64') });
        const statOk = await el.getAttribute('data-statichno-ok');
        if (ZHIVOY && !statOk && yarusOf(s.id) !== 'sluzhebnyi') { await page.waitForTimeout(3000); const b = await page.screenshot(); if (Buffer.compare(a, b) === 0) W2(V.tag, `экран «${s.id}» стоит 3 с без движения (уровень движения «живой»): объект должен делать действие, или решение автора data-statichno-ok`); }
      } } } catch {}
  }
  if (POSLE && V.tag === 'pk') {
    for (const c of await page.$$('canvas')) {
      try { await c.scrollIntoViewIfNeeded(); const box = await c.boundingBox(); if (!box || box.width < 80) continue;
        let moved = false; for (let i = 0; i < 12 && !moved; i++) { await page.waitForTimeout(1000); const a = await c.screenshot(); await page.waitForTimeout(800); const b = await c.screenshot(); moved = Buffer.compare(a, b) !== 0; }
        if (!moved) F(V.tag, '3D/холст на бою стоит (два кадра одинаковые 12 с подряд)'); } catch {}
    }
    for (const v of await page.$$('video[autoplay], video[data-ap]')) {
      try { await v.scrollIntoViewIfNeeded(); await page.waitForTimeout(2500); const t1 = await v.evaluate(e => e.currentTime); await page.waitForTimeout(1500); const t2 = await v.evaluate(e => e.currentTime);
        if (!(t2 > t1)) W(V.tag, 'видео-петля на бою не играет: ' + ((await v.getAttribute('src')) || '').split('/').pop()); } catch {}
    }
  }
  if (V.tag === 'pk') {
    // живые экраны (отсчёт, автолистание) меняются сами: второй снимок через 2,5 с, у таких экранов сравниваем текст без цифр
    await page.waitForTimeout(2500);
    const again = Object.fromEntries(await page.evaluate(() => window.__normSec()));
    const h = t => crypto.createHash('sha1').update(t).digest('hex').slice(0, 12);
    fingerprint = Object.fromEntries(r.secs.map(s => { const live = again[s.id] !== undefined && again[s.id] !== s.html; return [s.id, live ? 'live:' + h(s.html.replace(/>[^<]*</g, '><').replace(/<(svg|video|canvas)[\s\S]*?<\/\1>/g, '')) : h(s.html)]; }));
    // живой экран сравнивается по структуре (теги), его текст меняется сам: правку текста в нём проверяй глазами по снимкам
  }
  await ctx.close();
}
if (PROSHLYE.length && dHashes.length) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } }); const page = await ctx.newPage();
  await page.goto('about:blank');
  const hashOf = async b64 => page.evaluate(async b => { const im = new Image(); im.src = 'data:image/png;base64,' + b; await im.decode(); const c = document.createElement('canvas'); c.width = 9; c.height = 8;
    const x = c.getContext('2d'); x.drawImage(im, 0, 0, 9, 8); const d = x.getImageData(0, 0, 9, 8).data; let bits = '';
    for (let y = 0; y < 8; y++) for (let i = 0; i < 8; i++) { const p = (y * 9 + i) * 4, q = p + 4; bits += (d[p] + d[p + 1] + d[p + 2]) > (d[q] + d[q + 1] + d[q + 2]) ? '1' : '0'; } return bits; }, b64);
  const mine = []; for (const h of dHashes) mine.push({ id: h.id, bits: await hashOf(h.b64) });
  for (const u of PROSHLYE) {
    try {
      const pp = await ctx.newPage();
      const loc = !/^https?:/.test(u), fpath = loc ? u.replace(/^~/, process.env.HOME || process.env.USERPROFILE || '') : null;
      if (loc) { const html = fs.readFileSync(fpath, 'utf8'); const base = (html.match(/<link rel="canonical" href="([^"]+)"/) || [])[1] || 'about:blank';
        // копию открываем без сетевого ожидания: скрипты счётчиков и виджетов прошлого сайта блокируем, картинки берём с домена
        await pp.route('**/*', r => { const t = r.request().resourceType(); return (t === 'script' || t === 'media' || t === 'font') ? r.abort() : r.continue(); });
        await pp.setContent(html.replace(/<head>/i, `<head><base href="${base}">`), { waitUntil: 'domcontentloaded', timeout: 20000 }).catch(() => {}); }
      else await pp.goto(u, { waitUntil: 'load', timeout: 45000 });
      await pp.waitForTimeout(1500);
      // прошлый сайт переадресует на проверяемую страницу (старый адрес ведёт на новый): сравнивать не с чем
      const fin = pp.url().split('#')[0].split('?')[0].replace(/\/$/, ''), me = url.split('#')[0].split('?')[0].replace(/\/$/, '').replace(/\/index\.html$/, '');
      if (loc) {} else if (!isUrl || fin === me || (isUrl && new URL(fin).pathname === new URL(me).pathname && new URL(fin).host === new URL(me).host)) {
        if (fin === me || pp.url() !== u) { W('клон', `прошлый сайт ${u} переадресует на ${pp.url()}: не сравниваю; укажи сохранённую копию прошлого сайта`); await pp.close(); continue; }
      }
      const HH = await pp.evaluate(() => document.documentElement.scrollHeight);
      const t0k = Date.now();
      for (let y = 0, k = 0; y < HH && k < 12 && Date.now() - t0k < 60000; y += 900, k++) {
        await pp.evaluate(yy => scrollTo(0, yy), y); await pp.waitForTimeout(700); const bits = await hashOf((await pp.screenshot({ timeout: 10000 })).toString('base64'));
        const ones = [...bits].filter(x => x === '1').length; if (ones < 14 || ones > 50) continue;   // тёмный ровный кадр без деталей: отпечаток пустой, сравнивать нечего
        for (const m of mine) { const mo = [...m.bits].filter(x => x === '1').length; if (mo < 14 || mo > 50) continue; let d = 0; for (let i = 0; i < 64; i++) if (m.bits[i] !== bits[i]) d++; if (d <= 6) W('клон', `экран «${m.id}» похож на прошлый сайт ${u} (место ${k + 1}, расстояние ${d}/64): проверь, не повтор ли раскладки`); }
      }
      await pp.close();
    } catch (e) { W('клон', `прошлый сайт ${u} не открылся для сверки: ${String(e.message).slice(0, 60)}`); }
  }
  await ctx.close();
}
// ролики-петли и декор поверх видео (15.10.2026, длинная продающая страница). Прецеденты: (1) петли стартовали в экране
// и не останавливались, к концу страницы телефон декодировал 12 роликов разом, кадры 122 -> 32; (2) обложка ставилась
// за 229px до экрана, человек видел пустые коробки; (3) декоративные человечки стояли поверх нижних углов VSL и закрывали
// кнопку «на весь экран» и перемотку. Слово владельца: «чтобы в будущем у нас таких проблем не было нигде».
// Лечение одно на все сайты: сторож роликов references/storozh-rolikov.js вставлен в страницу (если сервер сайта
// вставляет его же во все страницы, повторный запуск гасит флаг window.__vpzd).
{
  const V = VIEWS.find(v => v.mobile) || VIEWS[0];
  const ctx = await browser.newContext({ viewport: { width: V.w, height: V.h }, deviceScaleFactor: V.dpr, isMobile: true, hasTouch: true });
  const page = await ctx.newPage();
  try {
    await page.goto(url, { waitUntil: 'load', timeout: 60000 }); await page.waitForTimeout(800);
    await page.evaluate(() => { document.documentElement.style.scrollBehavior = 'auto'; if (document.body) document.body.style.scrollBehavior = 'auto'; });
    const st = await page.evaluate(() => { const ml = v => (v.muted || v.defaultMuted || v.hasAttribute('muted')) && !v.controls;
      const loops = [...document.querySelectorAll('video')].filter(v => ml(v) && (v.loop || v.autoplay || v.hasAttribute('data-auto') || v.hasAttribute('data-ap')));
      return { petli: loops.length, storozh: document.documentElement.outerHTML.includes('__vpzd') }; });
    if (st.petli >= 2 && !st.storozh) F('roliki', `на странице ${st.petli} беззвучных роликов-петель без сторожа: за экраном они играют дальше и телефон лагает при скролле. Вставь перед </body> <script> из ~/.claude/skills/website/references/storozh-rolikov.js (пауза за экраном, обложка заранее)`);
    if (st.petli) {
      const H = await page.evaluate(() => document.documentElement.scrollHeight); let hudshee = { n: 0, gde: '' };
      for (let y = 0, k = 0; y < H && k < 60; y += Math.round(V.h * 0.8), k++) {
        await page.evaluate(yy => scrollTo(0, yy), y); await page.waitForTimeout(450);
        const r = await page.evaluate(() => { const ml = v => (v.muted || v.defaultMuted || v.hasAttribute('muted')) && !v.controls, vh = innerHeight;
          const za = [...document.querySelectorAll('video')].filter(v => { if (!ml(v) || v.paused) return false; const b = v.getBoundingClientRect(); return b.bottom < -vh || b.top > 2 * vh; });
          return { n: za.length, src: za.slice(0, 4).map(v => (v.currentSrc || '').split('/').pop().split('?')[0]).join(', ') }; });
        if (r.n > hudshee.n) hudshee = { n: r.n, gde: `${y}px: ${r.src}` };
      }
      if (hudshee.n > 0) F('roliki', `за экраном (дальше экрана от видимой части) играют беззвучные петли: ${hudshee.n} на ${hudshee.gde}. Ролик за экраном ставится на паузу (сторож references/storozh-rolikov.js)`);
    }
    // декор поверх видео-плеера: точки сетки внутри видео должны попадать в сам плеер (видео, обложка, кнопки плеера).
    // Элемент плеера целиком внутри рамки видео; то, что торчит за рамку и лежит сверху, = декор (человечки 15.10)
    const big = await page.$$eval('video', vs => vs.map((v, i) => { const b = v.getBoundingClientRect(); return b.width >= 200 && getComputedStyle(v).display !== 'none' ? i : -1; }).filter(i => i >= 0));
    for (const i of big.slice(0, 12)) {
      const r = await page.evaluate(async i => { const v = document.querySelectorAll('video')[i]; let b = v.getBoundingClientRect();
        scrollTo(0, scrollY + b.top - Math.max(0, (innerHeight - b.height) / 2)); await new Promise(res => setTimeout(res, 350)); b = v.getBoundingClientRect();
        let box = v; while (box.parentElement && box.parentElement !== document.body) { const pb = box.parentElement.getBoundingClientRect(); if (Math.abs(pb.left - b.left) > 6 || Math.abs(pb.right - b.right) > 6 || Math.abs(pb.top - b.top) > 6 || Math.abs(pb.bottom - b.bottom) > 6) break; box = box.parentElement; }
        const nevidim = e => { for (; e && e !== document.body; e = e.parentElement) { const c = getComputedStyle(e); if (+c.opacity < 0.05 || c.visibility === 'hidden') return true; } return false; };
        const fixed = e => { for (; e && e !== document.body; e = e.parentElement) { const p = getComputedStyle(e).position; if (p === 'fixed' || p === 'sticky') return true; } return false; };
        // декор с pointer-events:none точка «не видит», а глаз видит: на время замера нажимаемо всё
        const pe = document.createElement('style'); pe.textContent = '*,*::before,*::after{pointer-events:auto!important}'; document.head.appendChild(pe);
        const hits = []; for (const fx of [0.06, 0.3, 0.5, 0.7, 0.94]) for (const fy of [0.12, 0.5, 0.92]) { const x = b.left + b.width * fx, y = b.top + b.height * fy; if (y < 0 || y > innerHeight) continue;
          const e = document.elementFromPoint(x, y); if (!e || fixed(e) || nevidim(e)) continue; const eb = e.getBoundingClientRect(); const vnutri = eb.left >= b.left - 4 && eb.right <= b.right + 4 && eb.top >= b.top - 4 && eb.bottom <= b.bottom + 4; if (box.contains(e) && vnutri) continue; hits.push((e.tagName + '.' + String(e.className || '').split(' ')[0]).slice(0, 40) + (fy > 0.8 ? ' (низ: кнопки плеера)' : '')); }
        pe.remove();
        return { hits, id: v.id || v.getAttribute('aria-label') || (v.currentSrc || v.dataset.src || '').split('/').pop() }; }, i);
      if (r.hits.length) F('video-dekor', `поверх видео «${r.id}» лежит чужой элемент (${[...new Set(r.hits)].slice(0, 3).join(', ')}): декор закрывает картинку или кнопки плеера. Декор ставится ЗА рамку (z-index ниже плеера) или вне её`);
    }
  } catch (e) { W('roliki', 'проверка роликов не прошла: ' + String(e.message).slice(0, 80)); }
  await ctx.close();
}
// телефон на медленной сети (13.10.2026): картинки и видео не отдаются вовсе, страница обязана остаться шириной экрана.
// Прецедент: Концентрат на LTE уезжал вширь на 804 px (коробка картинки экрана профиля 1170 px до её догрузки), заголовок
// резался; все проверки выше меряют вылет ПОСЛЕ догрузки картинок и этого не видят. Слово владельца: «чтобы никогда не повторилось, нигде»
{
  const V = VIEWS.find(v => v.mobile) || VIEWS[0];
  const ctx = await browser.newContext({ viewport: { width: V.w, height: V.h }, deviceScaleFactor: V.dpr, isMobile: true, hasTouch: true });
  await ctx.route(() => true, r => { const t = r.request().resourceType(); if (t === 'image' || t === 'media') return; r.continue(); });
  const page = await ctx.newPage();
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 }); await page.waitForTimeout(1200);
    const r = await page.evaluate(() => { const vw = document.documentElement.clientWidth, docW = Math.max(document.documentElement.scrollWidth, document.body ? document.body.scrollWidth : 0), out = [];
      if (docW > vw + 1) for (const e of document.querySelectorAll('body *')) { const b = e.getBoundingClientRect(); if (b.right > vw + 2 && b.width > 0) { out.push(`${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\s+/)[0] : ''} ${Math.round(b.right)}px`); if (out.length >= 4) break; } }
      return { vylet: docW - vw, out }; });
    if (r.vylet > 1) F('tel-medlenno', `страница шире телефона на ${r.vylet}px, пока картинки не догрузились (на слабой сети человек видит это): ${r.out.join(', ')}. Коробка картинки или видео до загрузки не должна занимать место шире экрана (overflow:clip у контейнера, display:none до готовности)`);
  } catch (e) { W('tel-medlenno', 'страница без картинок не открылась: ' + String(e.message).slice(0, 80)); }
  await ctx.close();
}
await browser.close();
if (server) server.close();

if (SNIMOK && fingerprint) { fs.mkdirSync(SNIMOK, { recursive: true }); fs.writeFileSync(path.join(SNIMOK, 'otpechatok.json'), JSON.stringify(fingerprint, null, 1)); console.log('снимок экранов сохранён:', path.join(SNIMOK, 'otpechatok.json')); }
if (SVERKA && fingerprint) {
  try {
    const old = JSON.parse(fs.readFileSync(path.join(SVERKA, 'otpechatok.json'), 'utf8'));
    const changed = Object.keys(fingerprint).filter(k => old[k] && old[k] !== fingerprint[k] && !(String(old[k]).startsWith('live:') !== String(fingerprint[k]).startsWith('live:')));
    console.log('изменились экраны:', changed.join(', ') || 'ни один');
    const outside = changed.filter(k => !PRAVKA.includes(k));
    if (PRAVKA.length && outside.length) fails.push(`[правка] «поменяй X = только X»: изменились экраны вне правки: ${outside.join(', ')}`);
  } catch (e) { warns.push('[правка] нет снимка до правки: ' + e.message.slice(0, 80)); }
}
const rep = { url, fails, warns, shots, when: new Date().toISOString() };
fs.writeFileSync(path.join(OUT, 'pre-show.json'), JSON.stringify(rep, null, 1));
console.log(`pre-show: FAIL ${fails.length}, предупреждений ${warns.length}, снимков ${shots.length} -> ${OUT}`);
for (const f of fails) console.log('FAIL', f);
for (const w of warns.slice(0, 40)) console.log('WARN', w);
process.exit(fails.length ? 1 : 0);
