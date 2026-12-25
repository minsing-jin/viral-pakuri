'use strict';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const arr = v => Array.isArray(v) ? v : [];
const has = v => v !== null && v !== undefined && v !== '';
const fx = (v, d = 1) => has(v) && Number.isFinite(+v) ? (+v).toFixed(d) : '—';
const compact = v => has(v) ? Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 }).format(v) : '—';
const hex = c => /^#[0-9a-f]{3,8}$/i.test(c) ? c : null;
const safeUrl = u => /^https?:\/\//i.test(u || '') ? esc(u) : '#';
const human = s => String(s ?? '').replace(/_/g, ' ');
const enc = encodeURIComponent;

const S = {
  run: null, filter: 'all', platform: '',
  dis: null, shot: 0, overlay: { thirds: false, subject: false, safe: false }, sub: 'hook', layer: 'VIDEO.md',
  bp: null, hooks: [], md: null, mdText: '', picked: new Set(),
  ws: { research: [], dissections: [], blueprints: [] }, briefFields: null,
};

/* ---------- helpers ---------- */
async function api(path, opts = {}) {
  if (opts.json) {
    opts = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(opts.json) };
  }
  const r = await fetch(path, opts);
  if (!r.ok) {
    let detail = r.statusText;
    try {
      const d = (await r.json()).detail;
      detail = Array.isArray(d) ? d.map(e => `${arr(e.loc).slice(1).join('.')}: ${e.msg}`).join('; ') : d || detail;
    } catch { /* non-JSON error */ }
    throw new Error(detail);
  }
  return r.headers.get('content-type')?.includes('json') ? r.json() : r.text();
}

function say(view, text = '', error = false) {
  const el = $(`#${view}-msg`);
  el.textContent = text;
  el.classList.toggle('err', error);
}

async function busy(view, label, controls, task) {
  const t0 = Date.now();
  const tick = () => say(view, `${label}… ${Math.floor((Date.now() - t0) / 1000)}s`);
  controls.forEach(c => c.disabled = true);
  tick();
  const timer = setInterval(tick, 1000);
  try {
    await task();
    say(view);
  } catch (e) {
    say(view, e.message, true);
  } finally {
    clearInterval(timer);
    controls.forEach(c => c.disabled = false);
  }
}

let toastTimer;
function toast(text) {
  const t = $('#toast');
  t.textContent = text;
  t.classList.add('on');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('on'), 1400);
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const a = document.createElement('textarea');
    a.value = text;
    document.body.append(a);
    a.select();
    document.execCommand('copy');
    a.remove();
  }
  toast('Copied');
}

