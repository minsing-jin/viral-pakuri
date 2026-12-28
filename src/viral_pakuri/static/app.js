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
    step_order: 'Order', step_find: 'Find', step_analyze: 'Analyze', step_script: 'Storyboard', order_h1: 'What are you promoting?', ph_order: 'Describe your product in one line, or paste a video URL…', order_hint: '2–3 quick questions · paste URL to analyze immediately', order_reset: 'New order', order_go: 'Confirm & Start Deep Research →', order_tweak: 'Adjust', order_ready_tag: 'ORDER READY', starters: ['Consumer mobile app (price/shopping)', 'AI developer tool launch', 'SaaS product demo'],
    pm_title: 'Project Brief', pm_edit: 'Current project', pm_new: 'New project',
    f_proj_name: 'Product / Campaign name', f_proj_summary: 'What are you promoting? (1 line)',
    f_audience: 'Target audience', f_goal: 'Goal', btn_save: 'Save',
    ph_name: 'e.g. viral-pakuri', ph_promoting: 'What it does and why viewers should care…',
    ph_audience: 'indie founders, developers, creators', ph_goal: 'launch awareness and signups',
    h_find: 'Find what already works', btn_edit_brief: 'Edit brief',
    ph_cmd: 'Deep research any topic across YouTube · Reddit · X · TikTok… or paste a video URL',
    btn_upload: 'Upload MP4', btn_go: 'Deep Research', btn_go_url: 'Analyze URL', rs_scanned: '4-Platform Deep Research', rs_outliers: 'outliers', rs_insights: 'Scan details ▾', rs_pains: 'Audience Pain Points (Reddit · X)', rs_angles: 'Winning Promo Angles',
    f_breakouts: 'Breakouts (3×+)', f_all: 'All results', f_trending: 'Trending Shorts', f_best: 'Hall of Fame (13)', ls_title: 'Launch & Marketing Playbook', ls_pos: 'Positioning & Enemy', ls_proto: '2026 Modular Hook A/B/C Test Protocol', ls_rollout: 'Launch Rollout (D-3 → D+7)', btn_copy_post: 'Copy post', tab_board: 'Storyboard', tab_launch: 'Launch Playbook', lbl_open_hook: 'Opening Hook (0–3s)', btn_animatic: '▶ Preview 30s', anim_pause: '⏸ Pause', anim_play: '▶ Play', anim_close: 'Close', ins_editing: 'Editing Scene', refs_fold: 'Reference comparison', btn_rea: 'rea-video Deep Check', btn_rea_report: 'rea-video Report', busy_rea: 'Running rea-video module (live/AI/3D/code classification + report.html)...', t_rea: '4 · Production Verdict (rea-video)',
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
    busy_search: 'Running multi-round deep research across YouTube, Reddit, X, and TikTok', busy_trends: 'Loading live trending shorts',
    busy_dissect: 'Dissecting hook, pacing, framing, and color', busy_script: 'Writing your Pakuri script',
    copied: 'Copied', saved_proj: 'Project saved', created_proj: 'New project created', cmp_title: 'Selected Best Cases & Adaptation Map', sb_title: 'Editable Visual Storyboard', btn_add_scene: '+ Add scene', btn_gen_all_img: 'Generate all frames', btn_save_sb: 'Save edits', saved_sb: 'Storyboard saved', btn_print_sheet: 'Print / PDF Sheet', btn_apply_hook: 'Apply to Scene #01', btn_applied_hook: 'Active in #01 ✓', hook_applied_toast: 'Applied hook to Scene #01', lbl_swap_ref: 'Reference Video & Shot #', btn_gen_img: 'Generate frame', btn_regen_img: 'Regenerate', lbl_say: 'Spoken line', lbl_osd: 'On-screen text', lbl_vis: 'Visual direction', lbl_prompt: 'Image prompt & camera', busy_img: n => `Generating image for Scene #${n}`, busy_all_img: 'Generating storyboard frames',
  },
  ko: {
    step_order: '오더', step_find: '찾기', step_analyze: '분석', step_script: '스토리보드', order_h1: '무엇을 홍보할 건가요?', ph_order: '홍보할 제품·아이디어를 한 줄로 던지거나 영상 URL을 붙여넣으세요…', order_hint: '2~3번 질문 후 바로 찾기·분석·스토리보드로 연결', order_reset: '새 오더', order_go: '이 오더로 딥리서치 시작 →', order_tweak: '조금 수정', order_ready_tag: '오더 확정', starters: ['오프라인 매장 가격 비교 앱 (B2C)', 'AI 개발자 오픈소스 툴 론칭', 'SaaS 프로덕트 데모 영상'],
    pm_title: '프로젝트 브리프', pm_edit: '현재 프로젝트 수정', pm_new: '새 프로젝트 만들기',
    f_proj_name: '제품 / 캠페인 이름', f_proj_summary: '무엇을 홍보하나요? (한 줄)',
    f_audience: '타겟 오디언스', f_goal: '홍보 목표', btn_save: '저장',
    ph_name: '예: 내 SaaS 앱', ph_promoting: '핵심 기능과 시청자가 멈춰 볼 이유를 한 줄로…',
    ph_audience: '인디 파운더, 개발자, 크리에이터', ph_goal: '론칭 인지도 및 가입 전환',
    h_find: '이미 터진 레퍼런스 찾기', btn_edit_brief: '브리프 수정',
    ph_cmd: '주제·키워드로 YouTube · Reddit · X · TikTok 전수 딥리서치… 또는 영상 URL',
    btn_upload: 'MP4 업로드', btn_go: '딥리서치', btn_go_url: 'URL 분석', rs_scanned: '4플랫폼 전수 딥리서치', rs_outliers: '이상치', rs_insights: '스캔 상세 ▾', rs_pains: '오디언스 페인포인트 (Reddit · X)', rs_angles: '추천 프로모션 앵글',
    f_breakouts: '떡상 이상치 (3×+)', f_all: '전체 결과', f_trending: '지금 뜨는 쇼츠', f_best: '베스트케이스 (13)', ls_title: '론칭 & 마케팅 실행 전략', ls_pos: '포지셔닝 · 타겟 적(Enemy)', ls_proto: '2026 현업 훅 A/B/C 합격 기준', ls_rollout: 'D-3 → D+7 론칭 타임라인', btn_copy_post: '카피 복사', tab_board: '스토리보드', tab_launch: '론칭 전략', lbl_open_hook: '오프닝 훅 (0–3초)', btn_animatic: '▶ 30초 미리보기', anim_pause: '⏸ 일시정지', anim_play: '▶ 재생', anim_close: '닫기', ins_editing: '선택된 씬 편집', refs_fold: '참고 베스트케이스 비교', btn_rea: 'rea-video 정밀 판별', btn_rea_report: 'rea-video 리포트', busy_rea: 'rea-video 모듈 실행 중 (실사/AI/3D/코드 판별 + report.html 생성)...', t_rea: '4 · 제작방식 판별 (rea-video)',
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
    busy_search: 'YouTube · Reddit · X · TikTok 4플랫폼 전수 딥리서치 중', busy_trends: '실시간 급상승 쇼츠 불러오는 중',
    busy_dissect: '영상 훅 · 컷 리듬 · 구도 · 색감 해부 중', busy_script: '내 파쿠리 대본 작성 중',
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
  step: 'order',
  chat: [],
  chatChips: [],
  chatOrder: null,
  chatBusy: false,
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
  sbTab: 'board',
  selBeat: 0,
  anim: { open: false, playing: false, elapsed: 0, raf: null, lastTs: 0 },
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
  ['order', 'find', 'analyze', 'script'].forEach(v => { const el = $(`#view-${v}`); if (el) el.hidden = v !== name; });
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
  const bl = $('#proj-brief-line');
  if (bl) bl.textContent = p.product_summary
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



/* ---------- STEP 1: SINGLE-COLUMN DIRECTOR ORDER CHAT ---------- */
function renderOrder() {
  const shell = $('#order-shell');
  const stream = $('#order-stream');
  const starters = $('#order-starters');
  const resetBtn = $('#btn-order-reset');
  if (!shell || !stream) return;

  const active = S.chat.length > 0 || S.chatBusy;
  shell.classList.toggle('conversing', active);
  stream.hidden = !active;
  if (resetBtn) resetBtn.hidden = !active;

  // Render starter chips when empty
  if (starters && !active) {
    const list = arr(t('starters'));
    starters.innerHTML = list.map(s => `<button type="button" class="c-chip" data-chat-chip="${esc(s)}">${esc(s)}</button>`).join('');
  }

  // Render clean single-column thread
  let html = S.chat.map((m, i) => {
    const isLastAi = m.role === 'assistant' && i === S.chat.length - 1;
    const chipsHtml = (isLastAi && !S.chatBusy && !S.chatOrder && arr(S.chatChips).length)
      ? `<div class="c-chips">${S.chatChips.map(c => `<button type="button" class="c-chip" data-chat-chip="${esc(c)}">${esc(c)}</button>`).join('')}</div>`
      : '';
    return `<div class="c-msg ${m.role === 'user' ? 'user' : 'ai'}">
      ${m.role === 'assistant' ? '<span class="c-role">DIRECTOR</span>' : ''}
      <div class="c-bubble">${esc(m.content)}</div>
      ${chipsHtml}
    </div>`;
  }).join('');

  if (S.chatBusy) {
    html += `<div class="c-msg ai"><span class="c-role">DIRECTOR</span><div class="c-typing"><i></i><i></i><i></i></div></div>`;
  }

  if (S.chatOrder && !S.chatBusy) {
    const o = S.chatOrder;
    const lines = arr(o.summary_lines).length
      ? arr(o.summary_lines)
      : [
          `${arr(o.platforms).map(p => p.toUpperCase()).join(' · ')}`,
          o.recommended_format,
          o.hook_angle,
        ].filter(Boolean);
    html += `<div class="order-confirm">
      <div class="oc-top">
        <div class="oc-title">${esc(o.product_name)} — ${esc(o.product_summary)}</div>
        <span class="oc-tag">${esc(t('order_ready_tag'))}</span>
      </div>
      <ul class="oc-lines">${lines.map(l => `<li>${esc(l)}</li>`).join('')}</ul>
      <div class="oc-acts">
        <button type="button" class="oc-go" data-act="confirm-order">${esc(t('order_go'))}</button>
        <button type="button" class="text-btn" data-act="tweak-order">${esc(t('order_tweak'))}</button>
      </div>
    </div>`;
  }

  stream.innerHTML = html;
  const sendBtn = $('#btn-order-send');
  if (sendBtn) sendBtn.disabled = S.chatBusy;
}

async function sendOrderMessage(text) {
  const msg = (text || '').trim();
  if (!msg || S.chatBusy) return;
  // Direct URL pasted in chat -> instant shortcut to Analyze!
  if (/^https?:\/\/\S+$/i.test(msg)) {
    await analyzeUrl(msg);
    return;
  }
  S.chat.push({ role: 'user', content: msg });
  S.chatChips = [];
  S.chatOrder = null;
  S.chatBusy = true;
  renderOrder();
  try {
    const res = await api('/api/intake/chat', {
      json: {
        messages: S.chat,
        language: LANG,
        project_name: S.project?.product_name || S.project?.name || null,
        project_summary: S.project?.product_summary || null,
      },
    });
    S.chat.push({ role: 'assistant', content: res.reply || '' });
    S.chatChips = arr(res.chips);
    S.chatOrder = res.ready && res.order ? res.order : null;
  } catch (err) {
    S.chat.push({ role: 'assistant', content: `Error: ${err.message}` });
  } finally {
    S.chatBusy = false;
    renderOrder();
    const inp = $('#order-input');
    if (inp) inp.focus();
  }
}

async function confirmOrderAndRun() {
  const o = S.chatOrder;
  if (!o) return;
  // 1. Sync confirmed order into active project brief
  await api(`/api/projects/${enc(S.projectId)}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name: o.product_name,
      product_name: o.product_name,
      product_summary: o.product_summary,
      target_audience: o.target_audience,
      promo_goal: o.promo_goal,
    }),
  }).catch(() => {});

  // 2. Move smoothly into Step 2 (Find) and run channel-matched Deep Research
  goStep('find');
  const qInp = $('#find-form')?.elements?.query;
  if (qInp) qInp.value = o.product_summary;
  await busy('find', t('busy_search'), [$('#btn-find-go')], async () => {
    S.run = await api('/api/research', {
      json: {
        product_name: o.product_name,
        product_summary: o.product_summary,
        target_audience: o.target_audience,
        promo_goal: o.promo_goal,
        keywords: arr(o.keywords).slice(0, 4),
        platforms: arr(o.platforms).length ? o.platforms : ['youtube', 'reddit', 'x', 'tiktok'],
        deep_rounds: 2,
      },
    });
    S.fmode = 'breakouts';
    syncFindPills();
    await refreshWorkspace();
    renderFind();
  });
}

function renderResearchSummary() {
  const box = $('#research-summary');
  if (!box) return;
  const show = !!S.run && (S.fmode === 'breakouts' || S.fmode === 'all');
  box.hidden = !show;
  if (!show) { box.innerHTML = ''; return; }
  const counts = S.run.platform_counts || {};
  const platChips = Object.entries(counts).map(([k, v]) => `<span class="rs-chip">${esc(String(k).toUpperCase())} ${v}</span>`).join('');
  const outCnt = arr(S.run.outliers).length;
  const notes = arr(S.run.adapter_notes).slice(0, 6);
  const summary = S.run.synthesis_summary || '';
  const hasDetail = Boolean(summary) || notes.length > 0;
  box.innerHTML = `<details class="rs-bar">
    <summary>
      <div class="rs-counts">
        <b>${esc(t('rs_scanned'))}</b>
        ${platChips}
        <span class="rs-chip accent">${outCnt} ${esc(t('rs_outliers'))}</span>
      </div>
      ${hasDetail ? `<span style="font-size:12px;color:var(--muted)">${esc(t('rs_insights'))}</span>` : ''}
    </summary>
    ${hasDetail ? `<div class="rs-body">
      <div>${summary ? `<p>${esc(summary)}</p>` : ''}</div>
      <div><ul class="clean-list">${notes.map(x => `<li>${esc(x)}</li>`).join('')}</ul></div>
    </div>` : ''}
  </details>`;
}

function renderFind() {
  const grid = $('#find-grid');
  $('#trend-region').hidden = S.fmode !== 'trending';
  $('#archetype-filter').hidden = S.fmode !== 'best';
  $('#platform-filter').hidden = S.fmode === 'trending' || S.fmode === 'best';
  renderResearchSummary();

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
            ${d.rea_report_path ? `<a href="${artifactUrl(d.slug, d.rea_report_path)}" target="_blank" rel="noopener">rea-video report.html</a>` : ''}
          </div>
        </details>
        ${d.rea_report_path ? `<a class="btn-secondary" style="display:inline-flex;align-items:center" href="${artifactUrl(d.slug, d.rea_report_path)}" target="_blank" rel="noopener">${esc(t('btn_rea_report'))} ↗</a>` : `<button class="btn-secondary" type="button" data-act="run-rea">${esc(t('btn_rea'))}</button>`}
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
        ${d.rea_video_used ? `
        <div class="t-card rea-card">
          <div class="t-label">${esc(t('t_rea'))}</div>
          <div class="t-main">${esc(d.rea_verdict || 'Classified')}</div>
          ${d.rea_production_plan ? `<div class="t-sub">${esc(d.rea_production_plan)}</div>` : ''}
          <div style="margin-top:6px">${arr(d.rea_production_mix).slice(0, 4).map(m => `<span class="rea-badge">${esc(m.label)} ${Math.round((m.ratio || 0) * 100)}%</span>`).join('')}</div>
        </div>` : ''}
      </div>
    </div>

    <div class="shot-strip" id="shot-strip">
      ${arr(d.shots).map((s, i) => `<button type="button" data-shot="${i}" aria-current="${i === S.shot}">
        ${s.keyframe_path ? `<img loading="${i < 10 ? 'eager' : 'lazy'}" decoding="sync" src="${artifactUrl(d.slug, s.keyframe_path)}" alt="Shot ${s.shot_number}">` : ''}
        ${d.rea_video_used && s.made_method ? `<span class="shot-method">${esc(s.made_method.replace('_', ' '))}</span>` : ''}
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

  const beats = arr(bp.storyboard);
  if (S.selBeat >= beats.length) S.selBeat = Math.max(0, beats.length - 1);
  const hooks = arr(bp.hook_variants);
  const fallbackSlug = arr(bp.source_dissections)[0] || S.dis?.slug || '';

  // Top Calm Sub-Navigation Bar: [ Storyboard | Launch Playbook ] + Right Actions
  const subbar = `
    <div class="sb-subbar">
      <div class="sb-seg" role="tablist">
        <button type="button" data-sbtab="board" aria-pressed="${S.sbTab === 'board'}">${esc(t('tab_board'))} (${beats.length})</button>
        <button type="button" data-sbtab="launch" aria-pressed="${S.sbTab === 'launch'}">${esc(t('tab_launch'))}</button>
      </div>
      <div class="sb-tools">
        ${S.sbTab === 'board' ? `
          <button type="button" class="btn-secondary btn-sm" data-act="open-animatic">${esc(t('btn_animatic'))}</button>
          <a class="btn-secondary btn-sm" style="display:inline-flex;align-items:center" href="/api/blueprints/${enc(bp.blueprint_id)}/sheet?project_id=${enc(S.projectId)}" target="_blank" rel="noopener">${esc(t('btn_print_sheet'))}</a>
          <button type="button" id="btn-save-sb" class="btn-primary btn-sm ${S.sbDirty ? 'btn-save-dirty' : ''}" data-act="save-sb">${esc(t('btn_save_sb'))}</button>
        ` : `
          <a class="btn-secondary btn-sm" style="display:inline-flex;align-items:center" href="/api/blueprints/${enc(bp.blueprint_id)}/sheet?project_id=${enc(S.projectId)}" target="_blank" rel="noopener">${esc(t('btn_print_sheet'))}</a>
        `}
      </div>
    </div>`;

  // TAB 2: DEDICATED LAUNCH & MARKETING PLAYBOOK VIEW (ZERO STORYBOARD CLUTTER)
  if (S.sbTab === 'launch') {
    const ls = bp.launch_strategy || {};
    const chs = arr(ls.channel_plays);
    const ros = arr(ls.rollout_plan);
    out.innerHTML = `${subbar}
      <section class="ls-wrap" style="margin-top:4px">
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
        <details class="deep-fold">
          <summary>${esc(t('platform_tips'))}</summary>
          <ul class="clean-list" style="margin-top:10px">
            ${Object.entries(bp.platform_adaptations || {}).map(([k, v]) => `<li><b>${esc(human(k).toUpperCase())}:</b> ${esc(v)}</li>`).join('')}
          </ul>
        </details>
      </section>`;
    return;
  }

  // TAB 1: HORIZONTAL FILMSTRIP STORYBOARD + FOCUSED SINGLE-SCENE INSPECTOR
  const activeHook = hooks[S.activeHookIdx] || hooks[0];
  const hookStrip = hooks.length ? `
    <div class="hook-strip">
      <div class="hook-strip-left">
        <span class="hook-strip-lbl">${esc(t('lbl_open_hook'))}</span>
        <div class="hook-pills">
          ${hooks.slice(0, 4).map((h, i) => {
            const code = String.fromCharCode(65 + i);
            return `<button type="button" class="hook-pill" data-apply-hook="${i}" aria-pressed="${i === S.activeHookIdx}">HOOK ${code}</button>`;
          }).join('')}
        </div>
      </div>
      ${activeHook ? `<div class="hook-strip-meta"><b>${esc(human(activeHook.archetype))}</b> · "${esc(activeHook.spoken_line)}"</div>` : ''}
    </div>` : '';

  const bar = beats.length ? `<div class="t-bar">${beats.map((b, i) => {
    const role = String(b.narrative_role || '').toLowerCase();
    return `<div class="t-seg ${role === 'hook' ? 'hook' : ''} ${i === S.selBeat ? 'active' : ''}" data-sel-beat="${i}" style="flex:${Math.max(1, +b.duration_s || 3)}">#${String(b.beat_number).padStart(2, '0')} ${esc(role.toUpperCase())} ${fx(b.duration_s)}s</div>`;
  }).join('')}</div>` : '';

  // Pure Visual Horizontal Filmstrip (ZERO form inputs inside cards!)
  const stripHtml = beats.map((b, idx) => {
    const srcSlug = b.source_slug || fallbackSlug;
    const srcShot = b.source_shot || 1;
    const hasGen = Boolean(b.generated_image_path);
    const imgSrc = hasGen ? bpArtifactUrl(bp.blueprint_id, b.generated_image_path) : shotFrameUrl(srcSlug, srcShot);
    const isHook = String(b.narrative_role || '').toLowerCase() === 'hook';
    const prov = b.borrowed_element || (srcSlug ? `${srcSlug} #${String(srcShot).padStart(2, '0')}` : '');
    return `${idx > 0 ? '<span class="fs-arrow" aria-hidden="true">→</span>' : ''}
      <article class="fs-card ${idx === S.selBeat ? 'active' : ''}" data-sel-beat="${idx}">
        <div class="fs-thumb">
          ${imgSrc ? `<img class="${hasGen ? '' : 'ref-dim'}" src="${imgSrc}" alt="Scene ${b.beat_number}" onerror="this.style.display='none'">` : ''}
          <span class="fs-pill-l ${isHook ? 'hook' : ''}">#${String(b.beat_number).padStart(2, '0')} · ${esc(b.time_range)}</span>
          <span class="fs-pill-r ${hasGen ? 'ai' : ''}">${hasGen ? 'AI' : 'REF'}</span>
        </div>
        <div class="fs-body">
          <div class="fs-say" data-fs-say="${idx}">${esc(b.spoken_script)}</div>
          <div class="fs-osd" data-fs-osd="${idx}">${esc(b.on_screen_text)}</div>
          <div class="fs-prov">← ${esc(srcSlug ? `${srcSlug.slice(0, 16)} #${String(srcShot).padStart(2, '0')}` : 'Ref')}${prov ? ` · ${esc(prov)}` : ''}</div>
        </div>
      </article>`;
  }).join('');

  // Focused Single-Scene Inspector (ONLY for the 1 currently selected scene)
  const sb = beats[S.selBeat];
  let inspectorHtml = '';
  if (sb) {
    const idx = S.selBeat;
    const srcSlug = sb.source_slug || fallbackSlug;
    const srcShot = sb.source_shot || 1;
    const hasGen = Boolean(sb.generated_image_path);
    const imgSrc = hasGen ? bpArtifactUrl(bp.blueprint_id, sb.generated_image_path) : shotFrameUrl(srcSlug, srcShot);
    inspectorHtml = `
      <section class="sb-inspector" aria-label="Scene Inspector">
        <div class="ins-left">
          <div class="ins-preview">
            ${imgSrc ? `<img src="${imgSrc}" alt="Scene ${sb.beat_number}">` : ''}
            <span class="fs-pill-l ${String(sb.narrative_role || '').toLowerCase() === 'hook' ? 'hook' : ''}">#${String(sb.beat_number).padStart(2, '0')} · ${esc(sb.time_range)} · ${esc(String(sb.narrative_role || '').toUpperCase())}</span>
          </div>
          <div class="ins-btn-row">
            <button type="button" class="btn-primary btn-sm" data-gen-beat="${sb.beat_number}">${esc(hasGen ? t('btn_regen_img') : t('btn_gen_img'))}</button>
            <button type="button" class="btn-secondary btn-sm" data-act="gen-all-img">${esc(t('btn_gen_all_img'))}</button>
          </div>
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
          ${sb.borrowed_element ? `<div class="sb-borrowed">← <b>${esc(srcSlug || 'Ref')} #${String(srcShot).padStart(2, '0')}</b>: ${esc(sb.borrowed_element)}</div>` : ''}
        </div>
        <div class="ins-right">
          <div class="ins-head">
            <span class="ins-title">${esc(t('ins_editing'))} #${String(sb.beat_number).padStart(2, '0')} (${esc(sb.time_range)})</span>
            <div class="sb-mini-acts">
              <button type="button" data-move-beat="${idx}" data-dir="-1" title="Move left">←</button>
              <button type="button" data-move-beat="${idx}" data-dir="1" title="Move right">→</button>
              <button type="button" class="del" data-del-beat="${idx}" title="Delete scene">×</button>
            </div>
          </div>
          <div class="sb-field">
            <label>${esc(t('lbl_say'))}</label>
            <textarea rows="2" data-edit-beat="${idx}" data-bfield="spoken_script">${esc(sb.spoken_script)}</textarea>
          </div>
          <div class="ins-grid-2">
            <div class="sb-field">
              <label>${esc(t('lbl_osd'))}</label>
              <input class="mono-in" data-edit-beat="${idx}" data-bfield="on_screen_text" value="${esc(sb.on_screen_text)}">
            </div>
            <div class="sb-field">
              <label>Scale · Camera</label>
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px">
                <input data-edit-beat="${idx}" data-bfield="shot_scale" value="${esc(sb.shot_scale)}">
                <input data-edit-beat="${idx}" data-bfield="camera_move" value="${esc(sb.camera_move)}">
              </div>
            </div>
          </div>
          <div class="sb-field">
            <label>${esc(t('lbl_vis'))}</label>
            <textarea rows="2" data-edit-beat="${idx}" data-bfield="visual_action">${esc(sb.visual_action)}</textarea>
          </div>
          <details class="h-more">
            <summary>${esc(t('lbl_prompt'))}</summary>
            <div class="sb-field" style="margin-top:8px">
              <label>AI Image Prompt</label>
              <textarea rows="2" data-edit-beat="${idx}" data-bfield="image_prompt">${esc(sb.image_prompt || '')}</textarea>
            </div>
          </details>
        </div>
      </section>`;
  }

  // Collapsed Reference Comparison (out of the way until opened)
  const refs = arr(bp.reference_summaries).length
    ? arr(bp.reference_summaries)
    : arr(bp.source_dissections).map(slug => {
        const d = S.ws.dissections.find(x => x.slug === slug);
        return d ? { slug: d.slug, title: d.title || d.slug, cuts_per_minute: d.cuts_per_minute, palette: arr(d.dominant_palette).map(c => c.hex || c), key_strength: `${d.hook_archetype || 'Hook'} · ${fx(d.cuts_per_minute)} CPM` } : null;
      }).filter(Boolean);

  const refsFold = refs.length ? `
    <details class="deep-fold">
      <summary>${esc(t('refs_fold'))} (${refs.length})</summary>
      <div class="cmp-cards" style="margin-top:12px">${refs.map(r => `
        <div class="cmp-card">
          <img src="${shotFrameUrl(r.slug, 1)}" alt="" onerror="this.style.display='none'">
          <div style="min-width:0;flex:1">
            <b>${esc(r.title)}</b>
            <span>${esc(r.key_strength || `${fx(r.cuts_per_minute)} CPM`)}</span>
            <div class="dots">${arr(r.palette).slice(0, 5).filter(hex).map(c => `<i style="background:${c}"></i>`).join('')}</div>
          </div>
        </div>`).join('')}</div>
      ${arr(bp.adaptation_strategy).length ? `<ul class="adapt-list" style="margin-top:10px">${bp.adaptation_strategy.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
    </details>` : '';

  out.innerHTML = `
    ${subbar}
    ${hookStrip}
    ${bar}
    <div class="filmstrip-wrap">
      <div class="filmstrip" id="sb-filmstrip">
        ${stripHtml}
        <button type="button" class="fs-add" data-act="add-scene"><span style="font-size:22px">+</span><span>${esc(t('btn_add_scene').replace(/^\+\s*/, ''))}</span></button>
      </div>
    </div>
    ${inspectorHtml}
    ${refsFold}`;
}

