// ==UserScript==
// @name         Impact Brand Exporter - Mobile Stable v2
// @namespace    https://local.tools/impact-brand-exporter-mobile-v2
// @version      2.1.1
// @description  Save Impact All Brands table rows (name, domain, category, payout and badges) while scrolling the lazy-loaded list; export CSV locally.
// @match        https://app.impact.com/*
// @match        https://*.app.impact.com/*
// @grant        none
// @run-at       document-idle
// @noframes
// @updateURL    https://raw.githubusercontent.com/MShneur/MShneur.github.io/main/tools/impact-brand-exporter-fast-v2.1.1.user.js
// @downloadURL  https://raw.githubusercontent.com/MShneur/MShneur.github.io/main/tools/impact-brand-exporter-fast-v2.1.1.user.js
// ==/UserScript==
(() => {
'use strict';
if (window.__impactBrandExporterMobileV2Loaded) return;
window.__impactBrandExporterMobileV2Loaded = true;
const CONFIG = Object.freeze({ delayMs: 220, settleMs: 420, bottomIdleLimit: 32, maxSteps: 12000, textLimit: 1500 });
const TABLE_ROW_SELECTOR = '.scrollable-data-view-container .table-body > .table-row';
const TABLE_SCROLL_SELECTOR = '.scrollable-data-view-container';
const state = {
mode: '', running: false, paused: false, selecting: false, finished: false,
records: new Map(), sampleCard: null, listParent: null, cardSelector: '',
steps: 0, idle: 0, session: 0, expectedTotal: 0, observer: null, observerRoot: null,
lastStatus: '',
};
const tidy = (value) => String(value ?? '').replace(/\s+/g, ' ').trim();
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const visible = (node) => !!node && node.isConnected && node.getClientRects().length > 0;
const nodeText = (node) => tidy(node?.innerText || node?.textContent || '');
const urlFromHref = (value) => {
try { const u = new URL(value, location.href); return /^https?:$/i.test(u.protocol) ? u.href : ''; }
catch (_) { return ''; }
};
const websiteFromDomain = (domain) => {
if (!domain || /^(?:n\/?a|none|unknown|not available|-)$/i.test(domain)) return '';
const candidate = /^(?:https?:\/\/)/i.test(domain) ? domain : 'https://' + domain;
try { const u = new URL(candidate); return /\./.test(u.hostname) && /^https?:$/.test(u.protocol) ? u.href : ''; }
catch (_) { return ''; }
};
const panel = document.createElement('aside');
panel.id = 'impact-brand-exporter-v2-panel';
panel.setAttribute('aria-label', 'Impact Marketplace brand exporter');
panel.innerHTML = `
  <style>
  #impact-brand-exporter-v2-panel {position:fixed!important;right:12px!important;bottom:12px!important;z-index:2147483647!important;width:318px!important;max-width:calc(100vw - 24px)!important;padding:14px!important;background:#fff!important;color:#142333!important;border:1px solid #a8b9c8!important;border-radius:12px!important;font:13px/1.4 system-ui,Arial,sans-serif!important;box-shadow:0 5px 26px #0004!important}
  #impact-brand-exporter-v2-panel *{box-sizing:border-box!important;font-family:inherit!important}
  #impact-brand-exporter-v2-panel strong{font-size:14px!important;color:#142333!important}
  #impact-brand-exporter-v2-panel .ibe-buttons{display:flex;gap:6px;flex-wrap:wrap;margin-top:9px}
  #impact-brand-exporter-v2-panel button{background:#194e87!important;color:#fff!important;border:0!important;border-radius:6px!important;padding:7px 9px!important;min-height:32px!important;font-size:12px!important;cursor:pointer!important;line-height:1.3!important}
  #impact-brand-exporter-v2-panel button.secondary{color:#142333!important;background:#e8eef5!important}
  #impact-brand-exporter-v2-panel button:disabled{opacity:.45!important;cursor:default!important}
  #impact-brand-exporter-v2-panel #ibe-status{font-size:12px!important;margin-top:6px!important;overflow-wrap:anywhere!important;white-space:normal!important}
  #impact-brand-exporter-v2-panel #ibe-count{font-weight:600!important;margin-top:6px!important}
  #impact-brand-exporter-v2-panel #ibe-help{font-size:11px!important;color:#4d6070!important;margin-top:8px!important}
  .ibe-pick-highlight{outline:3px solid #18a878!important;outline-offset:2px!important}
    @media (pointer:coarse) {
    #impact-brand-exporter-v2-panel{width:min(680px, calc(100vw - 28px))!important;padding:20px!important;font-size:19px!important}
    #impact-brand-exporter-v2-panel strong{font-size:23px!important}
    #impact-brand-exporter-v2-panel button{font-size:20px!important;min-height:48px!important;padding:10px 15px!important}
    #impact-brand-exporter-v2-panel #ibe-status,#impact-brand-exporter-v2-panel #ibe-count{font-size:19px!important}
    #impact-brand-exporter-v2-panel #ibe-help{font-size:16px!important}
  }
</style>
  <strong>Impact Brand Exporter v2.1.1 - Fast jump</strong>
  <div id="ibe-count">0 brands collected</div>
  <div id="ibe-status" role="status">Open All Brands, then press Start.</div>
  <div class="ibe-buttons">
    <button type="button" id="ibe-start">Start</button>
    <button type="button" id="ibe-pause" class="secondary" disabled>Pause</button>
    <button type="button" id="ibe-export">Export CSV</button>
    <button type="button" id="ibe-pick" class="secondary">Pick a brand card</button>
    <button type="button" id="ibe-reset" class="secondary">Reset</button>
  </div>
  <div id="ibe-help">Works in this tab, without an API or network requests from the script. Leave this tab open while collecting.</div>
`;
const attachPanel = () => { if (!panel.isConnected) (document.body || document.documentElement).appendChild(panel); };
attachPanel();
const $ = (id) => panel.querySelector('#' + id);
function getExpectedTotal() {
const text = nodeText(document.querySelector('.scrollable-data-view-container .bulk-actions-and-sort') || document.querySelector('.bulk-actions-and-sort'));
const match = text.match(/([\d,]+)\s+rows?\b/i);
if (!match) return 0;
return Number(match[1].replace(/,/g, '')) || 0;
}
function status(message) {
if (message) state.lastStatus = message;
if (state.mode === 'table') state.expectedTotal = getExpectedTotal() || state.expectedTotal;
const expected = state.expectedTotal ? ` / ${state.expectedTotal.toLocaleString()} reported` : '';
$('ibe-count').textContent = `${state.records.size.toLocaleString()} listings collected${expected}`;
$('ibe-status').textContent = state.lastStatus;
$('ibe-start').textContent = state.paused ? 'Resume' : 'Start';
$('ibe-start').disabled = state.running || state.selecting;
$('ibe-pause').disabled = !state.running;
$('ibe-pick').disabled = state.running || state.selecting;
}
function sameKind(a, b) {
if (a.tagName !== b.tagName) return false;
const names = [...b.classList];
return !names.length || names.filter((n) => a.classList.contains(n)).length >= Math.max(1, Math.ceil(names.length * .5));
}
function similarSiblings(node) {
return node?.parentElement ? [...node.parentElement.children].filter((el) => sameKind(el, node) && nodeText(el).length >= 4) : [];
}
function currentCards() {
if (state.mode === 'table') {
return [...document.querySelectorAll(TABLE_ROW_SELECTOR)].filter((row) => row.querySelector('.brands-name-cell .name'));
}
let cards = [];
if (state.listParent?.isConnected && state.sampleCard) {
cards = [...state.listParent.children].filter((node) => sameKind(node, state.sampleCard));
}
if (state.cardSelector) {
try { const fresh = [...document.querySelectorAll(state.cardSelector)]; if (fresh.length > cards.length) cards = fresh; }
catch (_) { /* page CSS changed; manual card picking is available */ }
}
return cards.filter((c) => c !== panel && !panel.contains(c) && nodeText(c).length >= 4);
}
function observeTable() {
const root = document.querySelector(TABLE_SCROLL_SELECTOR);
if (!root || state.observerRoot === root) return;
state.observer?.disconnect();
state.observerRoot = root;
state.observer = new MutationObserver((mutations) => {
// Observe only new result rows, not our own panel/status updates.
for (const m of mutations) {
for (const n of m.addedNodes) {
if (n.nodeType !== 1) continue;
if (n.matches?.('.table-row') && n.querySelector('.brands-name-cell .name')) captureRow(n);
for (const row of n.querySelectorAll?.('.table-body > .table-row') || []) captureRow(row);
}
}
$('ibe-count').textContent = `${state.records.size.toLocaleString()} listings collected${state.expectedTotal ? ` / ${state.expectedTotal.toLocaleString()} reported` : ''}`;
});
state.observer.observe(root, { childList: true, subtree: true });
}
function tryAutoSelect() {
const rows = [...document.querySelectorAll(TABLE_ROW_SELECTOR)].filter((r) => r.querySelector('.brands-name-cell .name'));
if (rows.length) {
state.mode = 'table';
state.sampleCard = rows[0];
state.listParent = rows[0].parentElement;
state.cardSelector = TABLE_ROW_SELECTOR;
state.expectedTotal = getExpectedTotal();
observeTable();
capture();
status(`Detected Impact All Brands table (${rows.length} currently loaded rows). Press Start.`);
return true;
}
const selectors = [
'[data-testid*="brand-card" i]', '[data-testid*="brand-tile" i]',
'[class*="BrandCard"]', '[class*="brandCard"]', '[class*="brand-card"]',
'[class*="BrandTile"]', '[class*="brand-tile"]', '[class*="ProgramCard"]',
];
for (const selector of selectors) {
const candidates = [...document.querySelectorAll(selector)].filter((c) => visible(c) && nodeText(c).length >= 8 && nodeText(c).length < 2500);
for (const candidate of candidates) if (similarSiblings(candidate).length >= 2 && selectCard(candidate)) return true;
}
return false;
}
function selectCard(card) {
if (!card?.parentElement) return false;
state.mode = 'cards';
state.sampleCard = card;
state.listParent = card.parentElement;
state.cardSelector = card.tagName.toLowerCase() + [...card.classList].slice(0, 3).map((cl) => '.' + (CSS.escape ? CSS.escape(cl) : cl)).join('');
capture();
status(`Selected repeating brand tiles (${currentCards().length} loaded). Press Start.`);
return true;
}
function findRepeatedCard(target) {
let best = null;
for (let node = target, depth = 0; node && depth < 12 && node !== document.body; node = node.parentElement, depth++) {
const siblings = similarSiblings(node);
const t = nodeText(node);
if (siblings.length < 2 || t.length < 10 || t.length > 2500) continue;
const score = Math.min(15, siblings.length) + (node.querySelector('img,a,h2,h3,h4') ? 6 : 0) - .2 * depth;
if (!best || best.score < score) best = { node, score };
}
return best?.node || null;
}
let hoverNode = null;
function onPickMove(e) {
if (!state.selecting || panel.contains(e.target)) return;
const candidate = findRepeatedCard(e.target);
if (candidate === hoverNode) return;
hoverNode?.classList.remove('ibe-pick-highlight');
hoverNode = candidate;
hoverNode?.classList.add('ibe-pick-highlight');
}
function onPickClick(e) {
if (!state.selecting || panel.contains(e.target)) return;
e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation();
const selected = findRepeatedCard(e.target);
stopPick();
if (!selected || !selectCard(selected)) status('Could not identify a brand row. Try picking another row.');
}
function stopPick() {
state.selecting = false;
hoverNode?.classList.remove('ibe-pick-highlight'); hoverNode = null;
document.removeEventListener('mousemove', onPickMove, true);
document.removeEventListener('click', onPickClick, true);
}
function startPick() {
state.selecting = true;
status('Click in the middle of one brand listing to select its repeating row type.');
document.addEventListener('mousemove', onPickMove, true);
document.addEventListener('click', onPickClick, true);
}
function firstLinkUrl(card) {
const links = [...card.querySelectorAll('a[href]')];
if (card.matches('a[href]')) links.unshift(card);
const items = links.map((link) => ({ label: nodeText(link), url: urlFromHref(link.getAttribute('href')) })).filter((x) => x.url);
return items.find((x) => /brand|advertiser|campaign|program|marketplace|profile/i.test(x.url))?.url ||
items.find((x) => x.url.includes('impact.com'))?.url || '';
}
function externalLogo(card) {
const img = card.querySelector('img[src],img[data-src]');
if (img) return urlFromHref(img.getAttribute('src') || img.getAttribute('data-src'));
const style = card.querySelector('.brands-name-cell .image')?.getAttribute('style') || '';
// Impact's saved page embeds base64 logo data; don't export huge data URLs to CSV.
const m = style.match(/background-image:\s*url\(['"]?(https?:\/\/[^'"\s)]+)/i);
return m ? m[1] : '';
}
const blankRow = (name) => ({ name, website_domain: '', website_url: '', website_url_source: '',
category: '', payout: '', status: '', profile_url: '', logo_url: '', listing_text: '', source_page: location.href });
function extractImpactTable(row) {
const name = nodeText(row.querySelector('.brands-name-cell .name'));
if (!name) return null;
const result = blankRow(name);
result.website_domain = nodeText(row.querySelector('.brands-name-cell .domain'));
result.website_url = websiteFromDomain(result.website_domain); // inferred from text, not an observed clickable link
result.website_url_source = result.website_url ? 'inferred-from-domain' : '';
result.status = [...row.querySelectorAll('.brands-name-cell .badge-container label')].map(nodeText).filter(Boolean).join(' | ');
const cells = [...row.children].filter((child) => child.matches('.table-cell.content-cell'));
// Exact saved 2026-12-25 layout: bookmark | brand/name | category | payout.
result.category = nodeText(cells[2]);
result.payout = nodeText(cells[3]);
result.profile_url = firstLinkUrl(row); // empty on saved 2026-12-25 list: row is JS-clickable, not
result.logo_url = externalLogo(row); // base64 images intentionally omitted
result.listing_text = nodeText(row).slice(0, CONFIG.textLimit);
return result;
}
function extractGeneric(card) {
let name = '';
for (const selector of ['[class*="brand-name" i],[class*="brandName"]', 'h2,h3,h4,[role="heading"]', 'a[href]', 'img[alt]']) {
const item = card.querySelector(selector);
const found = tidy(item?.tagName === 'IMG' ? item.alt : nodeText(item));
if (found.length > 1 && found.length <= 180 && !/^(apply|join|learn more|view|new|save)$/i.test(found)) { name = found; break; }
}
if (!name) name = tidy(String(card.innerText || card.textContent || '').split(/[\r\n]/)[0]).slice(0, 180);
if (!name) return null;
const result = blankRow(name);
result.profile_url = firstLinkUrl(card);
result.logo_url = externalLogo(card);
result.listing_text = nodeText(card).slice(0, CONFIG.textLimit);
return result;
}
function record(row) {
if (!row?.name) return;
// Preserve same-name programs with distinct statuses/categories/commission structures.
// Truly identical unlinked rows cannot be distinguished from DOM content alone.
const key = state.mode === 'table'
? [row.name, row.website_domain, row.category, row.payout, row.status].map((s) => tidy(s).toLocaleLowerCase()).join('\u241F')
: (row.profile_url || [row.name, row.website_domain, row.listing_text].join('\u241F')).toLowerCase();
if (!state.records.has(key) || row.listing_text.length > state.records.get(key).listing_text.length) state.records.set(key, row);
}
function captureRow(row) { if (row.querySelector?.('.brands-name-cell .name')) record(extractImpactTable(row)); }
function capture() {
const rows = currentCards();
for (const row of rows) record(state.mode === 'table' ? extractImpactTable(row) : extractGeneric(row));
if (state.mode === 'table') observeTable();
status();
}
function scrollerFor(card) {
if (state.mode === 'table') {
const fixed = document.querySelector(TABLE_SCROLL_SELECTOR);
if (fixed && fixed.scrollHeight > fixed.clientHeight + 20) return fixed;
}
for (let n = card?.parentElement || state.listParent; n && n !== document.body; n = n.parentElement) {
const css = getComputedStyle(n);
if (n.scrollHeight > n.clientHeight + 25 && /(auto|scroll|overlay)/.test(css.overflowY)) return n;
}
return document.scrollingElement || document.documentElement;
}
function stats(node) {
const page = [document.body, document.documentElement, document.scrollingElement].includes(node);
return { page, top: page ? (document.scrollingElement?.scrollTop || window.scrollY) : node.scrollTop,
height: node.scrollHeight, client: page ? window.innerHeight : node.clientHeight };
}
function scroll(node, before) {
  const end = Math.max(0, before.height - before.client);
  // Jump to the end of the currently loaded batch, not past unseen virtual rows.
  const rows = state.mode === 'table' ? currentCards() : [];
  const samples = rows.slice(0, 6).map((r) => r.getBoundingClientRect().height).filter((h) => h > 10);
  const rowHeight = samples.length ? samples.reduce((a, b) => a + b, 0) / samples.length : 90;
  const virtualized = rows.length > 5 && before.height > Math.max(12000, rows.length * rowHeight * 3);
  const target = virtualized
    ? Math.min(end, before.top + Math.max(before.client * .8, rowHeight * 3))
    : end;
  if (before.page) window.scrollTo(0, target);
  else node.scrollTop = target;
  node.dispatchEvent(new Event('scroll', { bubbles: true }));
  return virtualized;
}
function clickNextOrMore() {
const buttons = [...document.querySelectorAll('button,[role="button"]')].filter((n) => visible(n) && !panel.contains(n) && !n.disabled);
const button = buttons.find((n) => /^(?:load|show|view|see)\s+more(?:\s+(?:brands|results|items|programs))?$/i.test(nodeText(n))) ||
buttons.find((n) => /^(?:next page|next)$/i.test(n.getAttribute('aria-label') || n.getAttribute('title') || nodeText(n)) &&
n.closest('.scrollable-data-view-container'));
if (button) { button.click(); return true; }
return false;
}
const csvValue = (value) => {
let text = String(value ?? '').replace(/\r\n?/g, '\n');
if (/^\s*[=+\-@]/.test(text)) text = "'" + text; // spreadsheet formula injection guard
return '"' + text.replace(/"/g, '""') + '"';
};
const CSV_COLUMNS = ['name', 'website_domain', 'website_url', 'website_url_source',
'category', 'payout', 'status', 'profile_url', 'logo_url', 'listing_text', 'source_page'];
function exportCsv(reason = 'manual') {
capture();
if (!state.records.size) { status('No listings collected. Open All Brands and click Start.'); return; }
const total = state.expectedTotal;
const partial = total > state.records.size;
const rows = [...state.records.values()].sort((a, b) => a.name.localeCompare(b.name));
const csv = '\uFEFF' + [CSV_COLUMNS.join(','), ...rows.map((row) => CSV_COLUMNS.map((key) => csvValue(row[key])).join(','))].join('\r\n');
const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' });
const objectUrl = URL.createObjectURL(blob);
const a = document.createElement('a');
a.href = objectUrl;
a.download = `impact-brands-${partial ? 'PARTIAL-' : ''}${new Date().toISOString().slice(0, 10)}-${rows.length}.csv`;
document.body.appendChild(a); a.click(); a.remove();
setTimeout(() => URL.revokeObjectURL(objectUrl), 60000);
const prefix = partial ? `PARTIAL export: ${rows.length.toLocaleString()} of ${total.toLocaleString()} reported listings.` :
`CSV export requested: ${rows.length.toLocaleString()} listings.`;
status(`${prefix}${reason === 'end' && partial ? ' List stopped growing; retry Start to collect more.' : ''}`);
}
async function run(token) {
state.running = true; state.paused = false; state.idle = 0; state.finished = false;
status('Fast jump: reaching the end of each loaded batch and collecting every row…');
let finishReason = 'idle';
while (state.running && token === state.session && state.steps < CONFIG.maxSteps) {
capture();
if (state.expectedTotal && state.records.size >= state.expectedTotal) { finishReason = 'total'; break; }
const startCount = state.records.size;
const rows = currentCards();
const scroller = scrollerFor(rows.find(visible) || rows[0] || state.sampleCard);
if (!scroller) { finishReason = 'missing'; break; }
const before = stats(scroller);
const virtualized = scroll(scroller, before);
await sleep(CONFIG.delayMs);
if (!state.running || token !== state.session) return;
capture();
let after = stats(scroller);
let bottom = after.top + after.client >= after.height - 8;
let moved = after.top > before.top + 2;
let newData = state.records.size > startCount || after.height > before.height + 2;
// Allow an in-flight lazy-load batch a short additional grace period.
if (bottom && !newData) {
  await sleep(CONFIG.settleMs);
  if (!state.running || token !== state.session) return;
  capture();
  const later = stats(scroller);
  newData = state.records.size > startCount || later.height > after.height + 2;
  moved = moved || later.top > after.top + 2;
  after = later;
  bottom = after.top + after.client >= after.height - 8;
}
if (bottom && !newData && clickNextOrMore()) {
  await sleep(CONFIG.settleMs);
  if (!state.running || token !== state.session) return;
  capture();
  const later = stats(scroller);
  newData = state.records.size > startCount || later.height > after.height + 2;
  moved = moved || later.top > after.top + 2;
}
state.idle = bottom && !newData && !moved ? state.idle + 1 : 0;
state.steps++;
status(`Fast jump ${state.steps.toLocaleString()}${virtualized ? " (virtualized-safe)" : ""}; ${state.records.size.toLocaleString()} collected.${state.idle ? ` Waiting for more rows (${state.idle}/${CONFIG.bottomIdleLimit}).` : ''}`);
if (state.idle >= CONFIG.bottomIdleLimit) { finishReason = 'idle'; break; }
}
if (token !== state.session) return;
state.running = false;
state.finished = true;
if (state.steps >= CONFIG.maxSteps) status('Safety limit reached. Exporting what was collected.');
else if (finishReason === 'missing') status('Could not find the scroll container. Exporting what was collected.');
else if (finishReason === 'total') status('Reached the number of rows reported by Impact. Exporting CSV…');
else status('No new rows after repeated checks. Exporting available listings…');
exportCsv('end');
}
$('ibe-start').addEventListener('click', () => {
if (state.running || state.selecting) return;
if (!state.mode && !tryAutoSelect()) { startPick(); return; }
if (!currentCards().length) {
state.mode = '';
if (!tryAutoSelect()) { status('No Impact table rows found. Reload All Brands or use Pick a brand card.'); return; }
}
if (!state.paused) state.steps = 0;
const token = ++state.session;
void run(token).catch((e) => { state.running = false; state.paused = true; status(`Stopped with error: ${e.message || String(e)}. Use Export CSV to keep collected rows.`); });
});
$('ibe-pause').addEventListener('click', () => {
state.running = false; state.paused = true; state.session++;
capture(); status('Paused. Click Resume to continue or Export CSV to save your progress.');
});
$('ibe-export').addEventListener('click', () => exportCsv());
$('ibe-pick').addEventListener('click', startPick);
$('ibe-reset').addEventListener('click', () => {
state.running = false; state.paused = false; state.session++;
stopPick(); state.observer?.disconnect(); state.observer = null; state.observerRoot = null;
state.records.clear(); state.mode = ''; state.sampleCard = null;
state.listParent = null; state.cardSelector = ''; state.steps = 0; state.idle = 0; state.expectedTotal = 0;
status('Reset. Open All Brands, then press Start.');
});
// Recognize the saved Impact All Brands layout automatically when it exists.
if (!tryAutoSelect()) {
  status('Waiting for Impact All Brands. Start is available when the rows load.');
  const watch = new MutationObserver(() => {
    if (document.querySelector(`${TABLE_ROW_SELECTOR} .brands-name-cell .name`) && tryAutoSelect()) watch.disconnect();
  });
  watch.observe(document.documentElement, {subtree:true, childList:true});
  setTimeout(() => watch.disconnect(), 60000);
}
})();