function tab(name) {
  $$('[data-tab]').forEach(b => b.dataset.tab === name ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
  ['research', 'dissect', 'blueprint'].forEach(v => $(`#view-${v}`).hidden = v !== name);
  history.replaceState(null, '', `#${name}`);
  scrollTo(0, 0);
}

/* ---------- workspace ---------- */
const idOf = x => typeof x === 'string' ? x : x.run_id || x.blueprint_id || x.slug || x.id;
const nameOf = x => typeof x === 'string' ? x : x.title || x.product_name || x.brief?.product_name || idOf(x);
const stamp = x => String(x?.created_at || x?.updated_at || x?.timestamp || '');
const newest = list => [...arr(list)].sort((a, b) => stamp(b).localeCompare(stamp(a)));

function fillSelect(el, list, placeholder, value) {
  el.innerHTML = `<option value="">${placeholder}</option>` + list.map(x => {
    const id = idOf(x), name = nameOf(x);
    return `<option value="${esc(id)}">${esc(name === id ? id : `${name} · ${String(id).slice(-6)}`)}</option>`;
  }).join('');
  el.value = value || '';
}

async function refreshWorkspace() {
  const ws = await api('/api/workspace');
  for (const k of Object.keys(S.ws)) S.ws[k] = newest(ws[k]);
  syncSelects();
}

function syncSelects() {
  fillSelect($('#run-select'), S.ws.research, 'Saved runs', S.run?.run_id);
  fillSelect($('#dis-select'), S.ws.dissections, 'Saved dissections', S.dis?.slug);
  fillSelect($('#bp-select'), S.ws.blueprints, 'Saved blueprints', S.bp?.blueprint_id);
  const sel = $('#bp-form').elements.research_run_id;
  fillSelect(sel, S.ws.research, 'None', sel.value || S.run?.run_id);
  renderChips();
}

function renderChips() {
  $('#chips').innerHTML = S.ws.dissections.length
    ? S.ws.dissections.map(d => `<button type="button" data-chip="${esc(idOf(d))}" aria-pressed="${S.picked.has(idOf(d))}" title="${esc(nameOf(d))}">${esc(nameOf(d))}</button>`).join('')
    : '<span class="mute">No dissections yet. Dissect a video to borrow its grammar.</span>';
}

/* ---------- research brief: map options onto the server schema ---------- */
const OPT = {
  tone: ['tone_and_aesthetic', 'tone'],
  keywords: ['keywords', 'seed_keywords', 'custom_keywords'],
  refs: ['reference_urls', 'reference_links', 'references', 'seed_urls'],
  platforms: ['platforms', 'target_platforms'],
  format: ['content_format', 'video_format', 'format_preference', 'format_filter', 'format'],
  window: ['time_window', 'window', 'timeframe', 'time_range', 'lookback_days', 'window_days', 'days_back'],
  rounds: ['snowball_rounds', 'rounds', 'max_rounds', 'research_rounds', 'depth'],
};
let spec = {};

const fieldName = key => spec.props ? OPT[key].find(n => n in spec.props) : OPT[key][0];

function resolveSchema(s) {
  if (!s) return {};
  if (s.$ref) return resolveSchema(spec.all[s.$ref.split('/').pop()]);
  const alt = s.anyOf?.find(x => x.type !== 'null') || s.allOf?.[0];
  return alt ? resolveSchema(alt) : s;
}

async function loadSchema() {
  try {
    const all = (await api('/openapi.json')).components.schemas;
    spec = { all, props: (all.ResearchBrief || all['ResearchBrief-Input']).properties };
  } catch { spec = {}; }
  const fallback = { format: ['short', 'long', 'any'], window: ['week', 'month', 'year', 'all'] };
  for (const key of ['format', 'window']) {
    const s = resolveSchema(spec.props?.[fieldName(key)]);
    const values = s.enum || (s.type === 'integer' ? [7, 30, 90, 365] : fallback[key]);
    $(`[name=${key}]`).innerHTML = '<option value="">Default</option>' + values.map(v => `<option value="${esc(v)}">${esc(human(v))}${s.type === 'integer' ? ' days' : ''}</option>`).join('');
  }
  if (spec.props) {
    for (const key of Object.keys(OPT)) {
      const el = $(`[data-opt="${key}"]`);
      if (el) el.hidden = !fieldName(key);
    }
  }
}

function buildBrief(form) {
  const f = new FormData(form);
  const body = {};
  for (const k of ['product_name', 'product_summary', 'target_audience', 'promo_goal']) {
    const v = f.get(k).trim();
    if (v) body[k] = v;
  }
  const put = (key, value, fallbackType) => {
    const name = fieldName(key);
    if (!name || !has(value) || (Array.isArray(value) && !value.length)) return;
    const type = resolveSchema(spec.props?.[name]).type || fallbackType;
    if (type === 'array' && !Array.isArray(value)) value = [value];
    if (type === 'string' && Array.isArray(value)) value = value.join(', ');
    if (type === 'integer' || type === 'number') value = Number(value);
    body[name] = value;
  };
  put('tone', f.get('tone').trim());
  put('keywords', f.get('keywords').split(',').map(s => s.trim()).filter(Boolean), 'array');
  put('refs', f.get('refs').split(/[\s,]+/).filter(Boolean), 'array');
  put('platforms', f.getAll('platforms'), 'array');
  put('format', f.get('format'));
  put('window', f.get('window'));
  put('rounds', f.get('rounds'), 'integer');
  return body;
}

/* ---------- research view ---------- */
function prefill(form, data) {
  for (const [k, v] of Object.entries(data)) {
    if (form.elements[k] && has(v)) form.elements[k].value = v;
  }
}

function setRun(run) {
  S.run = run;
  S.filter = 'all';
  S.platform = '';
  const b = run.brief || {};
  prefill($('#research-form'), { ...b, tone: b.tone_and_aesthetic });
  prefill($('#bp-form'), { product_name: b.product_name, product_summary: b.product_summary });
  syncSelects();
  $('#bp-form').elements.research_run_id.value = run.run_id;
  renderResearch();
}

function renderResearch() {
  const r = S.run, out = $('#research-out');
  if (!r) {
    out.innerHTML = '<p class="empty">Describe the product and run research to find what is already working.</p>';
    return;
  }
  const p = r.plan || {};
  const queries = [...arr(p.queries), ...arr(r.snowball_queries)];
  const line = (label, list) => arr(list).length ? `<div class="row"><b>${label}</b><span>${list.map(esc).join(' <span class="mute">/</span> ')}</span></div>` : '';
  const platforms = [...new Set(arr(r.items).map(i => i.platform))];
  out.innerHTML = `
    <div class="thesis">
      <p>${esc(p.intent_thesis || r.synthesis_summary)}</p>
      ${p.intent_thesis && r.synthesis_summary ? `<div class="row"><b>Read</b><span>${esc(r.synthesis_summary)}</span></div>` : ''}
      ${line('Pains', p.audience_pains)}${line('Angles', p.visual_angles)}
      <details>
        <summary>${queries.length} queries executed</summary>
        ${queries.map(q => typeof q === 'string'
          ? `<div class="row"><b></b><span class="mono">${esc(q)}</span></div>`
          : `<div class="row"><b>${esc(q.platform)}</b><span><span class="mono">${esc(q.query)}</span> <span class="mute">${q.subreddit ? `r/${esc(q.subreddit)} · ` : ''}${esc(q.angle)}</span></span></div>`).join('')}
        ${arr(r.adapter_notes).map(n => `<div class="row"><b>note</b><span>${esc(n)}</span></div>`).join('')}
      </details>
    </div>
    <div class="filters">
      ${[['all', 'All'], ['outliers', 'Outliers'], ['top', 'Top']].map(([k, l]) => `<button data-filter="${k}" aria-pressed="${S.filter === k}">${l}</button>`).join('')}
      <select id="platform" class="quiet" aria-label="Platform"><option value="">All platforms</option>${platforms.map(x => `<option ${x === S.platform ? 'selected' : ''}>${esc(x)}</option>`).join('')}</select>
    </div>
    <div class="scroll" id="table"></div>`;
  renderTable();
}

function renderTable() {
  const r = S.run;
  const ids = list => new Set(arr(list).map(x => typeof x === 'string' ? x : x.id));
  const outl = ids(r.outliers), top = ids(r.top_performers);
  const rows = arr(r.items)
    .filter(i => (!S.platform || i.platform === S.platform)
      && (S.filter !== 'outliers' || i.metrics?.is_statistical_outlier || outl.has(i.id))
      && (S.filter !== 'top' || i.metrics?.is_top_performer || top.has(i.id)))
    .sort((a, b) => (b.metrics?.viral_score ?? 0) - (a.metrics?.viral_score ?? 0));
  $('#table').innerHTML = rows.length ? `<table>
    <thead><tr><th>Title</th><th class="num">Views</th><th class="num">Outlier</th><th class="num">Mod-Z</th><th class="num">Fit</th><th></th></tr></thead>
    <tbody>${rows.map(i => {
      const m = i.metrics || {}, fit = i.intent_fit_score;
      return `<tr>
        <td><a href="${safeUrl(i.url)}" target="_blank" rel="noopener">${esc(i.title || i.url)}</a><span class="kicker">${esc(i.platform)} · ${esc(i.author)}${i.is_short ? ' · short' : ''}</span></td>
        <td class="num mono">${compact(i.views)}</td>
        <td class="num mono" title="${esc(m.baseline_source)}"><b>${has(m.outlier_ratio) ? fx(m.outlier_ratio) + '×' : '—'}</b></td>
        <td class="num mono dim">${fx(m.modified_z_score)}</td>
        <td class="num mono dim" title="${esc(i.intent_fit_reason)}">${has(fit) ? (fit <= 1 ? Math.round(fit * 100) : Math.round(fit * 10) / 10) : '—'}</td>
        <td class="num">${i.has_video && /^https?:/i.test(i.url) ? `<button class="link" data-dissect="${esc(i.url)}">Dissect →</button>` : ''}</td>
      </tr>`;
    }).join('')}</tbody></table>` : '<p class="empty">Nothing matches this filter.</p>';
}

/* ---------- dissect view ---------- */
function artifact(path) {
  if (!path) return '';
  const slug = S.dis.slug;
  let p = String(path).replace(/\\/g, '/');
  const at = p.lastIndexOf(`/${slug}/`);
  if (at >= 0) p = p.slice(at + slug.length + 2);
  else if (p.startsWith(`${slug}/`)) p = p.slice(slug.length + 1);
  else if (p.startsWith('/')) p = p.split('/').slice(-2).join('/');
  return `/api/dissections/${enc(slug)}/artifact/${p.split('/').map(enc).join('/')}`;
}

const dots = list => `<span class="dots">${arr(list).map(c => {
  const h = hex(c?.hex ?? c);
  return h ? `<i style="background:${h}" title="${h}"></i>` : `<span class="mono">${esc(c?.hex ?? c)}</span>`;
}).join('')}</span>`;

function setDissection(d) {
  S.dis = d;
  S.shot = 0;
  S.layer = 'VIDEO.md';
  S.picked.add(d.slug);
  syncSelects();
  renderDissection();
}

function renderDissection() {
  const d = S.dis, out = $('#dissect-out');
  if (!d) {
    out.innerHTML = '<p class="empty">Paste a URL or upload a video to break it down shot by shot.</p>';
    return;
  }
  const stats = [
    `${fx(d.duration_s)}s · ${esc(d.aspect)}`,
    `${esc(d.shot_count)} shots`,
    `${fx(d.cuts_per_minute)} CPM`,
    `${d.bpm ? Math.round(d.bpm) : '—'} BPM`,
    `${esc(human(d.dominant_lighting))} · ${esc(human(d.dominant_color_temp))}`,
    `VIDEO.md ${d.videomd_valid ? '✓' : '✕'}`,
  ];
  const curve = arr(d.brightness_curve?.mean);
  const max = Math.max(...curve, 1e-6);
  const points = curve.map((v, i) => `${(i / Math.max(curve.length - 1, 1) * 100).toFixed(2)},${(23 - v / max * 21).toFixed(2)}`).join(' ');
  out.innerHTML = `
    <h2 style="margin:0">${esc(d.title)} <span class="kicker">${esc(d.platform)}</span></h2>
    <div class="ribbon">${stats.map(s => `<span>${s}</span>`).join('')}</div>
    <div class="palette">${arr(d.dominant_palette).filter(c => hex(c.hex)).map(c => `<button data-copy="${c.hex}" title="Copy ${c.hex}" aria-label="Copy ${c.hex}" style="background:${c.hex};flex-grow:${+c.share || 0}"></button>`).join('')}</div>
    ${curve.length > 1 ? `<svg class="spark" viewBox="0 0 100 24" preserveAspectRatio="none" role="img" aria-label="Brightness over time"><polyline points="${points}" fill="none" stroke="currentColor" vector-effect="non-scaling-stroke"/></svg>` : ''}
    <div class="stage">
      <div>
        <div class="viewer" id="viewer"></div>
        <div class="toggles">${[['thirds', 'Thirds'], ['subject', 'Subject'], ['safe', 'Safe zone']].map(([k, l]) => `<button data-overlay="${k}" aria-pressed="${S.overlay[k]}">${l}</button>`).join('')}<span class="mono" id="counter"></span></div>
      </div>
      <div id="telemetry"></div>
    </div>
    <div class="strip" id="strip">${arr(d.shots).map((s, i) => `<button data-shot="${i}">${s.keyframe_path ? `<img loading="lazy" src="${esc(artifact(s.keyframe_path))}" alt="Shot ${esc(s.shot_number)}">` : '<span class="ph"></span>'}<span class="mono">${fx(s.start_s)}s</span></button>`).join('')}</div>
    <div class="subtabs">${[['hook', 'Hook 0–3s'], ['grammar', 'Grammar & Pakuri'], ['videomd', 'VIDEO.md']].map(([k, l]) => `<button data-sub="${k}" aria-pressed="${S.sub === k}">${l}</button>`).join('')}</div>
    <div id="sub"></div>`;
  renderShot();
  renderSub();
}

function renderShot() {
  const shots = arr(S.dis.shots), s = shots[S.shot];
  if (!s) {
    $('#viewer').innerHTML = '<span class="mute">No shots</span>';
    return;
  }
  const f = s.framing || {}, c = s.camera || {}, l = s.look || {};
  $('#viewer').innerHTML = s.keyframe_path
    ? `<div class="frame"><img src="${esc(artifact(s.keyframe_path))}" alt="Keyframe, shot ${esc(s.shot_number)}"><svg id="ov" viewBox="0 0 100 100" preserveAspectRatio="none"></svg></div>`
    : '<span class="mute">No keyframe</span>';
  const img = $('#viewer img');
  if (img) img.onload = drawOverlay;
  drawOverlay();
  $('#counter').textContent = `${S.shot + 1} / ${shots.length}  ← →`;
  const rows = [
    ['Timecode', `<span class="mono">${fx(s.start_s).padStart(4, '0')}–${fx(s.end_s).padStart(4, '0')}s · ${fx(s.duration_s)}s</span>`],
    ['Role', esc(human(s.narrative_role))],
    ['Seen', esc(s.seen_summary)],
    ['Shot scale', esc(human(f.shot_scale))],
    ['Person', `${esc(human(f.primary_zone))} <span class="mute">${f.person_count ?? 0} people · ${f.face_count ?? 0} faces</span>`],
    ['Thirds', `<span class="mono">${fx(f.rule_of_thirds_score, 2)}</span>`],
    ['Camera', `${esc(human(c.move))} <span class="mono mute">energy ${fx(c.motion_energy, 2)}</span>`],
    ['Light', `${esc(human(l.lighting_style))} · ${esc(human(l.color_temp_label))} <span class="mono mute">${l.color_temp_k ? Math.round(l.color_temp_k) + 'K' : ''}</span>`],
    ['Palette', dots(l.palette)],
    ['Line', s.transcript_segment ? `“${esc(s.transcript_segment)}”` : '<span class="mute">—</span>'],
  ];
  $('#telemetry').innerHTML = `<dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${v || '—'}</dd>`).join('')}</dl>`;
  const strip = $('#strip');
  $$('button', strip).forEach((b, i) => i === S.shot ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current'));
  const on = strip.children[S.shot];
  if (on.offsetLeft < strip.scrollLeft || on.offsetLeft + on.offsetWidth > strip.scrollLeft + strip.clientWidth) {
    strip.scrollLeft = on.offsetLeft - strip.clientWidth / 2;
  }
}

function toRect(b, img) {
  if (!b) return null;
  let [x, y, w, h] = Array.isArray(b) ? b : [b.x ?? b.x1, b.y ?? b.y1, b.w ?? b.width, b.h ?? b.height];
  const corners = !Array.isArray(b) && has(b.x2);
  if (corners) { w = b.x2 - x; h = b.y2 - y; }
  if (![x, y, w, h].every(Number.isFinite)) return null;
  const unit = Math.max(x, y, w, h) <= 1.01;
  const W = unit ? 1 : img.naturalWidth, H = unit ? 1 : img.naturalHeight;
  if (!W || !H) return null;
  // Arrays that would overflow as x,y,w,h are read as x1,y1,x2,y2.
  if (Array.isArray(b) && w > x && h > y && (x + w > W * 1.01 || y + h > H * 1.01)) { w -= x; h -= y; }
  return [x / W * 100, y / H * 100, w / W * 100, h / H * 100];
}

function drawOverlay() {
  const svg = $('#ov'), img = $('#viewer img');
  if (!svg) return;
  const f = S.dis.shots[S.shot].framing || {};
  const rect = ([x, y, w, h], extra = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" ${extra}/>`;
  let g = '';
  if (S.overlay.thirds) g += '<path d="M33.33 0V100M66.67 0V100M0 33.33H100M0 66.67H100"/>';
  if (S.overlay.subject) g += arr(f.boxes).map(b => { const r = toRect(b.bbox, img); return r ? rect(r) : ''; }).join('');
  if (S.overlay.safe) {
    const vertical = img.naturalHeight > img.naturalWidth;
    g += rect(vertical ? [5, 10, 80, 70] : [5, 5, 90, 90], 'stroke-dasharray="4 4"');
    const zone = f.caption_safe_zone;
    let r = typeof zone === 'string' ? null : toRect(zone, img);
    if (typeof zone === 'string') {
      const y = /top|upper/i.test(zone) ? 12 : /cent|mid/i.test(zone) ? 42 : /bottom|lower/i.test(zone) ? 64 : null;
      if (y !== null) r = [10, y, vertical ? 70 : 80, 15];
    }
    if (r) g += rect(r, 'style="fill:rgba(255,255,255,.1)"');
  }
  svg.innerHTML = g;
}