/* ---------- 30-Second Animatic Preview Player ---------- */
function animTotalDur() {
  return arr(S.bp?.storyboard).reduce((acc, b) => acc + Math.max(1.5, +b.duration_s || 4), 0) || 1;
}

function animBeatAt(sec) {
  const beats = arr(S.bp?.storyboard);
  let cur = 0;
  for (let i = 0; i < beats.length; i++) {
    const d = Math.max(1.5, +beats[i].duration_s || 4);
    if (sec < cur + d || i === beats.length - 1) return { idx: i, beat: beats[i], start: cur, dur: d };
    cur += d;
  }
  return null;
}

function renderAnimaticFrame() {
  const modal = $('#anim-modal');
  if (!S.anim.open || !S.bp) { modal.hidden = true; return; }
  const total = animTotalDur();
  const info = animBeatAt(S.anim.elapsed);
  if (!info) return;
  const { idx, beat } = info;
  const fallbackSlug = arr(S.bp.source_dissections)[0] || '';
  const srcSlug = beat.source_slug || fallbackSlug;
  const srcShot = beat.source_shot || 1;
  const hasGen = Boolean(beat.generated_image_path);
  const imgSrc = hasGen ? bpArtifactUrl(S.bp.blueprint_id, beat.generated_image_path) : shotFrameUrl(srcSlug, srcShot);
  const hooks = arr(S.bp.hook_variants);
  const pct = Math.min(100, (S.anim.elapsed / total) * 100);

  modal.hidden = false;
  modal.innerHTML = `
    <div class="anim-stage">
      <div class="anim-top">
        <span>ANIMATIC PREVIEW · #${String(beat.beat_number).padStart(2, '0')} / ${arr(S.bp.storyboard).length} · ${S.anim.elapsed.toFixed(1)}s / ${total.toFixed(1)}s</span>
        <div style="display:flex;gap:6px;align-items:center">
          ${hooks.slice(0, 3).map((_, i) => `<button type="button" class="anim-btn" style="padding:3px 9px;font-size:11px" data-anim-hook="${i}" aria-pressed="${i === S.activeHookIdx}">HOOK ${String.fromCharCode(65 + i)}</button>`).join('')}
          <button type="button" class="anim-btn" data-act="close-animatic">${esc(t('anim_close'))} ✕</button>
        </div>
      </div>
      <div class="anim-screen ${S.anim.playing ? 'playing' : ''}">
        ${imgSrc ? `<img src="${imgSrc}" alt="Scene ${beat.beat_number}">` : ''}
        <span class="anim-badge">#${String(beat.beat_number).padStart(2, '0')} · ${esc(beat.time_range)} · ${esc(String(beat.narrative_role || '').toUpperCase())}</span>
        ${beat.on_screen_text ? `<div class="anim-caption">${esc(beat.on_screen_text)}</div>` : ''}
      </div>
      <div class="anim-prog"><div class="anim-prog-fill" style="width:${pct.toFixed(1)}%"></div></div>
      <div class="anim-controls">
        <div class="anim-spoken">"${esc(beat.spoken_script)}"</div>
        <div style="display:flex;gap:8px;align-items:center">
          <button type="button" class="anim-btn" data-anim-step="-1">← Prev</button>
          <button type="button" class="anim-btn primary" data-act="toggle-animatic">${esc(S.anim.playing ? t('anim_pause') : t('anim_play'))}</button>
          <button type="button" class="anim-btn" data-anim-step="1">Next →</button>
        </div>
        <span style="font:11.5px var(--mono);color:#8f9ab0">${esc(beat.visual_action || '')}</span>
      </div>
    </div>`;
}

