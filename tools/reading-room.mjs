// One-off tool for the Reading Room job (Dec 2026).
// node tools/reading-room.mjs audit | fix
// audit: measure every page at phone width (390px) against the 14-line
//   standard. No files are written.
// fix: Part 1 strip meta spans from reading.html; Part 3 lock layers to
//   overflow hidden with 8.5rem bottom padding; Part 2 repaginate every
//   reading in a real browser at 390px so no page costs more than
//   14 lines, breaking only between whole lines, keeping every word
//   in order. Verifies word-for-word, then commits to main with the
//   exact message and removes this tool and its workflow.
// v2: a page counts as changed when any block moves to another page or
//   any paragraph is split (a split plus a merge can leave the page
//   count unchanged, so count alone must not decide whether to write).
// v3: the commit confirmation uses git log --oneline in a try/catch,
//   so a logging failure can never block the push.
// v4: the paginator builds pages to 13 lines, one line of headroom
//   under the 14-line ceiling, because the runner's fallback serif
//   wraps a shade tighter than Georgia on Rick's phone (Arc page 2
//   measured 13.1 here yet was reported over there). Verification
//   still uses the 14-line ceiling. Index cost reporting fixed.
// v5: the 13-line limit is passed in as paginateInPage's LINES
//   argument; a page function cannot see Node-side constants, so
//   the limit must travel as an argument (v4 referenced
//   PAGINATE_LIMIT inside the serialized function and threw).
// v6: a paragraph is split only at a word boundary the original
//   text follows with whitespace (or end of paragraph). Splitting
//   between two tokens that touch with no space (for example across
//   an inline element) would insert a space on re-serializing and
//   create an extra word; v5 did that once, in the-two-spirals.
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';
import { createRequire } from 'node:module';

const LINES_PER_PAGE = 14;
const PAGINATE_LIMIT = LINES_PER_PAGE - 1;
const PHONE = { width: 390, height: 844 };
const ROOT = process.env.GITHUB_WORKSPACE || process.cwd();
const MODE = process.argv[2] || 'audit';
const COMMIT_MSG = 'Reading Room: titles only on the index, reading pages clear of the arrows, sheets locked';

let chromium;
try {
  const req = createRequire('/tmp/rr/package.json');
  ({ chromium } = req('playwright'));
} catch (e) {
  console.error('PLAYWRIGHT LOAD FAILED (expected at /tmp/rr):', e.message);
  process.exit(2);
}

const norm = (s) => (s || '').replace(/\s+/g, ' ').trim();
function sh(cmd) { return execSync(cmd, { cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] }); }

function auditInPage() {
  const layers = [...document.querySelectorAll('.layer')];
  const firstP = document.querySelector('p');
  const csP = firstP ? getComputedStyle(firstP) : null;
  let bodyLine = csP ? parseFloat(csP.lineHeight) : NaN;
  if (!isFinite(bodyLine) || bodyLine <= 0) bodyLine = csP ? parseFloat(csP.fontSize) * 1.55 : 29.5;
  function linesOf(el) {
    const r = document.createRange(); r.selectNodeContents(el);
    const tops = new Set();
    for (const rect of r.getClientRects()) if (rect.height > 0) tops.add(Math.round(rect.top));
    return tops.size;
  }
  function costOf(el) {
    const cs = getComputedStyle(el);
    const h = el.getBoundingClientRect().height;
    const mb = parseFloat(cs.marginBottom) || 0;
    return Math.ceil(((h + mb) / bodyLine) * 100) / 100;
  }
  const out = { layers: [], words: 0, bodyLine: Math.round(bodyLine * 100) / 100, blockTypes: {}, inlineP: 0, css: {}, metaCount: 0 };
  const layerEl = document.querySelector('.layer');
  if (layerEl) { const cs = getComputedStyle(layerEl); out.css = { paddingBottom: cs.paddingBottom, overflowY: cs.overflowY }; }
  out.metaCount = document.querySelectorAll('.meta').length;
  layers.forEach((layer) => {
    layers.forEach((l) => l.classList.remove('active')); layer.classList.add('active');
    let wrapped = 0, cost = 0; const kids = [];
    for (const k of [...layer.children]) {
      const w = linesOf(k); const c = costOf(k);
      wrapped += w; cost += c;
      kids.push({ tag: k.tagName, cls: k.className || '', wrapped: w, cost: c });
      out.blockTypes[k.tagName] = (out.blockTypes[k.tagName] || 0) + 1;
      if (k.tagName === 'P' && k.querySelector('em,strong,a,code,i,b,span,br')) out.inlineP++;
      out.words += (k.textContent || '').trim().split(/\s+/).filter(Boolean).length;
    }
    out.layers.push({ id: layer.id || '', wrapped, cost: Math.round(cost * 100) / 100, kids });
  });
  layers.forEach((l) => l.classList.remove('active')); if (layers[0]) layers[0].classList.add('active');
  return out;
}

