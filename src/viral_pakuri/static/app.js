'use strict';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const arr = v => Array.isArray(v) ? v : [];
const has = v => v !== null && v !== undefined && v !== '';
const fx = (v, d = 1) => has(v) && Number.isFinite(+v) ? (+v).toFixed(d) : '—';
const compact = v => has(v) ? Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 }).format(v) : '—';
const hex = c => /^#[0-9a-f]{3,8}$/i.test(c) ? c : null;
const human = s => String(s ?? '').replace(/_/g, ' ');
const enc = encodeURIComponent;

function fmtDur(sec) {
  if (!has(sec) || !Number.isFinite(+sec) || +sec <= 0) return '';
  const s = Math.round(+sec);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

/* ---------- i18n (KO / EN) ---------- */
const I18N = {
  en: {
    step_find: 'Find', step_analyze: 'Analyze', step_script: 'Storyboard',
    pm_title: 'Project Brief', pm_edit: 'Current project', pm_new: 'New project',
    f_proj_name: 'Product / Campaign name', f_proj_summary: 'What are you promoting? (1 line)',
    f_audience: 'Target audience', f_goal: 'Goal', btn_save: 'Save',
    ph_name: 'e.g. viral-pakuri', ph_promoting: 'What it does and why viewers should care…',
    ph_audience: 'indie founders, developers, creators', ph_goal: 'launch awareness and signups',
    h_find: 'Find what already works', btn_edit_brief: 'Edit brief',
    ph_cmd: 'Search a topic, or paste any YouTube / Shorts / TikTok / X video URL…',
    btn_upload: 'Upload MP4', btn_go: 'Search',
    f_breakouts: 'Breakouts (3×+)', f_all: 'All results', f_trending: 'Trending Shorts', f_best: 'Hall of Fame (13)', ls_title: 'Launch & Marketing Playbook', ls_pos: 'Positioning & Enemy', ls_proto: '2026 Modular Hook A/B/C Test Protocol', ls_rollout: 'Launch Rollout (D-3 → D+7)', btn_copy_post: 'Copy post',
    all_platforms: 'All platforms', k_analyzed: 'Analyzed in this project',
    hover_analyze: 'Analyze video →', hover_open: 'Open link ↗',
    empty_find: 'Search your topic above, paste a video URL, or click Trending Shorts to explore breakout hits.',
    empty_analyze: 'Pick any video from Step 1 (Find) or paste a URL to dissect its hook, pacing, framing, and color.',
    h_script: 'Your Pakuri Storyboard', sub_script: 'See what each best case did, what we borrowed per shot, edit freely, and generate storyboard frames.',
    btn_copy_all: 'Copy Markdown', btn_gen: 'Generate storyboard', k_refs: 'Reference videos to model after',
    empty_script: 'Analyze at least one reference video, then click Generate script.',
    no_refs: 'Analyze a video in Step 1 or 2 first.',
    btn_use_formula: 'Use this formula →', btn_export: 'Export ▾',
    btn_play: '▶ Play', btn_pause: '❚❚ Pause',
    ov_thirds: 'Thirds', ov_subject: 'Subject', ov_safe: 'Safe zone', ov_hud: 'HUD',
    t_hook: '1. First 3s Hook', t_pace: '2. Pacing & Framing', t_color: '3. Color & Lighting',
    pace_fast: 'Fast-cut rhythm', pace_mid: 'Balanced pacing', pace_slow: 'Calm, deliberate pacing',
    cut_every: (cpm, sl) => `${cpm} cuts/min · cut every ~${sl}s`,
    first_cut_at: s => `First cut at ${s}s`,
    click_copy_hex: 'Click any color swatch to copy hex',
    deep_fold_title: '0–3s Hook Frame Sheet & What to Keep vs. Swap',
    k_keep: 'Keep these mechanics', k_swap: 'Swap for your product',
    orig_ref: 'Original 0–3s', more_cues: 'Camera, color & audio cues',
    show_more_hooks: n => `Show ${n} more hook variants`,
    cue_sheet: 'Shot-by-Shot Cue Sheet', platform_tips: 'Platform adaptations (Shorts · X · Reddit)',
    busy_search: 'Finding breakout videos', busy_trends: 'Loading live trending shorts',
    busy_dissect: 'Analyzing video in isolated sandbox', busy_script: 'Writing your Pakuri script',
    copied: 'Copied', saved_proj: 'Project saved', created_proj: 'New project created', cmp_title: 'Selected Best Cases & Adaptation Map', sb_title: 'Editable Visual Storyboard', btn_add_scene: '+ Add scene', btn_gen_all_img: 'Generate all frames', btn_save_sb: 'Save edits', saved_sb: 'Storyboard saved', btn_print_sheet: 'Print / PDF Sheet', btn_apply_hook: 'Apply to Scene #01', btn_applied_hook: 'Active in #01 ✓', hook_applied_toast: 'Applied hook to Scene #01', lbl_swap_ref: 'Reference Video & Shot #', btn_gen_img: 'Generate frame', btn_regen_img: 'Regenerate', lbl_say: 'Spoken line', lbl_osd: 'On-screen text', lbl_vis: 'Visual direction', lbl_prompt: 'Image prompt & camera', busy_img: n => `Generating image for Scene #${n}`, busy_all_img: 'Generating storyboard frames',
  },
  ko: {
    step_find: '찾기', step_analyze: '분석', step_script: '스토리보드',
    pm_title: '프로젝트 브리프', pm_edit: '현재 프로젝트 수정', pm_new: '새 프로젝트 만들기',
    f_proj_name: '제품 / 캠페인 이름', f_proj_summary: '무엇을 홍보하나요? (한 줄)',
    f_audience: '타겟 오디언스', f_goal: '홍보 목표', btn_save: '저장',
    ph_name: '예: 내 SaaS 앱', ph_promoting: '핵심 기능과 시청자가 멈춰 볼 이유를 한 줄로…',
    ph_audience: '인디 파운더, 개발자, 크리에이터', ph_goal: '론칭 인지도 및 가입 전환',
    h_find: '이미 터진 레퍼런스 찾기', btn_edit_brief: '브리프 수정',
    ph_cmd: '주제 검색, 또는 YouTube · Shorts · TikTok · X 영상 URL 바로 붙여넣기…',
    btn_upload: 'MP4 업로드', btn_go: '검색',
    f_breakouts: '떡상 이상치 (3×+)', f_all: '전체 결과', f_trending: '지금 뜨는 쇼츠', f_best: '베스트케이스 (13)', ls_title: '론칭 & 마케팅 실행 전략', ls_pos: '포지셔닝 · 타겟 적(Enemy)', ls_proto: '2026 현업 훅 A/B/C 합격 기준', ls_rollout: 'D-3 → D+7 론칭 타임라인', btn_copy_post: '카피 복사',
    all_platforms: '전체 플랫폼', k_analyzed: '이 프로젝트에서 분석한 영상',
    hover_analyze: '영상 뜯어보기 →', hover_open: '원문 열기 ↗',
    empty_find: '위 검색창에 주제를 입력하거나 영상 URL을 바로 붙여넣으세요.',
    empty_analyze: '1단계(찾기)에서 영상을 클릭하거나 URL을 붙여넣으면 훅·리듬·구도·색감을 뜯어봅니다.',
    h_script: '내 파쿠리 스토리보드', sub_script: '베스트케이스에서 어디서 무엇을 가져왔는지 확인하고, 직접 수정·이미지 생성까지 한 번에 끝냅니다.',
    btn_copy_all: '마크다운 복사', btn_gen: '스토리보드 생성', k_refs: '공식을 가져올 참고 영상',
    empty_script: '참고 영상을 1개 이상 분석한 뒤 [대본 만들기]를 눌러주세요.',
    no_refs: '먼저 1~2단계에서 참고 영상을 1개 분석하세요.',
    btn_use_formula: '이 공식으로 대본 만들기 →', btn_export: '내보내기 ▾',
    btn_play: '▶ 재생', btn_pause: '❚❚ 정지',
    ov_thirds: '삼분할', ov_subject: '인물', ov_safe: '자막 영역', ov_hud: 'HUD',
    t_hook: '1. 첫 3초 훅', t_pace: '2. 편집 리듬 & 구도', t_color: '3. 색감 & 조명',
    pace_fast: '빠른 컷 리듬', pace_mid: '균형 잡힌 템포', pace_slow: '차분한 호흡',
    cut_every: (cpm, sl) => `분당 ${cpm}컷 · 평균 ${sl}초마다 전환`,
    first_cut_at: s => `첫 컷 ${s}초`,
    click_copy_hex: '색상 칩을 누르면 hex 코드가 복사됩니다',
    deep_fold_title: '0–3초 프레임 시트 · 복사할 것 vs 바꿀 것',
    k_keep: '그대로 가져갈 구조', k_swap: '내 제품으로 바꿀 부분',
    orig_ref: '원본 0–3초', more_cues: '카메라 · 색감 · 사운드 디테일',
    show_more_hooks: n => `훅 변형 ${n}개 더 보기`,
    cue_sheet: '초 단위 촬영 큐시트', platform_tips: '플랫폼별 편집 팁 (쇼츠 · X · 레딧)',
    busy_search: '터진 영상 찾는 중', busy_trends: '실시간 급상승 쇼츠 불러오는 중',
    busy_dissect: '격리 샌드박스에서 영상 해부 중', busy_script: '내 파쿠리 대본 작성 중',
    copied: '복사됨', saved_proj: '프로젝트 저장됨', created_proj: '새 프로젝트 생성됨', cmp_title: '선택한 베스트케이스 비교 · 어디서 뭘 가져왔나', sb_title: '편집 가능한 비주얼 스토리보드', btn_add_scene: '+ 씬 추가', btn_gen_all_img: '전체 이미지 생성', btn_save_sb: '수정 저장', saved_sb: '스토리보드 저장됨', btn_print_sheet: '촬영 콘티 인쇄/PDF', btn_apply_hook: '#01 씬에 적용', btn_applied_hook: '#01 씬 적용됨 ✓', hook_applied_toast: '훅을 #01 씬에 적용했습니다', lbl_swap_ref: '참고 레퍼런스 영상 · 샷 번호', btn_gen_img: '이미지 생성', btn_regen_img: '재생성', lbl_say: '대사 (내레이션)', lbl_osd: '화면 자막', lbl_vis: '화면 연출', lbl_prompt: '이미지 프롬프트 · 카메라', busy_img: n => `씬 #${n} 스토리보드 이미지 생성 중`, busy_all_img: '전체 스토리보드 이미지 생성 중',
  },
};

const savedLang = localStorage.getItem('vp_lang');
let LANG = savedLang === 'ko' || savedLang === 'en'
  ? savedLang
  : (navigator.language?.toLowerCase().startsWith('ko') ? 'ko' : 'en');

const t = (k, ...a) => {
  const v = I18N[LANG]?.[k] ?? I18N.en[k] ?? k;
  return typeof v === 'function' ? v(...a) : v;
};

function applyI18n() {
  document.documentElement.lang = LANG;
  $$('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
  $$('[data-i18n-ph]').forEach(el => { el.placeholder = t(el.dataset.i18nPh); });
  $('#lang-toggle').innerHTML = LANG === 'ko' ? '<b>KO</b> / EN' : 'KO / <b>EN</b>';
}

const S = {
  projectId: localStorage.getItem('vp_project') || 'default',
  project: null,
  projects: [],
  step: 'find',
  fmode: 'breakouts',
  platform: '',
  archetype: '',
  bestCases: [],
  run: null,
  trend: null,
  dis: null,
  shot: 0,
  overlay: { thirds: true, subject: true, safe: true, hud: true },
  bp: null,
  sbDirty: false,
  activeHookIdx: 0,
  picked: new Set(),
  pmode: 'edit',
  ws: { research: [], trends: [], dissections: [], blueprints: [] },
};

/* ---------- API & Helpers ---------- */
async function api(path, opts = {}) {
  if (opts.json) {
    opts = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(opts.json) };
  }
  if (path.startsWith('/api/') && !path.startsWith('/api/health') && !path.startsWith('/api/projects') && !path.startsWith('/api/best-cases') && !path.includes('project_id=')) {
    path += (path.includes('?') ? '&' : '?') + `project_id=${enc(S.projectId)}`;
  }
  const r = await fetch(path, opts);
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).detail || msg; } catch {}
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg));
  }
  return r.headers.get('content-type')?.includes('json') ? r.json() : r.text();
}