function step(i) {
  const n = arr(S.dis?.shots).length;
  if (!n) return;
  S.shot = Math.max(0, Math.min(n - 1, i));
  renderShot();
}

const listHtml = list => arr(list).length ? `<ul class="list">${list.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : '<p class="mute">None recorded.</p>';
const defs = rows => `<dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${has(v) ? esc(v) : '—'}</dd>`).join('')}</dl>`;

function renderSub() {
  const d = S.dis, el = $('#sub');
  if (S.sub === 'hook') {
    const h = d.hook || {};
    el.innerHTML = defs([
      ['Archetype', human(h.archetype)],
      ['Scroll stop', h.scroll_stop_mechanism],
      ['Visual 0–3s', h.visual_event_0_3s],
      ['Audio 0–3s', h.audio_line_0_3s],
      ['Delta', h.visual_audio_delta],
      ['Cuts', has(h.hook_cuts) ? `${h.hook_cuts} · first at ${fx(h.first_cut_s)}s` : ''],
    ]) + (h.hook_sheet_path ? `<img class="sheet" src="${esc(artifact(h.hook_sheet_path))}" alt="Hook contact sheet">` : '');
  } else if (S.sub === 'grammar') {
    el.innerHTML = `
      ${d.one_line_format ? `<p style="font-size:15px;margin-bottom:12px">${esc(d.one_line_format)}</p>` : ''}
      ${listHtml(d.visual_grammar_notes)}
      <div class="two">
        <div><h2>Constants</h2>${listHtml(d.pakuri_constants)}</div>
        <div><h2>Variables</h2>${listHtml(d.pakuri_variables)}</div>
      </div>
      <p style="margin-top:20px"><button class="link" data-act="use">Use in Blueprint →</button></p>`;
  } else {
    const layers = ['VIDEO.md', 'timeline', 'content', 'look', 'sound', 'pakuri'];
    const raw = (label, path) => path ? `<a href="${esc(artifact(path))}" target="_blank" rel="noopener">${label}</a>` : '';
    el.innerHTML = `
      <div class="layers">${layers.map(l => `<button data-layer="${l}" aria-pressed="${S.layer === l}">${l}</button>`).join('')}
        <span class="raw"><a id="tl-json" href="${esc(artifact('video/timeline.json'))}" target="_blank" rel="noopener">timeline.json</a>${raw('edit.json', d.editast_json_path)}${raw('FCPXML', d.fcpxml_path)}</span></div>
      <pre id="layer">Loading…</pre>`;
    loadLayer();
    const link = $('#tl-json');
    fetch(link.href).then(r => { if (!r.ok) link.href = artifact('timeline.json'); }).catch(() => {});
  }
}