function tickAnimatic(ts) {
  if (!S.anim.open || !S.anim.playing) { S.anim.raf = null; return; }
  if (!S.anim.lastTs) S.anim.lastTs = ts;
  const dt = Math.min(0.2, (ts - S.anim.lastTs) / 1000);
  S.anim.lastTs = ts;
  const prevIdx = animBeatAt(S.anim.elapsed)?.idx;
  S.anim.elapsed += dt;
  const total = animTotalDur();
  if (S.anim.elapsed >= total) S.anim.elapsed = 0;
  const nextIdx = animBeatAt(S.anim.elapsed)?.idx;
  if (nextIdx !== prevIdx) {
    renderAnimaticFrame();
  } else {
    const fill = $('.anim-prog-fill');
    if (fill) fill.style.width = `${Math.min(100, (S.anim.elapsed / total) * 100).toFixed(1)}%`;
    const topSpan = $('.anim-top span');
    if (topSpan && nextIdx !== undefined) {
      const b = S.bp.storyboard[nextIdx];
      topSpan.textContent = `ANIMATIC PREVIEW · #${String(b.beat_number).padStart(2, '0')} / ${S.bp.storyboard.length} · ${S.anim.elapsed.toFixed(1)}s / ${total.toFixed(1)}s`;
    }
  }
  S.anim.raf = requestAnimationFrame(tickAnimatic);
}