function say(step, text = '', err = false) {
  const el = $(`#${step}-msg`);
  if (!el) return;
  el.textContent = text;
  el.classList.toggle('err', err);
}

async function busy(step, label, controls, fn) {
  const t0 = Date.now();
  const tick = () => say(step, `${label}… ${Math.floor((Date.now() - t0) / 1000)}s`);
  controls.forEach(c => { if (c) c.disabled = true; });
  tick();
  const id = setInterval(tick, 1000);
  try { await fn(); say(step); }
  catch (e) { say(step, e.message, true); }
  finally { clearInterval(id); controls.forEach(c => { if (c) c.disabled = false; }); }
}

let toastT;
function toast(txt) {
  const el = $('#toast');
  el.textContent = txt;
  el.classList.add('on');
  clearTimeout(toastT);
  toastT = setTimeout(() => el.classList.remove('on'), 1500);
}

async function copy(txt) {
  try { await navigator.clipboard.writeText(txt); }
  catch {
    const a = document.createElement('textarea');
    a.value = txt; document.body.append(a); a.select(); document.execCommand('copy'); a.remove();
  }
  toast(t('copied'));
}

function goStep(name) {
  S.step = name;
  $$('.steps button').forEach(b => b.dataset.step === name ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
  ['find', 'analyze', 'script'].forEach(v => { $(`#view-${v}`).hidden = v !== name; });
  history.replaceState(null, '', `#${name}`);
  scrollTo(0, 0);
}

function artifactUrl(slug, rel) {
  if (!slug || !rel) return '';
  let p = String(rel).replace(/\\/g, '/');
  const i = p.lastIndexOf(`/${slug}/`);
  if (i >= 0) p = p.slice(i + slug.length + 2);
  else if (p.startsWith(`${slug}/`)) p = p.slice(slug.length + 1);
  return `/api/dissections/${enc(slug)}/artifact/${p.split('/').map(enc).join('/')}?project_id=${enc(S.projectId)}`;
}

function thumbUrl(item) {
  if (item.platform === 'youtube' && item.id?.startsWith('yt:')) {
    return `https://i.ytimg.com/vi/${item.id.slice(3)}/mqdefault.jpg`;
  }
  if (item.id?.startsWith('yts:yt:')) {
    return `https://i.ytimg.com/vi/${item.id.slice(7)}/mqdefault.jpg`;
  }
  return item.thumbnail_url && /^https?:\/\//i.test(item.thumbnail_url) ? item.thumbnail_url : '';
}

/* ---------- Workspace & Project Sync ---------- */
async function refreshWorkspace() {
  const ws = await api('/api/workspace');
  S.project = ws.project;
  S.projects = arr(ws.projects);
  if (S.project?.project_id) {
    S.projectId = S.project.project_id;
    localStorage.setItem('vp_project', S.projectId);
  }
  S.ws = {
    research: arr(ws.research),
    trends: arr(ws.trends),
    dissections: arr(ws.dissections),
    blueprints: arr(ws.blueprints),
  };
  renderProjectChrome();
  renderAnalyzedStrip();
  renderRefPicker();
}

function renderProjectChrome() {
  const sel = $('#project-select');
  sel.innerHTML = S.projects.map(p => `<option value="${esc(p.project_id)}">${esc(p.name)}</option>`).join('');
  sel.value = S.projectId;
  const p = S.project || {};
  $('#proj-brief-line').textContent = p.product_summary
    ? `${p.product_name || p.name} — ${p.product_summary}`
    : (LANG === 'ko' ? '우측 [브리프 수정]에서 내 제품 한 줄 요약을 설정해 두세요.' : 'Set your one-line product summary via Edit brief.');
}

async function switchProject(pid) {
  S.projectId = pid || 'default';
  localStorage.setItem('vp_project', S.projectId);
  S.run = null; S.trend = null; S.dis = null; S.bp = null; S.picked = new Set();
  await refreshWorkspace();
  if (S.ws.research[0]) S.run = await api(`/api/research/${enc(S.ws.research[0].run_id)}`).catch(() => null);
  if (S.ws.trends[0]) S.trend = await api(`/api/trends/${enc(S.ws.trends[0].radar_id)}`).catch(() => null);
  const prefDis = S.ws.dissections.find(d => d.slug === 'sandbox-e2e-short') || S.ws.dissections[0];
  if (prefDis) {
    S.dis = await api(`/api/dissections/${enc(prefDis.slug)}`).catch(() => null);
    S.picked.add(prefDis.slug);
  }
  if (S.ws.blueprints[0]) {
    S.bp = await api(`/api/blueprints/${enc(S.ws.blueprints[0].blueprint_id)}`).catch(() => null);
    arr(S.bp?.source_dissections).forEach(s => S.picked.add(s));
  }
  renderFind();
  renderAnalyze();
  renderScript();
}

/* ---------- STEP 1: FIND ---------- */
function renderAnalyzedStrip() {
  const wrap = $('#analyzed-strip-wrap');
  const strip = $('#analyzed-strip');
  if (!S.ws.dissections.length) { wrap.hidden = true; return; }
  wrap.hidden = false;
  strip.innerHTML = S.ws.dissections.map(d => `
    <button class="an-pill" data-open-dis="${esc(d.slug)}">
      <img src="${artifactUrl(d.slug, 'frames/shot_01.jpg')}" alt="" onerror="this.style.display='none'">
      <div><b>${esc(d.title || d.slug)}</b><span>${fx(d.duration_s)}s · ${fx(d.cuts_per_minute)} CPM</span></div>
    </button>`).join('');
}

function renderFind() {
  const grid = $('#find-grid');
  $('#trend-region').hidden = S.fmode !== 'trending';
  $('#archetype-filter').hidden = S.fmode !== 'best';
  $('#platform-filter').hidden = S.fmode === 'trending' || S.fmode === 'best';

  if (S.fmode === 'best') {
    const cases = arr(S.bestCases).filter(c => !S.archetype || c.archetype === S.archetype);
    grid.innerHTML = cases.length ? `<div class="gallery">${cases.map((c, idx) => `
      <article class="g-card" data-card-url="${esc(c.url)}" data-card-video="1" data-card-title="${esc(c.brand + ' — ' + c.title)}">
        <div class="g-thumb">
          <img loading="${idx < 9 ? 'eager' : 'lazy'}" decoding="sync" referrerpolicy="no-referrer" src="${esc(c.thumbnail_url)}" alt="${esc(c.brand)}">
          <span class="bc-tag">${esc(c.brand)} · ${esc(human(c.archetype))}</span>
          <div class="g-hover"><span>${esc(t('hover_analyze'))}</span></div>
        </div>
        <div class="g-title">${esc(c.title)}</div>
        <div class="bc-meta">${esc(c.evidence)}</div>
        <div class="bc-why">${esc(c.why_it_worked)}</div>
        <div class="g-sub"><b>Hook:</b> ${esc(c.hook_mechanic)}</div>
      </article>`).join('')}</div>` : `<div class="empty-box">${esc(t('empty_find'))}</div>`;
    return;
  }

  if (S.fmode === 'trending') {
    const sigs = arr(S.trend?.signals).filter(s => s.has_video);
    if (!sigs.length) {
      grid.innerHTML = `<div class="empty-box">${esc(t('empty_find'))}</div>`;
      return;
    }
    grid.innerHTML = `<div class="gallery">${sigs.map((s, idx) => {
      const img = thumbUrl(s);
      const dur = fmtDur(s.duration_s);
      return `<article class="g-card" data-card-url="${esc(s.url)}" data-card-video="1" data-card-title="${esc(s.title)}">
        <div class="g-thumb">
          ${img ? `<img loading="${idx < 9 ? 'eager' : 'lazy'}" decoding="sync" referrerpolicy="no-referrer" src="${esc(img)}" alt="">` : '<span class="g-ph">SHORT</span>'}
          <span class="g-lift">${esc(s.source === 'tiktok_trending' ? 'TIKTOK' : 'SHORTS')}</span>
          ${dur ? `<span class="g-dur">${dur}</span>` : ''}
          <div class="g-hover"><span>${esc(t('hover_analyze'))}</span></div>
        </div>
        <div class="g-title">${esc(s.title)}</div>
        <div class="g-sub">${esc(s.author || s.region)} · ${esc(s.traffic_label)}</div>
      </article>`;
    }).join('')}</div>`;
    return;
  }

  const allItems = arr(S.run?.items);
  const plats = [...new Set(allItems.map(i => i.platform))];
  const pf = $('#platform-filter');
  const prevP = S.platform;
  pf.innerHTML = `<option value="">${esc(t('all_platforms'))}</option>` + plats.map(p => `<option value="${esc(p)}">${esc(p)}</option>`).join('');
  pf.value = plats.includes(prevP) ? prevP : '';

  const rows = allItems
    .filter(i => (!S.platform || i.platform === S.platform)
      && (S.fmode !== 'breakouts' || (i.metrics?.outlier_ratio || 0) >= 2.0 || i.metrics?.is_statistical_outlier))
    .sort((a, b) => (b.metrics?.outlier_ratio || 0) - (a.metrics?.outlier_ratio || 0));

  if (!rows.length) {
    grid.innerHTML = `<div class="empty-box">${esc(t('empty_find'))}</div>`;
    return;
  }

  grid.innerHTML = `<div class="gallery">${rows.map((it, idx) => {
    const ratio = it.metrics?.outlier_ratio || 0;
    const img = thumbUrl(it);
    const dur = fmtDur(it.duration_s);
    const mono = it.platform.slice(0, 2).toUpperCase();
    return `<article class="g-card" data-card-url="${esc(it.url)}" data-card-video="${it.has_video ? '1' : '0'}" data-card-title="${esc(it.title)}">
      <div class="g-thumb">
        ${img ? `<img loading="${idx < 12 ? 'eager' : 'lazy'}" decoding="sync" referrerpolicy="no-referrer" src="${esc(img)}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('span'),{className:'g-ph',textContent:'${mono}'}))">` : `<span class="g-ph">${mono}</span>`}
        ${ratio >= 2 ? `<span class="g-lift">${fx(ratio)}×</span>` : ''}
        ${dur ? `<span class="g-dur">${dur}</span>` : ''}
        <div class="g-hover"><span>${esc(it.has_video ? t('hover_analyze') : t('hover_open'))}</span></div>
      </div>
      <div class="g-title">${esc(it.title || it.url)}</div>
      <div class="g-sub">${esc(it.author || it.platform)} · ${compact(it.views)} views</div>
    </article>`;
  }).join('')}</div>`;
}

async function runFind(queryText) {
  const q = queryText.trim();
  // Direct URL paste -> analyze immediately!
  if (/^https?:\/\//i.test(q)) {
    await analyzeUrl(q);
    return;
  }
  const p = S.project || {};
  const prod = p.product_name || p.name || q || 'My Product';
  const summary = q || p.product_summary || prod;
  await busy('find', t('busy_search'), [$('#find-form .btn-primary')], async () => {
    const brief = {
      product_name: prod,
      product_summary: summary,
      target_audience: p.target_audience || 'indie founders, developers, creators',
      promo_goal: p.promo_goal || 'viral awareness and signups',
      keywords: q ? [q] : [],
      platforms: ['youtube', 'reddit', 'x', 'tiktok'],
      deep_rounds: 2,
    };
    S.run = await api('/api/research', { json: brief });
    S.fmode = 'breakouts';
    syncFindPills();
    await refreshWorkspace();
    renderFind();
  });
}

async function loadTrending(region = 'US') {
  const p = S.project || {};
  await busy('find', t('busy_trends'), [$('#find-form .btn-primary')], async () => {
    S.trend = await api('/api/trends', {
      json: { region, niche: '', product_name: p.product_name || null, product_summary: p.product_summary || null },
    });
    await refreshWorkspace();
    renderFind();
  });
}

function syncFindPills() {
  $$('#find-pills .pill').forEach(b => b.setAttribute('aria-pressed', b.dataset.fmode === S.fmode));
}

/* ---------- STEP 2: ANALYZE ---------- */
async function analyzeUrl(url, title = null) {
  // Check if this URL was already dissected in the current project
  const existing = S.ws.dissections.find(d => d.title === title);
  goStep('analyze');
  await busy('analyze', t('busy_dissect'), [], async () => {
    S.dis = await api('/api/dissect', { json: { source: url, title: title ? title.slice(0, 50) : null } });
    S.shot = 0;
    S.picked.add(S.dis.slug);
    await refreshWorkspace();
    renderAnalyze();
  });
}

function renderAnalyze() {
  const d = S.dis, out = $('#analyze-out');
  if (!d) {
    out.innerHTML = `<div class="empty-box">${esc(t('empty_analyze'))}</div>`;
    return;
  }
  const total = Math.max(0.5, d.duration_s || 1);
  const hookPct = Math.min(100, (3.0 / total) * 100).toFixed(2);
  const paceLabel = d.cuts_per_minute >= 18 ? t('pace_fast') : (d.cuts_per_minute >= 9 ? t('pace_mid') : t('pace_slow'));
  const firstKf = d.shots?.[0]?.keyframe_path ? artifactUrl(d.slug, d.shots[0].keyframe_path) : '';
  const videoSrc = artifactUrl(d.slug, 'source.mp4');

  const segs = arr(d.shots).map((s, idx) => {
    const w = Math.max(0.8, (s.duration_s / total) * 100).toFixed(3);
    const c = hex(s.look?.palette?.[0]?.hex) || '#4b5563';
    return `<div class="b-seg ${idx === S.shot ? 'active' : ''}" data-shot="${idx}" style="width:${w}%;background:${c}" title="#${s.shot_number} · ${fx(s.start_s)}–${fx(s.end_s)}s"></div>`;
  }).join('');

  out.innerHTML = `
    <div class="an-head">
      <div>
        <h1>${esc(d.title)}</h1>
        <div class="an-head-meta">${esc(d.platform.toUpperCase())} · ${fx(d.duration_s)}s (${esc(d.aspect)}) · ${arr(d.shots).length} shots</div>
      </div>
      <div class="an-actions">
        <details class="export-menu">
          <summary>${esc(t('btn_export'))}</summary>
          <div class="export-pop">
            <button type="button" data-show-vmd="1">View VIDEO.md</button>
            <a href="${artifactUrl(d.slug, 'data/timeline.json')}" target="_blank" rel="noopener">timeline.json</a>
            ${d.editast_json_path ? `<a href="${artifactUrl(d.slug, d.editast_json_path)}" target="_blank" rel="noopener">edit.json (AST)</a>` : ''}
            ${d.fcpxml_path ? `<a href="${artifactUrl(d.slug, d.fcpxml_path)}" target="_blank" rel="noopener">FCPXML (Premiere/Resolve)</a>` : ''}
          </div>
        </details>
        <button class="btn-primary" type="button" data-act="to-script">${esc(t('btn_use_formula'))}</button>
      </div>
    </div>

    <div class="an-grid">
      <div class="player-card">
        <div class="viewport">
          <div class="frame-box">
            <video id="xray-video" src="${esc(videoSrc)}" poster="${esc(firstKf)}" playsinline preload="metadata"></video>
            <svg id="ov" viewBox="0 0 100 100" preserveAspectRatio="none"></svg>
            <div class="hud" id="hud"></div>
          </div>
        </div>
        <div class="controls">
          <button class="play-btn" id="btn-play" type="button">${esc(t('btn_play'))}</button>
          <div class="ov-toggles">
            ${[['thirds', t('ov_thirds')], ['subject', t('ov_subject')], ['safe', t('ov_safe')], ['hud', t('ov_hud')]].map(([k, l]) => `<button type="button" data-ov="${k}" aria-pressed="${S.overlay[k]}">${esc(l)}</button>`).join('')}
          </div>
          <span class="time-read" id="time-read">0.0s / ${fx(total)}s</span>
        </div>
        <div class="barcode" id="barcode">
          ${segs}
          <div class="b-hook" style="width:${hookPct}%"></div>
          <div class="b-head" id="b-head"></div>
        </div>
      </div>

      <div class="takeaways">
        <div class="t-card">
          <div class="t-label">${esc(t('t_hook'))}</div>
          <div class="t-main">${esc(human(d.hook?.archetype || 'Visual Hook'))}</div>
          <div class="t-sub">${esc(d.hook?.audio_line_0_3s ? `“${d.hook.audio_line_0_3s}”` : (d.hook?.visual_event_0_3s || ''))}</div>
          ${has(d.hook?.first_cut_s) ? `<div class="t-sub mono">${esc(t('first_cut_at', fx(d.hook.first_cut_s)))}</div>` : ''}
        </div>

        <div class="t-card">
          <div class="t-label">${esc(t('t_pace'))}</div>
          <div class="t-main">${esc(paceLabel)}${d.bpm ? ` · ${Math.round(d.bpm)} BPM` : ''}</div>
          <div class="t-sub">${esc(t('cut_every', fx(d.cuts_per_minute), fx(d.avg_shot_length_s)))}</div>
          <div class="t-sub" id="active-shot-line"></div>
        </div>

        <div class="t-card">
          <div class="t-label">${esc(t('t_color'))}</div>
          <div class="t-main">${esc(human(d.dominant_lighting))} · ${esc(human(d.dominant_color_temp))}</div>
          <div class="swatches">
            ${arr(d.dominant_palette).slice(0, 5).filter(c => hex(c.hex)).map(c => `<button type="button" data-copy="${c.hex}" style="background:${c.hex}">${c.hex}</button>`).join('')}
          </div>
          <div class="t-sub" style="font-size:11.5px;margin-top:6px">${esc(t('click_copy_hex'))}</div>
        </div>
      </div>
    </div>

    <div class="shot-strip" id="shot-strip">
      ${arr(d.shots).map((s, i) => `<button type="button" data-shot="${i}" aria-current="${i === S.shot}">
        ${s.keyframe_path ? `<img loading="${i < 10 ? 'eager' : 'lazy'}" decoding="sync" src="${artifactUrl(d.slug, s.keyframe_path)}" alt="Shot ${s.shot_number}">` : ''}
        <span class="mono">${fx(s.start_s)}s · ${esc(human(s.camera?.move))}</span>
      </button>`).join('')}
    </div>

    <details class="deep-fold">
      <summary>${esc(t('deep_fold_title'))}</summary>
      <div class="deep-body">
        ${d.hook?.hook_sheet_path ? `<img class="hook-sheet" src="${artifactUrl(d.slug, d.hook.hook_sheet_path)}" alt="0-3s Hook frames">` : ''}
        <div class="two-col">
          <div>
            <div class="t-label">${esc(t('k_keep'))}</div>
            <ul class="clean-list">${arr(d.pakuri_constants).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
          </div>
          <div>
            <div class="t-label">${esc(t('k_swap'))}</div>
            <ul class="clean-list">${arr(d.pakuri_variables).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
          </div>
        </div>
      </div>
    </details>
    <div id="vmd-drawer" hidden><pre class="code-box" id="vmd-code"></pre></div>`;

  bindPlayer();
  syncShot(false);
}

function bindPlayer() {
  const vid = $('#xray-video'), playBtn = $('#btn-play'), bar = $('#barcode');
  if (vid && playBtn) {
    playBtn.addEventListener('click', () => vid.paused ? vid.play() : vid.pause());
    vid.addEventListener('play', () => { playBtn.textContent = t('btn_pause'); });
    vid.addEventListener('pause', () => { playBtn.textContent = t('btn_play'); });
    vid.addEventListener('loadedmetadata', drawOverlay);
    vid.addEventListener('timeupdate', () => onTime(vid.currentTime));
  }
  if (bar) {
    let down = false;
    const seek = e => {
      const r = bar.getBoundingClientRect();
      const frac = Math.max(0, Math.min(1, (e.clientX - r.left) / Math.max(1, r.width)));
      const sec = frac * (S.dis.duration_s || 1);
      if (vid) vid.currentTime = sec;
      onTime(sec, true);
    };
    bar.addEventListener('mousedown', e => { down = true; seek(e); });
    window.addEventListener('mousemove', e => { if (down) seek(e); });
    window.addEventListener('mouseup', () => { down = false; });
  }
}

function onTime(sec, force = false) {
  const d = S.dis;
  if (!d) return;
  const total = Math.max(0.5, d.duration_s || 1);
  if ($('#b-head')) $('#b-head').style.left = `${Math.min(100, (sec / total) * 100).toFixed(2)}%`;
  if ($('#time-read')) $('#time-read').textContent = `${fx(sec)}s / ${fx(total)}s`;
  const idx = arr(d.shots).findIndex(s => sec >= s.start_s && sec < s.end_s);
  const next = idx >= 0 ? idx : Math.max(0, arr(d.shots).length - 1);
  if (next !== S.shot || force) { S.shot = next; syncShot(false); }
  drawHud(sec);
}

function drawHud(sec = null) {
  const hud = $('#hud');
  if (!hud || !S.dis) return;
  if (!S.overlay.hud) { hud.innerHTML = ''; return; }
  const s = arr(S.dis.shots)[S.shot];
  if (!s) { hud.innerHTML = ''; return; }
  const tNow = sec !== null ? sec : s.start_s;
  const left = Math.max(0, s.end_s - tNow);
  hud.innerHTML = `
    <div class="hud-top">
      <div style="display:flex;gap:6px">
        ${tNow < 3.0 ? '<span class="hud-tag hook">HOOK 0–3s</span>' : ''}
        <span class="hud-tag">#${String(s.shot_number).padStart(2, '0')} · ${esc(human(s.camera?.move))}</span>
      </div>
      <span class="hud-tag">-${fx(left)}s → CUT</span>
    </div>
    ${s.transcript_segment ? `<div class="hud-caption">“${esc(s.transcript_segment.slice(0, 88))}”</div>` : '<div></div>'}`;
}

function drawOverlay() {
  const svg = $('#ov'), vid = $('#xray-video');
  if (!svg || !S.dis) return;
  const s = arr(S.dis.shots)[S.shot];
  if (!s) return;
  const f = s.framing || {};
  let g = '';
  if (S.overlay.thirds) g += '<path d="M33.33 0V100M66.67 0V100M0 33.33H100M0 66.67H100" stroke="rgba(255,255,255,0.45)" stroke-dasharray="2 2"/>';
  if (S.overlay.subject) {
    for (const b of arr(f.boxes)) {
      if (Array.isArray(b.bbox) && b.bbox.length === 4) {
        const [x, y, w, h] = b.bbox.map(v => v * 100);
        g += `<rect x="${x}" y="${y}" width="${w}" height="${h}" stroke="#34d399" stroke-width="1.6"/>`;
      }
    }
  }
  if (S.overlay.safe) {
    const y = /top|upper/i.test(f.caption_safe_zone || '') ? 10 : 72;
    g += `<rect x="8" y="${y}" width="84" height="18" stroke="rgba(225,29,72,0.85)" stroke-dasharray="3 2" fill="rgba(225,29,72,0.1)"/>`;
  }
  svg.innerHTML = g;
}

function syncShot(seekVideo = true) {
  const s = arr(S.dis?.shots)[S.shot];
  if (!s) return;
  const vid = $('#xray-video');
  if (seekVideo && vid) {
    try { vid.currentTime = s.start_s + 0.05; } catch {}
    if ($('#b-head')) $('#b-head').style.left = `${((s.start_s / Math.max(0.5, S.dis.duration_s || 1)) * 100).toFixed(2)}%`;
  }
  drawOverlay();
  drawHud(vid ? vid.currentTime : s.start_s);
  $$('.b-seg').forEach((el, i) => el.classList.toggle('active', i === S.shot));
  $$('#shot-strip button').forEach((el, i) => el.setAttribute('aria-current', i === S.shot ? 'true' : 'false'));
  const line = $('#active-shot-line');
  if (line) {
    line.textContent = `Shot #${s.shot_number} (${fx(s.start_s)}–${fx(s.end_s)}s): ${human(s.framing?.shot_scale)} · ${human(s.camera?.move)}`;
  }
}

/* ---------- STEP 3: SCRIPT ---------- */
function renderRefPicker() {
  const el = $('#ref-picker');
  if (!el) return;
  if (!S.ws.dissections.length) {
    el.innerHTML = `<span class="g-sub">${esc(t('no_refs'))}</span>`;
    return;
  }
  el.innerHTML = S.ws.dissections.map(d => `
    <button class="ref-chip" type="button" data-pick="${esc(d.slug)}" aria-pressed="${S.picked.has(d.slug)}">
      <img src="${artifactUrl(d.slug, 'frames/shot_01.jpg')}" alt="" onerror="this.style.display='none'">
      <span>${esc(d.title || d.slug)}</span>
    </button>`).join('');
}

function bpArtifactUrl(bpId, rel) {
  if (!bpId || !rel) return '';
  return `/api/blueprints/${enc(bpId)}/artifact/${rel.split('/').map(enc).join('/')}?project_id=${enc(S.projectId)}&t=${Date.now()}`;
}

function shotFrameUrl(slug, shotNum = 1) {
  if (!slug) return '';
  const n = Math.max(1, Number(shotNum) || 1);
  return artifactUrl(slug, `frames/shot_${String(n).padStart(2, '0')}.jpg`);
}

function renderScript() {
  const bp = S.bp, out = $('#script-out');
  $('#btn-copy-script').hidden = !bp;
  if (!bp) {
    out.innerHTML = `<div class="empty-box">${esc(t('empty_script'))}</div>`;
    return;
  }

  // 1. Best-Case Comparison & Adaptation Map
  const refs = arr(bp.reference_summaries).length
    ? arr(bp.reference_summaries)
    : arr(bp.source_dissections).map(slug => {
        const d = S.ws.dissections.find(x => x.slug === slug);
        return d ? {
          slug: d.slug, title: d.title || d.slug, duration_s: d.duration_s,
          cuts_per_minute: d.cuts_per_minute, hook_archetype: d.hook_archetype,
          palette: arr(d.dominant_palette).map(c => c.hex || c),
          key_strength: `${d.hook_archetype || 'Hook'} · ${fx(d.cuts_per_minute)} CPM`,
        } : null;
      }).filter(Boolean);

  const cmpHtml = (refs.length || arr(bp.adaptation_strategy).length) ? `
    <div class="cmp-wrap">
      <span class="section-kicker" style="margin-bottom:4px">${esc(t('cmp_title'))}</span>
      ${refs.length ? `<div class="cmp-cards">${refs.map(r => `
        <div class="cmp-card">
          <img src="${shotFrameUrl(r.slug, 1)}" alt="" onerror="this.style.display='none'">
          <div style="min-width:0;flex:1">
            <b>${esc(r.title)}</b>
            <span>${esc(r.key_strength || `${fx(r.cuts_per_minute)} CPM`)}</span>
            <div class="dots">${arr(r.palette).slice(0, 5).filter(hex).map(c => `<i style="background:${c}"></i>`).join('')}</div>
          </div>
        </div>`).join('')}</div>` : ''}
      ${arr(bp.adaptation_strategy).length ? `<ul class="adapt-list">${bp.adaptation_strategy.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
    </div>` : '';

  // 2. Provenance-Backed 0-3s Hook Cards (top 3 + expandable rest)
  const hooks = arr(bp.hook_variants);
  const top3 = hooks.slice(0, 3);
  const rest = hooks.slice(3);
  const fallbackSlug = arr(bp.source_dissections)[0] || S.dis?.slug || '';

  const hookCard = (h, idx) => {
    const srcSlug = h.source_slug || fallbackSlug;
    const srcShot = h.source_shot || 1;
    const refImg = shotFrameUrl(srcSlug, srcShot);
    const provText = h.borrowed_element || h.inspired_by || (srcSlug ? `${srcSlug} #${String(srcShot).padStart(2, '0')}` : '');
    const isActive = idx === S.activeHookIdx;
    const hCode = String.fromCharCode(65 + (idx % 26));
    return `<article class="h-card ${isActive ? 'active-hook' : ''}">
      <div class="h-ref">
        ${refImg ? `<img src="${refImg}" alt="Borrowed reference shot" onerror="this.src='${shotFrameUrl(srcSlug, 1)}'">` : ''}
        <span>HOOK ${hCode} · ${srcSlug ? `${esc(srcSlug.slice(0, 14))} #${String(srcShot).padStart(2, '0')}` : esc(t('orig_ref'))}</span>
      </div>
      <div>
        <div class="h-top-row">
          ${provText ? `<div class="prov-pill">← <b>${esc(srcSlug || 'Ref')} #${String(srcShot).padStart(2, '0')}</b> · ${esc(provText)}</div>` : '<span></span>'}
          <button type="button" class="hook-apply-btn ${isActive ? 'applied' : ''}" data-apply-hook="${idx}">${esc(isActive ? t('btn_applied_hook') : t('btn_apply_hook'))}</button>
        </div>
        <div class="h-kicker">HOOK ${hCode} · ${esc(human(h.archetype))} · ${esc(h.time_window)}</div>
        <div class="h-quote" contenteditable="true" data-edit-hook="${idx}" data-hfield="spoken_line">${esc(h.spoken_line)}</div>
        <div class="h-caption" contenteditable="true" data-edit-hook="${idx}" data-hfield="on_screen_text">${esc(h.on_screen_text)}</div>
        <p class="h-dir">${esc(h.visual_direction)}</p>
        <details class="h-more">
          <summary>${esc(t('more_cues'))}</summary>
          <div class="h-more-grid">
            <div><b>Framing:</b> ${esc(h.person_placement)}</div>
            <div><b>Camera:</b> ${esc(h.camera_and_motion)}</div>
            <div><b>Color:</b> ${esc(h.color_and_lighting)}</div>
            <div><b>Audio:</b> ${esc(h.audio_cue)}</div>
          </div>
        </details>
      </div>
    </article>`;
  };

  // 3. Editable Visual Storyboard Grid with AI Frame Generation
  const beats = arr(bp.storyboard);
  const bar = beats.length ? `<div class="t-bar">${beats.map(b => {
    const role = String(b.narrative_role || '').toLowerCase();
    return `<div class="t-seg ${role === 'hook' ? 'hook' : ''}" style="flex:${Math.max(1, +b.duration_s || 3)}">${esc(role.toUpperCase())} ${fx(b.duration_s)}s</div>`;
  }).join('')}</div>` : '';

  const sceneCards = beats.map((b, idx) => {
    const srcSlug = b.source_slug || fallbackSlug;
    const srcShot = b.source_shot || 1;
    const hasGen = Boolean(b.generated_image_path);
    const imgSrc = hasGen ? bpArtifactUrl(bp.blueprint_id, b.generated_image_path) : shotFrameUrl(srcSlug, srcShot);
    const isHook = String(b.narrative_role || '').toLowerCase() === 'hook';
    return `<article class="sb-card" data-beat-idx="${idx}">
      <div class="sb-frame">
        ${imgSrc ? `<img class="${hasGen ? '' : 'ref-dim'}" src="${imgSrc}" alt="Scene ${b.beat_number}" onerror="this.style.display='none'">` : ''}
        <div class="sb-frame-top">
          <span class="sb-num ${isHook ? 'hook' : ''}">#${String(b.beat_number).padStart(2, '0')} · ${esc(b.time_range)} · ${esc(String(b.narrative_role || '').toUpperCase())}</span>
        </div>
        <div class="sb-frame-btns">
          <span class="sb-ref-badge">${hasGen ? 'AI STORYBOARD' : (srcSlug ? `REF: ${esc(srcSlug.slice(0, 14))} #${String(srcShot).padStart(2, '0')}` : 'NO IMAGE')}</span>
          <button type="button" class="sb-gen-btn" data-gen-beat="${b.beat_number}">${esc(hasGen ? t('btn_regen_img') : t('btn_gen_img'))}</button>
        </div>
      </div>
      <div class="sb-body">
        ${b.borrowed_element ? `<div class="sb-borrowed">← <b>${esc(srcSlug || 'Ref')} #${String(srcShot).padStart(2, '0')}</b>: ${esc(b.borrowed_element)}</div>` : ''}
        <div class="sb-field">
          <label>${esc(t('lbl_say'))}</label>
          <textarea rows="2" data-edit-beat="${idx}" data-bfield="spoken_script">${esc(b.spoken_script)}</textarea>
        </div>
        <div class="sb-field">
          <label>${esc(t('lbl_osd'))}</label>
          <input class="mono-in" data-edit-beat="${idx}" data-bfield="on_screen_text" value="${esc(b.on_screen_text)}">
        </div>
        <div class="sb-field">
          <label>${esc(t('lbl_vis'))}</label>
          <textarea rows="2" data-edit-beat="${idx}" data-bfield="visual_action">${esc(b.visual_action)}</textarea>
        </div>
        <details class="h-more">
          <summary>${esc(t('lbl_prompt'))}</summary>
          <div style="display:grid;gap:6px;margin-top:8px">
            <div class="sb-field">
              <label>${esc(t('lbl_swap_ref'))}</label>
              <div class="ref-swap-row">
                <select data-swap-slug="${idx}">
                  <option value="">—</option>
                  ${S.ws.dissections.map(d => `<option value="${esc(d.slug)}" ${d.slug === srcSlug ? 'selected' : ''}>${esc(d.title || d.slug)}</option>`).join('')}
                </select>
                <input type="number" min="1" max="50" data-swap-shot="${idx}" value="${srcShot}" title="Shot #">
              </div>
            </div>
            <div class="sb-field">
              <label>Image Prompt</label>
              <textarea rows="2" data-edit-beat="${idx}" data-bfield="image_prompt">${esc(b.image_prompt || '')}</textarea>
            </div>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px">
              <div class="sb-field"><label>Scale</label><input data-edit-beat="${idx}" data-bfield="shot_scale" value="${esc(b.shot_scale)}"></div>
              <div class="sb-field"><label>Camera</label><input data-edit-beat="${idx}" data-bfield="camera_move" value="${esc(b.camera_move)}"></div>
            </div>
          </div>
        </details>
        <div class="sb-foot">
          <div class="dots">${arr(b.color_tokens).filter(hex).map(c => `<i style="background:${c}" title="${c}"></i>`).join('')}</div>
          <div class="sb-mini-acts">
            <button type="button" data-move-beat="${idx}" data-dir="-1" title="Move left">←</button>
            <button type="button" data-move-beat="${idx}" data-dir="1" title="Move right">→</button>
            <button type="button" class="del" data-del-beat="${idx}" title="Delete scene">×</button>
          </div>
        </div>
      </div>
    </article>`;
  }).join('');

  out.innerHTML = `
    ${cmpHtml}
    <div class="hook-cards">${top3.map((h, i) => hookCard(h, i)).join('')}</div>
    ${rest.length ? `<details class="deep-fold"><summary>${esc(t('show_more_hooks', rest.length))}</summary><div class="hook-cards" style="margin-top:14px">${rest.map((h, i) => hookCard(h, i + 3)).join('')}</div></details>` : ''}

    <div class="sb-toolbar">
      <h2>${esc(t('sb_title'))} (${beats.length})</h2>
      <div class="sb-tools">
        <button type="button" class="btn-secondary btn-sm" data-act="add-scene">${esc(t('btn_add_scene'))}</button>
        <button type="button" class="btn-secondary btn-sm" data-act="gen-all-img">${esc(t('btn_gen_all_img'))}</button>
        <a class="btn-secondary btn-sm" style="display:inline-flex;align-items:center" href="/api/blueprints/${enc(bp.blueprint_id)}/sheet?project_id=${enc(S.projectId)}" target="_blank" rel="noopener">${esc(t('btn_print_sheet'))}</a>
        <button type="button" id="btn-save-sb" class="btn-primary btn-sm ${S.sbDirty ? 'btn-save-dirty' : ''}" data-act="save-sb">${esc(t('btn_save_sb'))}</button>
      </div>
    </div>
    ${bar}
    <div class="sb-grid">${sceneCards}</div>

    ${(() => {
      const ls = bp.launch_strategy || {};
      const chs = arr(ls.channel_plays);
      const ros = arr(ls.rollout_plan);
      if (!chs.length && !ls.positioning_angle) return '';
      return `<section class="ls-wrap">
        <h2 style="font-size:19px;font-weight:700;letter-spacing:-0.02em">${esc(t('ls_title'))}</h2>
        <div class="ls-head-card">
          <div class="t-label" style="margin:0">${esc(t('ls_pos'))}</div>
          <div class="ls-pos">${esc(ls.positioning_angle || '')}</div>
          ${ls.target_enemy ? `<div class="g-sub"><b>Enemy:</b> ${esc(ls.target_enemy)}</div>` : ''}
          ${ls.hook_test_protocol ? `<div class="ls-proto"><b>${esc(t('ls_proto'))}:</b> ${esc(ls.hook_test_protocol)}</div>` : ''}
        </div>
        ${chs.length ? `<div class="ls-channels">${chs.map(cp => `
          <article class="ch-card">
            <div class="ch-top">
              <div><div class="ch-name">${esc(cp.channel)}</div><div class="ch-fmt">${esc(cp.format_spec)}</div></div>
              <button type="button" class="text-btn" data-copy="${esc(cp.post_copy)}">${esc(t('btn_copy_post'))}</button>
            </div>
            <div class="ch-copy">${esc(cp.post_copy)}</div>
            <div class="ch-tactic">${esc(cp.distribution_tactic)}</div>
            <div class="ch-kpi">KPI · ${esc(cp.kpi_target)}</div>
          </article>`).join('')}</div>` : ''}
        ${ros.length ? `<div>
          <span class="section-kicker">${esc(t('ls_rollout'))}</span>
          <div class="rollout-grid">${ros.map(st => `
            <div class="ro-card">
              <div class="ro-day">${esc(st.day)}</div>
              <div class="ro-act">${esc(st.action)}</div>
              <div class="ro-asset">${esc(st.asset)}</div>
            </div>`).join('')}</div>
        </div>` : ''}
      </section>`;
    })()}

    <details class="deep-fold">
      <summary>${esc(t('platform_tips'))}</summary>
      <ul class="clean-list" style="margin-top:10px">
        ${Object.entries(bp.platform_adaptations || {}).map(([k, v]) => `<li><b>${esc(human(k).toUpperCase())}:</b> ${esc(v)}</li>`).join('')}
      </ul>
    </details>`;
}

function markDirty() {
  S.sbDirty = true;
  const btn = $('#btn-save-sb');
  if (btn) btn.classList.add('btn-save-dirty');
}

async function saveStoryboardEdits(silent = false) {
  if (!S.bp) return;
  const updated = await api(`/api/blueprints/${enc(S.bp.blueprint_id)}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      hook_variants: S.bp.hook_variants,
      storyboard: S.bp.storyboard,
    }),
  });
  S.bp = updated;
  S.sbDirty = false;
  const btn = $('#btn-save-sb');
  if (btn) btn.classList.remove('btn-save-dirty');
  if (!silent) toast(t('saved_sb'));
}