async function loadLayer() {
  const slug = S.dis.slug, layer = S.layer;
  let text;
  try { text = await api(`/api/dissections/${enc(slug)}/layer/${layer}`); }
  catch (e) { text = e.message; }
  if (slug === S.dis.slug && layer === S.layer && $('#layer')) $('#layer').textContent = text;
}

function dissect(source) {
  const form = $('#dissect-form');
  form.elements.source.value = source;
  return busy('dissect', 'Dissecting', [$('button', form), $('#upload')], async () => {
    setDissection(await api('/api/dissect', { json: { source, skip_vlm: $('#skip-vlm').checked } }));
    await refreshWorkspace();
  });
}

/* ---------- blueprint view ---------- */
function setBlueprint(bp) {
  S.bp = bp;
  S.hooks = arr(bp.hook_variants);
  S.md = null;
  const form = $('#bp-form');
  prefill(form, { product_name: bp.product_name });
  if (arr(bp.source_dissections).length) {
    S.picked = new Set(bp.source_dissections.map(x => {
      const found = S.ws.dissections.find(d => idOf(d) === x || nameOf(d) === x);
      return found ? idOf(found) : x;
    }));
  }
  syncSelects();
  renderBlueprint();
}

const HOOK_SPECS = [['Visual', 'visual_direction'], ['Framing', 'person_placement'], ['Camera', 'camera_and_motion'], ['Color', 'color_and_lighting'], ['Audio', 'audio_cue'], ['Trigger', 'psychological_trigger']];