function openAnimatic() {
  if (!S.bp || !arr(S.bp.storyboard).length) return;
  S.anim.open = true;
  S.anim.playing = true;
  S.anim.elapsed = 0;
  S.anim.lastTs = 0;
  renderAnimaticFrame();
  S.anim.raf = requestAnimationFrame(tickAnimatic);
}

function closeAnimatic() {
  S.anim.open = false;
  S.anim.playing = false;
  if (S.anim.raf) cancelAnimationFrame(S.anim.raf);
  S.anim.raf = null;
  const m = $('#anim-modal');
  if (m) { m.hidden = true; m.innerHTML = ''; }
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
  const selEl = e.target.closest('[data-sel-beat]');
  if (selEl && S.bp) {
    S.selBeat = +selEl.dataset.selBeat;
    renderScript();
    const activeCard = $(`.fs-card[data-sel-beat="${S.selBeat}"]`);
    if (activeCard) activeCard.scrollIntoView({ behavior: 'smooth', inline: 'nearest', block: 'nearest' });
    return;
  }
  if (e.target.id === 'anim-modal') { closeAnimatic(); return; }

  const b = e.target.closest('button');
  if (!b) return;
  if (b.id === 'lang-toggle') {
    LANG = LANG === 'ko' ? 'en' : 'ko';
    localStorage.setItem('vp_lang', LANG);
    applyI18n(); renderProjectChrome(); renderOrder(); renderFind(); renderAnalyze(); renderScript();
    return;
  }
  if (b.id === 'btn-order-reset') {
    S.chat = []; S.chatChips = []; S.chatOrder = null; S.chatBusy = false;
    renderOrder();
    $('#order-input')?.focus();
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
  if (d.chatChip) { await sendOrderMessage(d.chatChip); }
  else if (d.act === 'confirm-order') { await confirmOrderAndRun(); }
  else if (d.act === 'tweak-order') { $('#order-input')?.focus(); }
  else if (d.step) goStep(d.step);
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
  else if (d.act === 'run-rea' && S.dis) {
    await busy('analyze', t('busy_rea'), $$('[data-act="run-rea"]'), async () => {
      S.dis = await api(`/api/dissections/${enc(S.dis.slug)}/rea`, { json: { use_vlm: false, lang: 'en' } });
      await refreshWorkspace();
      renderAnalyze();
      toast('rea-video ✓');
    });
  } else if (d.act === 'to-script') {
    if (S.dis) { S.picked.add(S.dis.slug); renderRefPicker(); }
    goStep('script');
  } else if (d.pick) {
    S.picked.has(d.pick) ? S.picked.delete(d.pick) : S.picked.add(d.pick);
    b.setAttribute('aria-pressed', S.picked.has(d.pick));
  } else if (d.sbtab) {
    S.sbTab = d.sbtab;
    renderScript();
  } else if (d.act === 'open-animatic') {
    openAnimatic();
  } else if (d.act === 'close-animatic') {
    closeAnimatic();
  } else if (d.act === 'toggle-animatic') {
    S.anim.playing = !S.anim.playing;
    S.anim.lastTs = 0;
    renderAnimaticFrame();
    if (S.anim.playing) S.anim.raf = requestAnimationFrame(tickAnimatic);
  } else if (d.animStep !== undefined && S.bp) {
    const beats = arr(S.bp.storyboard);
    const cur = animBeatAt(S.anim.elapsed)?.idx || 0;
    const nxt = (cur + (+d.animStep) + beats.length) % beats.length;
    let t0 = 0;
    for (let i = 0; i < nxt; i++) t0 += Math.max(1.5, +beats[i].duration_s || 4);
    S.anim.elapsed = t0;
    renderAnimaticFrame();
  } else if (d.animHook !== undefined && S.bp) {
    const idx = +d.animHook;
    const h = S.bp.hook_variants[idx];
    const b0 = S.bp.storyboard[0];
    if (h && b0) {
      S.activeHookIdx = idx;
      S.selBeat = 0;
      b0.spoken_script = h.spoken_line;
      b0.on_screen_text = h.on_screen_text;
      b0.visual_action = h.visual_direction;
      if (h.source_slug) b0.source_slug = h.source_slug;
      if (h.source_shot) b0.source_shot = h.source_shot;
      if (h.borrowed_element) b0.borrowed_element = h.borrowed_element;
      markDirty();
      S.anim.elapsed = 0;
      renderScript();
      renderAnimaticFrame();
    }
  } else if (d.applyHook !== undefined && S.bp) {
    const idx = +d.applyHook;
    const h = S.bp.hook_variants[idx];
    const b0 = S.bp.storyboard[0];
    if (h && b0) {
      S.activeHookIdx = idx;
      S.selBeat = 0;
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
    S.selBeat = S.bp.storyboard.length - 1;
    markDirty();
    renderScript();
  } else if (d.moveBeat !== undefined && S.bp) {
    const i = +d.moveBeat, j = i + (+d.dir);
    if (j >= 0 && j < S.bp.storyboard.length) {
      const tmp = S.bp.storyboard[i];
      S.bp.storyboard[i] = S.bp.storyboard[j];
      S.bp.storyboard[j] = tmp;
      S.bp.storyboard.forEach((b, k) => { b.beat_number = k + 1; });
      S.selBeat = j;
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

$('#find-form').elements.query.addEventListener('input', e => {
  const btn = $('#btn-find-go');
  if (btn) btn.textContent = /^https?:\/\//i.test(e.target.value.trim()) ? t('btn_go_url') : t('btn_go');
});

$('#order-form')?.addEventListener('submit', async e => {
  e.preventDefault();
  const inp = $('#order-input');
  const val = inp.value.trim();
  if (!val) return;
  inp.value = '';
  await sendOrderMessage(val);
});

$('#order-input')?.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    $('#order-form').requestSubmit();
  }
});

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
  if (S.anim.open) {
    if (e.key === 'Escape') { e.preventDefault(); closeAnimatic(); return; }
    if (e.key === ' ') {
      e.preventDefault();
      S.anim.playing = !S.anim.playing;
      S.anim.lastTs = 0;
      renderAnimaticFrame();
      if (S.anim.playing) S.anim.raf = requestAnimationFrame(tickAnimatic);
      return;
    }
  }
  if (S.step === 'script' && S.sbTab === 'board' && S.bp && !e.target.closest('input, textarea, select')) {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      const n = arr(S.bp.storyboard).length;
      if (n) {
        e.preventDefault();
        S.selBeat = Math.max(0, Math.min(n - 1, S.selBeat + (e.key === 'ArrowRight' ? 1 : -1)));
        renderScript();
        const ac = $(`.fs-card[data-sel-beat="${S.selBeat}"]`);
        if (ac) ac.scrollIntoView({ behavior: 'smooth', inline: 'nearest', block: 'nearest' });
      }
      return;
    }
  }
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
    const idx = +el.dataset.editBeat;
    const b = S.bp.storyboard[idx];
    if (b) {
      b[el.dataset.bfield] = el.value;
      if (el.dataset.bfield === 'spoken_script') {
        const fs = $(`[data-fs-say="${idx}"]`);
        if (fs) fs.textContent = el.value;
      } else if (el.dataset.bfield === 'on_screen_text') {
        const fo = $(`[data-fs-osd="${idx}"]`);
        if (fo) fo.textContent = el.value;
      }
      markDirty();
    }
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
  renderOrder();
  const hash = location.hash.slice(1);
  if (['order', 'find', 'analyze', 'script'].includes(hash)) goStep(hash); else goStep('order');
  api('/api/best-cases').then(r => { S.bestCases = arr(r.best_cases); if (S.fmode === 'best') renderFind(); }).catch(() => {});
  await switchProject(S.projectId);
})();