async function generateScript() {
  const p = S.project || {};
  const prod = p.product_name || p.name || 'My Product';
  const summ = p.product_summary || prod;
  const disSlugs = [...S.picked].filter(s => S.ws.dissections.some(d => d.slug === s));
  await busy('script', t('busy_script'), [$('#btn-gen-script')], async () => {
    S.bp = await api('/api/blueprints', {
      json: {
        product_name: prod,
        product_summary: summ,
        target_audience: p.target_audience || 'indie founders, developers, creators',
        promo_goal: p.promo_goal || 'viral awareness and signups',
        research_run_id: S.run?.run_id || null,
        dissection_slugs: disSlugs,
        language: LANG,
      },
    });
    S.sbDirty = false;
    await refreshWorkspace();
    renderScript();
  });
}

async function genSingleBeatImage(beatNum) {
  if (!S.bp) return;
  if (S.sbDirty) await saveStoryboardEdits(true);
  const beat = arr(S.bp.storyboard).find(b => b.beat_number === beatNum);
  await busy('script', t('busy_img', beatNum), $$(`[data-gen-beat="${beatNum}"]`), async () => {
    S.bp = await api(`/api/blueprints/${enc(S.bp.blueprint_id)}/beats/${beatNum}/image`, {
      json: { prompt: beat?.image_prompt || null, use_reference_style: true },
    });
    renderScript();
  });
}