const hooksMarkdown = () => S.hooks.map((h, i) => [
  `## ${i + 1}. ${h.hook_title} (${human(h.archetype)}, ${h.time_window})`,
  `> ${h.spoken_line}`,
  `- On-screen: ${h.on_screen_text}`,
  ...HOOK_SPECS.map(([l, k]) => `- ${l}: ${h[k] ?? ''}`),
].join('\n')).join('\n\n');

function loose(v) {
  if (Array.isArray(v)) return v.map(loose).join(' · ');
  if (v && typeof v === 'object') return Object.entries(v).map(([k, x]) => `${human(k)}: ${loose(x)}`).join(' · ');
  return String(v ?? '');
}

function renderBlueprint() {
  const out = $('#bp-out'), bp = S.bp;
  if (!bp && !S.hooks.length) {
    out.innerHTML = '<p class="empty">Name the product, pick your sources, and build a shootable plan.</p>';
    return;
  }
  let html = '';
  if (bp) {
    const p = bp.recommended_pacing || {}, v = bp.recommended_visual_system || {};
    const stats = [
      has(p.target_cpm) && `${fx(p.target_cpm)} CPM`,
      has(p.first_cut_s) && `first cut ${fx(p.first_cut_s)}s`,
      has(p.avg_shot_length_s) && `avg shot ${fx(p.avg_shot_length_s)}s`,
      ...['dominant_shot_scale', 'primary_person_zone', 'lighting_style', 'color_temp'].map(k => v[k] && esc(human(v[k]))),
      v.caption_safe_zone && `captions ${esc(human(loose(v.caption_safe_zone)))}`,
      arr(v.palette).length && dots(v.palette),
    ].filter(Boolean);
    html += `<div class="ribbon">${stats.map(s => `<span>${s}</span>`).join('')}</div>
      ${arr(bp.formula_constants).length ? `<details style="margin-top:12px"><summary>Formula constants</summary>${listHtml(bp.formula_constants)}</details>` : ''}`;
  }
  html += `<div class="sect"><h2>Hooks · 0–3s</h2><button class="link" data-act="copy-hooks">Copy Markdown</button></div>
    <div class="deck">${S.hooks.map(h => `<article class="hook">
      <div class="kicker">${esc(human(h.archetype))} · <span class="mono">${esc(h.time_window)}</span></div>
      <h3>${esc(h.hook_title)}</h3>
      <blockquote>“${esc(h.spoken_line)}”</blockquote>
      <span class="osd mono">${esc(h.on_screen_text)}</span>
      <div class="specs">${HOOK_SPECS.filter(([, k]) => has(h[k])).map(([l, k]) => `<div><small>${l}</small>${esc(h[k])}</div>`).join('')}</div>
    </article>`).join('')}</div>`;
  if (bp) {
    html += `<h2>Storyboard</h2><div class="board">${arr(bp.storyboard).map(b => `<div>
      <div><span class="mono">${esc(b.time_range)}</span><p class="dim">${esc(human(b.narrative_role))}</p></div>
      <div>
        <p>${b.spoken_script ? `“${esc(b.spoken_script)}”` : ''}</p>
        <p class="mono">${esc(b.on_screen_text)}</p>
        <p class="dim">${esc(b.visual_action)}</p>
        <p class="mute">${[b.editing_note, b.audio_and_sfx].filter(Boolean).map(esc).join(' · ')}</p>
      </div>
      <div class="dim"><p>${esc(human(b.shot_scale))}</p><p>${esc(human(b.person_placement))}</p><p>${esc(human(b.camera_move))}</p><p>${dots(b.color_tokens)}</p></div>
    </div>`).join('')}</div>
    <h2>Platform cut notes</h2>
    <dl>${Object.entries(bp.platform_adaptations || {}).map(([k, v]) => `<dt>${esc(human(k))}</dt><dd>${esc(loose(v))}</dd>`).join('')}</dl>
    <h2>Markdown</h2>
    <div class="layers">${[['formula', 'formula.md'], ['blueprint', 'promo-blueprint.md']].map(([k, l]) => `<button data-md="${k}" aria-pressed="${S.md === k}">${l}</button>`).join('')}
      <span class="raw" ${S.md ? '' : 'hidden'}><button class="link" data-act="copy-md">Copy</button></span></div>
    ${S.md ? `<pre>${esc(S.mdText)}</pre>` : ''}`;
  }
  out.innerHTML = html;
}