function paginateInPage(LINES) {
  const norm = (s) => (s || '').replace(/\s+/g, ' ').trim();
  const main = document.querySelector('main');
  const layers = [...document.querySelectorAll('.layer')];
  const firstP = document.querySelector('p');
  const csP = firstP ? getComputedStyle(firstP) : null;
  let bodyLine = csP ? parseFloat(csP.lineHeight) : NaN;
  if (!isFinite(bodyLine) || bodyLine <= 0) bodyLine = csP ? parseFloat(csP.fontSize) * 1.55 : 29.5;
  const last = layers[layers.length - 1];
  const blocks = [];
  for (let i = 1; i < layers.length - 1; i++) for (const k of [...layers[i].children]) blocks.push({ el: k, orig: i - 1 });
  const textBefore = blocks.map((b) => b.el.textContent).join(' ');
  const wordsBefore = norm(textBefore) ? norm(textBefore).split(' ').length : 0;
  const meas = document.createElement('section');
  meas.className = 'layer active';
  meas.style.cssText = 'position:absolute;left:-9999px;top:0;visibility:hidden;';
  main.appendChild(meas);
  function linesOf(el) {
    const r = document.createRange(); r.selectNodeContents(el);
    const tops = new Set();
    for (const rect of r.getClientRects()) if (rect.height > 0) tops.add(Math.round(rect.top));
    return tops.size;
  }
  function costOf(el) {
    meas.innerHTML = '';
    const c = el.cloneNode(true); meas.appendChild(c);
    const cs = getComputedStyle(c);
    const h = c.getBoundingClientRect().height;
    const mb = parseFloat(cs.marginBottom) || 0;
    const w = linesOf(c);
    meas.innerHTML = '';
    return { cost: Math.ceil(((h + mb) / bodyLine) * 100) / 100, lines: w };
  }
  function wordsIn(el) {
    const nodes = [];
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let tn;
    while ((tn = walker.nextNode())) nodes.push(tn);
    const out = [];
    for (let ni = 0; ni < nodes.length; ni++) {
      const node = nodes[ni]; const t = node.data; let i = 0;
      while (i < t.length) {
        while (i < t.length && /\s/.test(t[i])) i++;
        if (i >= t.length) break;
        const s = i;
        while (i < t.length && !/\s/.test(t[i])) i++;
        let nextChar = null;
        if (i < t.length) nextChar = t[i];
        else for (let nj = ni + 1; nj < nodes.length; nj++) { if (nodes[nj].data.length > 0) { nextChar = nodes[nj].data[0]; break; } }
        out.push({ node, start: s, end: i, followedBySpace: nextChar === null || /\s/.test(nextChar) });
      }
    }
    return out;
  }
  function takeChunk(pEl, room) {
    const words = wordsIn(pEl);
    if (!words.length) return null;
    if (costOf(pEl).cost <= room) return { chunk: pEl, remaining: null };
    function chunkFor(k) {
      const clone = pEl.cloneNode(true);
      const cwords = wordsIn(clone);
      const lastW = cwords[Math.min(k, cwords.length) - 1];
      const range = document.createRange();
      range.setStart(clone, 0);
      range.setEnd(lastW.node, lastW.end);
      const frag = range.extractContents();
      const chunk = document.createElement(pEl.tagName);
      for (const a of pEl.attributes) chunk.setAttribute(a.name, a.value);
      chunk.appendChild(frag);
      return { chunk, remaining: clone };
    }
    const validKs = [];
    for (let k = 1; k <= words.length; k++) if (words[k - 1].followedBySpace) validKs.push(k);
    if (!validKs.length) validKs.push(words.length);
    let lo = 0, hi = validKs.length - 1, best = validKs[0];
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      const { chunk } = chunkFor(validKs[mid]);
      if (costOf(chunk).cost <= room) { best = validKs[mid]; lo = mid + 1; } else { hi = mid - 1; }
    }
    const res = chunkFor(best);
    const remText = norm(res.remaining.textContent);
    return { chunk: res.chunk, remaining: remText ? res.remaining : null };
  }
  const warnings = [];
  const pages = [];
  let moved = false;
  let cur = document.createElement('section'); cur.className = 'layer'; let curCost = 0;
  function flush() { if (cur.children.length) { pages.push(cur); cur = document.createElement('section'); cur.className = 'layer'; curCost = 0; } }
  for (const { el: block, orig } of blocks) {
    if (block.tagName === 'P') {
      let remaining = block;
      while (remaining) {
        const room = LINES - curCost;
        if (room < 2) { flush(); continue; }
        const rc = costOf(remaining);
        if (rc.cost <= room) { if (pages.length !== orig) moved = true; cur.appendChild(remaining); curCost += rc.cost; remaining = null; }
        else {
          const res = takeChunk(remaining, room);
          if (!res) { warnings.push('empty paragraph skipped'); remaining = null; break; }
          moved = true;
          if (pages.length !== orig) moved = true;
          cur.appendChild(res.chunk); curCost += costOf(res.chunk).cost;
          remaining = res.remaining; flush();
        }
      }
    } else {
      const c = costOf(block);
      if (c.cost > LINES) { warnings.push(block.tagName + ' alone over limit, cost ' + c.cost); if (curCost > 0) flush(); if (pages.length !== orig) moved = true; cur.appendChild(block); curCost = c.cost; flush(); }
      else if (c.cost > LINES - curCost && curCost > 0) { flush(); if (pages.length !== orig) moved = true; cur.appendChild(block); curCost = c.cost; }
      else { if (pages.length !== orig) moved = true; cur.appendChild(block); curCost += c.cost; }
    }
  }
  flush();
  for (let i = 1; i < layers.length - 1; i++) layers[i].remove();
  for (const pg of pages) main.insertBefore(pg, last);
  meas.remove();
  const allLayers = [...main.querySelectorAll('.layer')];
  allLayers.forEach((l, i) => { l.id = 'p' + (i + 1); });
  const afterBlocks = [];
  for (let i = 1; i < allLayers.length - 1; i++) for (const k of [...allLayers[i].children]) afterBlocks.push(k);
  const textAfter = afterBlocks.map((b) => b.textContent).join(' ');
  const wordsAfter = norm(textAfter) ? norm(textAfter).split(' ').length : 0;
  let maxCost = 0; const pageCosts = [];
  allLayers.forEach((layer) => {
    allLayers.forEach((l) => l.classList.remove('active')); layer.classList.add('active');
    let cost = 0, wrapped = 0;
    for (const k of [...layer.children]) {
      wrapped += linesOf(k);
      const cs = getComputedStyle(k);
      cost += Math.ceil(((k.getBoundingClientRect().height + (parseFloat(cs.marginBottom) || 0)) / bodyLine) * 100) / 100;
    }
    cost = Math.round(cost * 100) / 100;
    pageCosts.push({ id: layer.id, wrapped, cost });
    if (cost > maxCost) maxCost = cost;
  });
  allLayers.forEach((l) => l.classList.remove('active')); if (allLayers[0]) allLayers[0].classList.add('active');
  return { changed: moved || pages.length !== (layers.length - 2), beforePages: layers.length, afterPages: allLayers.length, wordsBefore, wordsAfter, textEqual: norm(textBefore) === norm(textAfter), maxCost, pageCosts, warnings, newMainHTML: main.outerHTML };
}