async function genAllBeatImages() {
  if (!S.bp) return;
  if (S.sbDirty) await saveStoryboardEdits(true);
  await busy('script', t('busy_all_img'), $$('[data-act="gen-all-img"], [data-gen-beat]'), async () => {
    S.bp = await api(`/api/blueprints/${enc(S.bp.blueprint_id)}/images`, { json: {} });
    renderScript();
  });
}

/* ---------- Project Modal ---------- */
function openProjModal(mode = 'edit') {
  S.pmode = mode;
  $$('[data-pmode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.pmode === mode));
  const f = $('#proj-form');
  if (mode === 'edit' && S.project) {
    f.elements.name.value = S.project.name || '';
    f.elements.product_summary.value = S.project.product_summary || '';
    f.elements.target_audience.value = S.project.target_audience || '';
    f.elements.promo_goal.value = S.project.promo_goal || '';
  } else {
    f.reset();
  }
  $('#proj-modal').hidden = false;
  f.elements.name.focus();
}

/* ---------- Events ---------- */
document.addEventListener('click', async e => {
  const card = e.target.closest('.g-card');
  if (card) {
    const url = card.dataset.cardUrl;
    if (card.dataset.cardVideo === '1') await analyzeUrl(url, card.dataset.cardTitle);
    else window.open(url, '_blank', 'noopener');
    return;
  }

  const b = e.target.closest('button');
  if (!b) return;
  if (b.id === 'lang-toggle') {
    LANG = LANG === 'ko' ? 'en' : 'ko';
    localStorage.setItem('vp_lang', LANG);
    applyI18n(); renderProjectChrome(); renderFind(); renderAnalyze(); renderScript();
    return;
  }
  if (b.id === 'btn-proj-menu') { openProjModal('new'); return; }
  if (b.id === 'btn-edit-brief') { openProjModal('edit'); return; }
  if (b.id === 'btn-proj-close') { $('#proj-modal').hidden = true; return; }
  if (b.id === 'btn-gen-script') { await generateScript(); return; }
  if (b.id === 'btn-copy-script' && S.bp) {
    const md = await api(`/api/blueprints/${enc(S.bp.blueprint_id)}/md/blueprint`).catch(() => '');
    if (md) copy(md);
    return;
  }

  const d = b.dataset;
  if (d.step) goStep(d.step);
  else if (d.pmode) openProjModal(d.pmode);
  else if (d.fmode) {
    S.fmode = d.fmode;
    syncFindPills();
    if (d.fmode === 'trending' && !S.trend) await loadTrending($('#trend-region').value);
    else renderFind();
  } else if (d.openDis) {
    S.dis = await api(`/api/dissections/${enc(d.openDis)}`).catch(() => null);
    S.shot = 0;
    if (S.dis) { S.picked.add(S.dis.slug); renderRefPicker(); renderAnalyze(); goStep('analyze'); }
  } else if (d.shot !== undefined) { S.shot = +d.shot; syncShot(true); }
  else if (d.ov) {
    S.overlay[d.ov] = !S.overlay[d.ov];
    b.setAttribute('aria-pressed', S.overlay[d.ov]);
    drawOverlay(); drawHud();
  } else if (d.copy) copy(d.copy);
  else if (d.act === 'to-script') {
    if (S.dis) { S.picked.add(S.dis.slug); renderRefPicker(); }
    goStep('script');
  } else if (d.pick) {
    S.picked.has(d.pick) ? S.picked.delete(d.pick) : S.picked.add(d.pick);
    b.setAttribute('aria-pressed', S.picked.has(d.pick));
  } else if (d.applyHook !== undefined && S.bp) {
    const idx = +d.applyHook;
    const h = S.bp.hook_variants[idx];
    const b0 = S.bp.storyboard[0];
    if (h && b0) {
      S.activeHookIdx = idx;
      b0.spoken_script = h.spoken_line;
      b0.on_screen_text = h.on_screen_text;
      b0.visual_action = h.visual_direction;
      if (h.person_placement) b0.person_placement = h.person_placement;
      if (h.camera_and_motion) b0.camera_move = h.camera_and_motion.slice(0, 36);
      if (h.source_slug) b0.source_slug = h.source_slug;
      if (h.source_shot) b0.source_shot = h.source_shot;
      if (h.borrowed_element) b0.borrowed_element = h.borrowed_element;
      markDirty();
      renderScript();
      toast(t('hook_applied_toast'));
    }
  } else if (d.genBeat) {
    await genSingleBeatImage(+d.genBeat);
  } else if (d.act === 'gen-all-img') {
    await genAllBeatImages();
  } else if (d.act === 'save-sb') {
    await saveStoryboardEdits();
  } else if (d.act === 'add-scene' && S.bp) {
    const n = arr(S.bp.storyboard).length + 1;
    const pal = arr(S.bp.recommended_visual_system?.palette).slice(0, 3);
    S.bp.storyboard.push({
      beat_number: n,
      time_range: `${(n - 1) * 5}.0s - ${n * 5}.0s`,
      duration_s: 5.0,
      narrative_role: 'body',
      shot_scale: 'MCU',
      person_placement: 'center',
      camera_move: 'static',
      visual_action: LANG === 'ko' ? '새 장면 연출을 입력하세요' : 'Describe this new scene',
      spoken_script: LANG === 'ko' ? '새 대사를 입력하세요' : 'Write spoken line here',
      on_screen_text: 'NEW SCENE',
      color_tokens: pal,
      audio_and_sfx: '',
      editing_note: '',
      source_slug: arr(S.bp.source_dissections)[0] || '',
      source_shot: 1,
      borrowed_element: LANG === 'ko' ? '사용자 추가 씬' : 'Custom added scene',
      image_prompt: '',
      generated_image_path: null,
    });
    markDirty();
    renderScript();
  } else if (d.moveBeat !== undefined && S.bp) {
    const i = +d.moveBeat, j = i + (+d.dir);
    if (j >= 0 && j < S.bp.storyboard.length) {
      const tmp = S.bp.storyboard[i];
      S.bp.storyboard[i] = S.bp.storyboard[j];
      S.bp.storyboard[j] = tmp;
      S.bp.storyboard.forEach((b, k) => { b.beat_number = k + 1; });
      markDirty();
      renderScript();
    }
  } else if (d.delBeat !== undefined && S.bp) {
    S.bp.storyboard.splice(+d.delBeat, 1);
    S.bp.storyboard.forEach((b, k) => { b.beat_number = k + 1; });
    markDirty();
    renderScript();
  } else if (d.showVmd && S.dis) {
    const drawer = $('#vmd-drawer');
    drawer.hidden = !drawer.hidden;
    if (!drawer.hidden) {
      $('#vmd-code').textContent = await api(`/api/dissections/${enc(S.dis.slug)}/layer/VIDEO.md`).catch(err => err.message);
    }
  }
});

$('#proj-modal').addEventListener('click', e => {
  if (e.target.id === 'proj-modal') $('#proj-modal').hidden = true;
});

$('#proj-form').addEventListener('submit', async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = {
    name: fd.get('name').trim(),
    product_name: fd.get('name').trim(),
    product_summary: fd.get('product_summary').trim(),
    target_audience: fd.get('target_audience').trim(),
    promo_goal: fd.get('promo_goal').trim(),
  };
  if (S.pmode === 'new') {
    const created = await api('/api/projects', { json: payload });
    $('#proj-modal').hidden = true;
    await switchProject(created.project_id);
    toast(t('created_proj'));
  } else {
    await api(`/api/projects/${enc(S.projectId)}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    $('#proj-modal').hidden = true;
    await refreshWorkspace();
    toast(t('saved_proj'));
  }
});

$('#project-select').addEventListener('change', e => switchProject(e.target.value));
$('#platform-filter').addEventListener('change', e => { S.platform = e.target.value; renderFind(); });
$('#archetype-filter').addEventListener('change', e => { S.archetype = e.target.value; renderFind(); });
$('#trend-region').addEventListener('change', e => loadTrending(e.target.value));

$('#find-form').addEventListener('submit', e => {
  e.preventDefault();
  runFind(e.target.elements.query.value);
});

$('#upload').addEventListener('change', async e => {
  const file = e.target.files[0];
  if (!file) return;
  const fd = new FormData();
  fd.append('file', file);
  goStep('analyze');
  await busy('analyze', t('busy_dissect'), [], async () => {
    S.dis = await api('/api/dissect/upload', { method: 'POST', body: fd });
    S.shot = 0;
    S.picked.add(S.dis.slug);
    await refreshWorkspace();
    renderAnalyze();
  });
  e.target.value = '';
});

document.addEventListener('keydown', e => {
  if (S.step !== 'analyze' || !S.dis || e.target.closest('input, textarea, select')) return;
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault();
    const n = arr(S.dis.shots).length;
    S.shot = Math.max(0, Math.min(n - 1, S.shot + (e.key === 'ArrowRight' ? 1 : -1)));
    syncShot(true);
  } else if (e.key === ' ') {
    const v = $('#xray-video');
    if (v) { e.preventDefault(); v.paused ? v.play() : v.pause(); }
  }
});


document.addEventListener('input', e => {
  const el = e.target;
  if (el.dataset?.editBeat !== undefined && S.bp) {
    const b = S.bp.storyboard[+el.dataset.editBeat];
    if (b) { b[el.dataset.bfield] = el.value; markDirty(); }
  } else if (el.dataset?.editHook !== undefined && S.bp) {
    const h = S.bp.hook_variants[+el.dataset.editHook];
    if (h) { h[el.dataset.hfield] = el.textContent.trim(); markDirty(); }
  }
});


document.addEventListener('change', e => {
  const el = e.target;
  if (el.dataset?.swapSlug !== undefined && S.bp) {
    const b = S.bp.storyboard[+el.dataset.swapSlug];
    if (b) {
      b.source_slug = el.value;
      b.source_shot = 1;
      b.generated_image_path = null;
      markDirty();
      renderScript();
    }
  } else if (el.dataset?.swapShot !== undefined && S.bp) {
    const b = S.bp.storyboard[+el.dataset.swapShot];
    if (b) {
      b.source_shot = Math.max(1, Number(el.value) || 1);
      b.generated_image_path = null;
      markDirty();
      renderScript();
    }
  }
});

/* ---------- Init ---------- */
(async function init() {
  applyI18n();
  const hash = location.hash.slice(1);
  if (['find', 'analyze', 'script'].includes(hash)) goStep(hash);
  api('/api/best-cases').then(r => { S.bestCases = arr(r.best_cases); if (S.fmode === 'best') renderFind(); }).catch(() => {});
  await switchProject(S.projectId);
})();