async function toggleMd(kind) {
  if (S.md === kind) S.md = null;
  else {
    try {
      S.mdText = await api(`/api/blueprints/${enc(S.bp.blueprint_id)}/md/${kind}`);
      S.md = kind;
    } catch (e) { return say('bp', e.message, true); }
  }
  const y = scrollY;
  renderBlueprint();
  scrollTo(0, y);
}

/* ---------- events ---------- */
document.addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b) return;
  const d = b.dataset;
  if (d.tab) tab(d.tab);
  else if (d.filter) {
    S.filter = d.filter;
    $$('[data-filter]').forEach(x => x.setAttribute('aria-pressed', x === b));
    renderTable();
  } else if (d.dissect) {
    tab('dissect');
    if ($('#dissect-form button').disabled) toast('A dissection is already running');
    else dissect(d.dissect);
  } else if (d.copy) copy(d.copy);
  else if (d.shot) step(+d.shot);
  else if (d.overlay) {
    S.overlay[d.overlay] = !S.overlay[d.overlay];
    b.setAttribute('aria-pressed', S.overlay[d.overlay]);
    drawOverlay();
  } else if (d.sub) {
    S.sub = d.sub;
    $$('[data-sub]').forEach(x => x.setAttribute('aria-pressed', x === b));
    renderSub();
  } else if (d.layer) {
    S.layer = d.layer;
    $$('[data-layer]').forEach(x => x.setAttribute('aria-pressed', x === b));
    loadLayer();
  } else if (d.chip) {
    S.picked.has(d.chip) ? S.picked.delete(d.chip) : S.picked.add(d.chip);
    b.setAttribute('aria-pressed', S.picked.has(d.chip));
  } else if (d.md) toggleMd(d.md);
  else if (d.act === 'use') {
    S.picked.add(S.dis.slug);
    renderChips();
    tab('blueprint');
  } else if (d.act === 'copy-hooks') copy(hooksMarkdown());
  else if (d.act === 'copy-md') copy(S.mdText);
});