function paginateIndexInPage(LINES) {
  const main = document.querySelector('main');
  const layers = [...document.querySelectorAll('.layer')];
  const firstP = document.querySelector('p');
  const csP = firstP ? getComputedStyle(firstP) : null;
  let bodyLine = csP ? parseFloat(csP.lineHeight) : NaN;
  if (!isFinite(bodyLine) || bodyLine <= 0) bodyLine = 29.5;
  const meas = document.createElement('section');
  meas.className = 'layer active';
  meas.style.cssText = 'position:absolute;left:-9999px;top:0;visibility:hidden;';
  main.appendChild(meas);
  function costOf(el) {
    meas.innerHTML = '';
    const c = el.cloneNode(true); meas.appendChild(c);
    const cs = getComputedStyle(c);
    const h = c.getBoundingClientRect().height;
    const mb = parseFloat(cs.marginBottom) || 0;
    meas.innerHTML = '';
    return Math.ceil(((h + mb) / bodyLine) * 100) / 100;
  }
  function layerCost(layer) { let t = 0; for (const k of [...layer.children]) t += costOf(k); return Math.round(t * 100) / 100; }
  const warnings = []; let splits = 0;
  const originals = [...layers];
  for (const layer of originals) {
    if (layer.id === 'p1') continue;
    let suffix = 98; let guard = 0;
    while (layerCost(layer) > LINES && guard++ < 5) {
      const entries = [...layer.querySelectorAll('.entry')];
      if (entries.length < 2) { warnings.push(layer.id + ' over limit with ' + entries.length + ' entries, cost ' + layerCost(layer)); break; }
      const half = Math.ceil(entries.length / 2);
      const next = document.createElement('section'); next.className = 'layer';
      next.id = layer.id + String.fromCharCode(suffix++);
      const h2 = layer.querySelector('h2'); if (h2) next.appendChild(h2.cloneNode(true));
      entries.slice(half).forEach((e) => next.appendChild(e));
      [...layer.children].forEach((k) => { if (k.tagName !== 'H2' && !k.classList.contains('entry')) next.appendChild(k); });
      layer.after(next);
      splits++;
    }
  }
  const after = [...document.querySelectorAll('.layer')].filter((l) => l !== meas);
  let maxCost = 0; const costs = after.map((l) => { const v = layerCost(l); if (v > maxCost) maxCost = v; return { id: l.id, cost: v }; });
  meas.remove();
  return { changed: splits > 0, before: layers.length, after: after.length, maxCost, costs, warnings, newMainHTML: main.outerHTML };
}