document.addEventListener('keydown', e => {
  if ($('#view-dissect').hidden || !S.dis || e.metaKey || e.ctrlKey || e.altKey || e.target.closest('input, select, textarea')) return;
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault();
    step(S.shot + (e.key === 'ArrowRight' ? 1 : -1));
  }
});

async function load(view, url, apply) {
  try {
    apply(await api(url));
    say(view);
  } catch (e) { say(view, e.message, true); }
}
const loadRun = id => load('research', `/api/research/${enc(id)}`, setRun);
const loadDis = slug => load('dissect', `/api/dissections/${enc(slug)}`, setDissection);
const loadBp = id => load('bp', `/api/blueprints/${enc(id)}`, setBlueprint);

document.addEventListener('change', e => {
  const t = e.target;
  if (t.id === 'platform') { S.platform = t.value; renderTable(); }
  else if (t.id === 'run-select' && t.value) loadRun(t.value);
  else if (t.id === 'dis-select' && t.value) loadDis(t.value);
  else if (t.id === 'bp-select' && t.value) loadBp(t.value);
});

$('#research-form').addEventListener('submit', e => {
  e.preventDefault();
  const form = e.target;
  busy('research', 'Researching', [$('.primary', form)], async () => {
    setRun(await api('/api/research', { json: buildBrief(form) }));
    await refreshWorkspace();
  });
});

$('#dissect-form').addEventListener('submit', e => {
  e.preventDefault();
  dissect(e.target.elements.source.value.trim());
});

$('#upload').addEventListener('change', e => {
  const input = e.target, file = input.files[0];
  if (!file) return;
  const body = new FormData();
  body.append('file', file);
  body.append('skip_vlm', $('#skip-vlm').checked);
  busy('dissect', `Uploading and dissecting ${file.name}`, [$('#dissect-form button'), input], async () => {
    setDissection(await api('/api/dissect/upload', { method: 'POST', body }));
    await refreshWorkspace();
  }).finally(() => input.value = '');
});

$('#bp-form').addEventListener('submit', e => {
  e.preventDefault();
  const form = e.target, hooksOnly = e.submitter?.value === 'hooks';
  const f = new FormData(form);
  const runId = f.get('research_run_id') || null;
  busy('bp', hooksOnly ? 'Writing hooks' : 'Building blueprint', $$('.actions button', form), async () => {
    const body = {
      product_name: f.get('product_name').trim(),
      product_summary: f.get('product_summary').trim(),
      research_run_id: runId,
      dissection_slugs: [...S.picked].filter(s => S.ws.dissections.some(d => idOf(d) === s)),
    };
    // Carry audience, goal and tone over from the chosen research run.
    if (runId) {
      const brief = (S.run?.run_id === runId ? S.run : await api(`/api/research/${enc(runId)}`)).brief || {};
      if (brief.target_audience) body.target_audience = brief.target_audience;
      if (brief.promo_goal) body.promo_goal = brief.promo_goal;
      if (brief.tone_and_aesthetic) body.tone = brief.tone_and_aesthetic;
    }
    if (hooksOnly) {
      S.hooks = arr((await api('/api/hooks', { json: { ...body, count: 6 } })).hook_variants);
      S.bp = null;
      $('#bp-select').value = '';
      renderBlueprint();
    } else {
      setBlueprint(await api('/api/blueprints', { json: body }));
      await refreshWorkspace();
    }
  });
});

/* ---------- init ---------- */
(async function init() {
  const hash = location.hash.slice(1);
  if (['dissect', 'blueprint'].includes(hash)) tab(hash);
  renderResearch();
  renderDissection();
  renderBlueprint();

  api('/api/health').then(h => {
    const el = $('#status');
    el.classList.add('ok');
    $('span', el).textContent = h.llm_configured ? h.llm_model : 'no LLM';
    el.title = [
      ...Object.entries(h.adapters || {}).map(([k, v]) => `${k}: ${v}`),
      `vlm: ${h.vlm_model}`,
      `rea video: ${h.rea_video_installed ? 'installed' : 'missing'}`,
      `v${h.version} · ${h.workspace}`,
    ].join('\n');
  }).catch(() => $('#status span').textContent = 'offline');

  loadSchema();
  try { await refreshWorkspace(); }
  catch (e) { return say('research', e.message, true); }

  const { research, dissections, blueprints } = S.ws;
  if (research[0]) await loadRun(idOf(research[0]));
  if (dissections[0]) await loadDis(idOf(dissections[0]));
  if (blueprints[0]) await loadBp(idOf(blueprints[0]));
})();