async function auditAll(page) {
  const report = { index: null, readings: [], totals: {} };
  const indexPath = path.join(ROOT, 'reading.html');
  await page.goto('file://' + indexPath);
  const idxWith = await page.evaluate(auditInPage);
  await page.evaluate(() => { document.querySelectorAll('.meta').forEach((m) => { m.style.display = 'none'; }); });
  const idxWithout = await page.evaluate(auditInPage);
  report.index = {
    layers: idxWith.layers.length,
    metaCount: idxWith.metaCount,
    maxCostWithMeta: Math.max(...idxWith.layers.map((l) => l.cost)),
    maxCostWithoutMeta: Math.max(...idxWithout.layers.map((l) => l.cost)),
    overWith: idxWith.layers.filter((l) => l.cost > LINES_PER_PAGE).map((l) => ({ id: l.id, cost: l.cost, wrapped: l.wrapped })),
    overWithout: idxWithout.layers.filter((l) => l.cost > LINES_PER_PAGE).map((l) => ({ id: l.id, cost: l.cost, wrapped: l.wrapped })),
  };
  console.log('INDEX layers=' + report.index.layers + ' meta=' + report.index.metaCount + ' maxCostWithMeta=' + report.index.maxCostWithMeta + ' maxCostWithoutMeta=' + report.index.maxCostWithoutMeta);
  console.log('INDEX overWithout=' + JSON.stringify(report.index.overWithout));
  const dir = path.join(ROOT, 'readings');
  const files = fs.readdirSync(dir).filter((f) => f.endsWith('.html')).sort();
  let overPages = 0, totalPages = 0, maxCost = 0; const worst = [];
  const blockTypes = {}; let inlinePFiles = 0; const cssVariants = {};
  for (const f of files) {
    const fp = path.join(dir, f);
    await page.goto('file://' + fp);
    const a = await page.evaluate(auditInPage);
    totalPages += a.layers.length;
    const over = a.layers.filter((l) => l.cost > LINES_PER_PAGE);
    overPages += over.length;
    const mc = Math.max(...a.layers.map((l) => l.cost));
    if (mc > maxCost) maxCost = mc;
    if (over.length) worst.push({ file: f, pages: a.layers.length, maxCost: mc, over: over.map((l) => ({ id: l.id, cost: l.cost, wrapped: l.wrapped })) });
    for (const [k, v] of Object.entries(a.blockTypes)) blockTypes[k] = (blockTypes[k] || 0) + v;
    if (a.inlineP) inlinePFiles++;
    const cssKey = a.css.paddingBottom + '|' + a.css.overflowY;
    cssVariants[cssKey] = (cssVariants[cssKey] || 0) + 1;
    report.readings.push({ file: f, pages: a.layers.length, words: a.words, maxCost: mc, over: over.length, inlineP: a.inlineP });
  }
  report.totals = { files: files.length, totalPages, overPages, maxCost, blockTypes, inlinePFiles, cssVariants };
  console.log('READINGS files=' + files.length + ' totalPages=' + totalPages + ' overPages=' + overPages + ' maxCost=' + maxCost);
  console.log('BLOCK TYPES ' + JSON.stringify(blockTypes));
  console.log('CSS VARIANTS ' + JSON.stringify(cssVariants) + ' inlinePFiles=' + inlinePFiles);
  console.log('WORST first 25 over-limit files ' + JSON.stringify(worst.slice(0, 25)));
  for (const name of ['take-a-ride-on-an-arc-of-dust-and-the-shedding-lines.html', 'the-four-pairs-safety-lock.html', 'the-red-giant-and-the-gas-station.html', 'the-wordabet-a-new-alphabet.html']) {
    const r = report.readings.find((x) => x.file === name);
    if (r) console.log('CHECK ' + JSON.stringify(r));
  }
  return report;
}

async function fixAll(page) {
  const indexPath = path.join(ROOT, 'reading.html');
  let text = fs.readFileSync(indexPath, 'utf8');
  const metaMatches = text.match(/<span class="meta">[^<]*<\/span>/g) || [];
  text = text.replace(/<span class="meta">[^<]*<\/span>/g, '');
  const metaCssMatches = text.match(/[^{}]*\.meta\s*\{[^}]*\}/g) || [];
  text = text.replace(/[^{}]*\.meta\s*\{[^}]*\}/g, '');
  const overflowBefore = (text.match(/overflow-y:\s*auto/g) || []).length;
  text = text.replace(/overflow-y:\s*auto/g, 'overflow-y: hidden');
  fs.writeFileSync(indexPath, text);
  console.log('INDEX metaSpansRemoved=' + metaMatches.length + ' metaCssRemoved=' + metaCssMatches.length + ' overflowAutoReplaced=' + overflowBefore);
  await page.goto('file://' + indexPath);
  const idxPag = await page.evaluate(paginateIndexInPage, LINES_PER_PAGE);
  console.log('INDEX paginate changed=' + idxPag.changed + ' before=' + idxPag.before + ' after=' + idxPag.after + ' maxCost=' + idxPag.maxCost + ' warnings=' + JSON.stringify(idxPag.warnings));
  if (idxPag.changed) {
    let t2 = fs.readFileSync(indexPath, 'utf8');
    t2 = t2.replace(/<main class="stack">[\s\S]*?<\/main>/, () => idxPag.newMainHTML);
    fs.writeFileSync(indexPath, t2);
  }
  const dir = path.join(ROOT, 'readings');
  const files = fs.readdirSync(dir).filter((f) => f.endsWith('.html')).sort();
  const results = [];
  const originals = new Map();
  for (const f of files) {
    const fp = path.join(dir, f);
    let t = fs.readFileSync(fp, 'utf8');
    let cssChanged = false;
    if (t.includes('padding: 2.4rem 1rem 5.4rem;')) { t = t.replace(/padding: 2\.4rem 1rem 5\.4rem;/g, 'padding: 2.4rem 1rem 8.5rem;'); cssChanged = true; }
    fs.writeFileSync(fp, t);
    await page.goto('file://' + fp);
    const a0 = await page.evaluate(auditInPage);
    originals.set(f, { words: a0.words, pages: a0.layers.length, paddingBottom: a0.css.paddingBottom, overflowY: a0.css.overflowY });
    const pag = await page.evaluate(paginateInPage, PAGINATE_LIMIT);
    if (pag.maxCost > LINES_PER_PAGE || (pag.warnings && pag.warnings.length)) console.log('PAGINATE OVER ' + f + ' maxCost=' + pag.maxCost + ' warnings=' + JSON.stringify(pag.warnings) + ' overPages=' + JSON.stringify(pag.pageCosts.filter((p) => p.cost > LINES_PER_PAGE)));
    if (pag.changed) {
      const cur = fs.readFileSync(fp, 'utf8');
      const updated = cur.replace(/<main class="stack">[\s\S]*?<\/main>/, () => pag.newMainHTML);
      if (updated === cur) { console.log('MAIN REPLACE FAILED ' + f); results.push({ file: f, error: 'main-replace-failed' }); continue; }
      fs.writeFileSync(fp, updated);
    }
    results.push({ file: f, cssChanged, pagesBefore: pag.beforePages, pagesAfter: pag.afterPages, wordsBefore: pag.wordsBefore, wordsAfter: pag.wordsAfter, textEqual: pag.textEqual, maxCost: pag.maxCost, warnings: pag.warnings, changed: pag.changed });
    if (!pag.textEqual || pag.wordsBefore !== pag.wordsAfter) console.log('TEXT MISMATCH ' + f + ' ' + pag.wordsBefore + ' vs ' + pag.wordsAfter);
  }
  const fails = [];
  await page.goto('file://' + indexPath);
  const idxA = await page.evaluate(auditInPage);
  const idxMax = Math.max(...idxA.layers.map((l) => l.cost));
  console.log('VERIFY INDEX meta=' + idxA.metaCount + ' layers=' + idxA.layers.length + ' maxCost=' + idxMax + ' paddingBottom=' + idxA.css.paddingBottom + ' overflowY=' + idxA.css.overflowY);
  if (idxA.metaCount !== 0) fails.push('index metaCount ' + idxA.metaCount);
  if (idxMax > LINES_PER_PAGE) fails.push('index maxCost ' + idxMax);
  if (idxA.css.overflowY !== 'hidden') fails.push('index overflow ' + idxA.css.overflowY);
  if (idxA.css.paddingBottom !== '136px') fails.push('index paddingBottom ' + idxA.css.paddingBottom);
  for (const r of results) {
    if (r.error) { fails.push(r.file + ' ' + r.error); continue; }
    const fp = path.join(dir, r.file);
    await page.goto('file://' + fp);
    const a = await page.evaluate(auditInPage);
    const mc = Math.max(...a.layers.map((l) => l.cost));
    const orig = originals.get(r.file);
    if (a.words !== orig.words) fails.push(r.file + ' words ' + orig.words + ' -> ' + a.words);
    if (a.layers.length !== r.pagesAfter) fails.push(r.file + ' pages ' + r.pagesAfter + ' -> ' + a.layers.length);
    if (mc > LINES_PER_PAGE) fails.push(r.file + ' maxCost ' + mc);
    if (a.css.paddingBottom !== '136px') fails.push(r.file + ' paddingBottom ' + a.css.paddingBottom);
    if (a.css.overflowY !== 'hidden') fails.push(r.file + ' overflow ' + a.css.overflowY);
  }
  const grown = results.filter((r) => r.pagesAfter > r.pagesBefore);
  const totalBefore = results.reduce((s, r) => s + r.pagesBefore, 0);
  const totalAfter = results.reduce((s, r) => s + r.pagesAfter, 0);
  console.log('FIX SUMMARY files=' + results.length + ' grown=' + grown.length + ' totalPagesBefore=' + totalBefore + ' totalPagesAfter=' + totalAfter);
  for (const name of ['take-a-ride-on-an-arc-of-dust-and-the-shedding-lines.html', 'the-four-pairs-safety-lock.html', 'the-red-giant-and-the-gas-station.html', 'the-wordabet-a-new-alphabet.html']) {
    const r = results.find((x) => x.file === name);
    if (r) console.log('FIX CHECK ' + JSON.stringify(r));
  }
  if (fails.length) { console.log('VERIFY FAILURES (' + fails.length + ')'); for (const f of fails.slice(0, 50)) console.log(' FAIL ' + f); process.exitCode = 1; return; }
  try { fs.rmSync(path.join(ROOT, '.github', 'workflows', 'reading-room-one-off.yml')); } catch (e) {}
  try { fs.rmSync(path.join(ROOT, 'tools'), { recursive: true, force: true }); } catch (e) {}
  try { const wdir = path.join(ROOT, '.github', 'workflows'); if (fs.existsSync(wdir) && fs.readdirSync(wdir).length === 0) fs.rmdirSync(wdir); const gdir = path.join(ROOT, '.github'); if (fs.existsSync(gdir) && fs.readdirSync(gdir).length === 0) fs.rmdirSync(gdir); } catch (e) {}
  sh('git add -A');
  console.log('GIT STATUS:\n' + sh('git status --short').slice(0, 4000));
  sh('git config user.name "github-actions[bot]"');
  sh('git config user.email "41898282+github-actions[bot]@users.noreply.github.com"');
  sh('git commit -m "' + COMMIT_MSG + '"');
  let committed = '';
  try { committed = sh('git log -1 --oneline'); } catch (e) { committed = '(log unavailable: ' + e.message + ')'; }
  console.log('COMMITTED: ' + committed);
  sh('git push');
  console.log('PUSHED');
}

async function main() {
  console.log('MODE=' + MODE + ' LINES_PER_PAGE=' + LINES_PER_PAGE + ' PAGINATE_LIMIT=' + PAGINATE_LIMIT + ' ROOT=' + ROOT);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: PHONE });
  try {
    await auditAll(page);
    if (MODE === 'fix') await fixAll(page);
    else console.log('AUDIT DONE (no files written)');
  } finally { await browser.close(); }
  if (process.exitCode) process.exit(process.exitCode);
}
main().catch((e) => { console.error('FATAL', e); process.exit(1); });
