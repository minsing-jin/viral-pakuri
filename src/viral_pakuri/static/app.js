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

function fmtDur(sec) {
  if (!has(sec) || !Number.isFinite(+sec) || +sec <= 0) return '';
  const s = Math.round(+sec);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

/* ---------- i18n (EN / KO) ---------- */
const I18N = {
  en: {
    nav_research: 'Research', nav_dissect: 'Dissect', nav_blueprint: 'Blueprint',
    h_research: 'Research', h_trends: 'Trend Radar', h_blueprint: 'Blueprint',
    f_product: 'Product', f_promoting: 'What are you promoting?', f_summary: 'Summary',
    f_audience: 'Target audience', f_goal: 'Promo goal', f_tone: 'Tone',
    f_keywords: 'Keywords', f_refs: 'Reference URLs', f_platforms: 'Platforms',
    f_format: 'Format', f_window: 'Window', f_rounds: 'Rounds', f_run: 'Research run',
    f_region: 'Region', f_niche: 'Niche / Topic (optional)',
    ph_name: 'Name', ph_promoting: 'One line on what it does and why it matters',
    ph_audience: 'tech builders, indie founders', ph_goal: 'awareness and signups',
    ph_tone: 'sharp, authentic', ph_keywords: 'comma separated', ph_refs: 'comma or space separated',
    ph_url: 'Paste YouTube / Shorts / TikTok / Reels / X / Reddit URL...', ph_summary: 'One line',
    ph_niche: 'Leave blank for broad viral trends, or e.g. AI, SaaS',
    ph_batch: 'Paste multiple video URLs (one per line) to dissect inside the isolated container...',
    btn_research: 'Run research', btn_auto: 'Auto Pakuri', btn_trends: 'Scan trends',
    btn_dissect: 'Dissect', btn_blueprint: 'Build blueprint', btn_hooks_only: 'Hooks only', btn_batch: 'Dissect all URLs →',
    lbl_options: 'Options', lbl_upload: 'Upload video', lbl_cv_only: 'CV only', lbl_batch: 'Batch URLs (direct ingest)',
    saved_runs: 'Saved runs', saved_trends: 'Saved trends', saved_dis: 'Saved dissections', saved_bp: 'Saved blueprints', none: 'None', def: 'Default',
    no_dis_chips: 'No dissections yet. Dissect a video to borrow its grammar.',
    empty_research: 'Describe the product and run research to find what is already working.',
    empty_trends: 'Scan live viral Shorts, TikTok, Google Trends, and Hacker News.',
    empty_filter: 'Nothing matches this filter.',
    empty_dissect: 'Paste a URL or upload a video to break it down shot by shot.',
    empty_bp: 'Name the product, pick your sources, and build a shootable plan.',
    lbl_read: 'Read', lbl_pains: 'Pains', lbl_angles: 'Angles', lbl_note: 'note',
    research_details: n => `Research breakdown & ${n} queries`,
    chart_radar: 'Outlier Radar · Views (log) vs. Channel Lift (×)',
    lg_outlier: 'Outlier', lg_top: 'Top', lg_base: 'Baseline',
    chart_tip_default: 'Hover any dot for live preview card · click to highlight',
    barcode_title: 'Color Barcode Timeline · click or scrub to sync video & X-Ray HUD',
    chart_rhythm: 'Shot Pacing & Brightness / Motion Curve',
    lg_dur: 'Shot bar', lg_luma: 'Brightness', lg_motion: 'Motion',
    chart_rhythm_tip: 'Click any bar to seek video',
    flt_all: 'All', flt_outliers: 'Outliers', flt_top: 'Top', all_platforms: 'All platforms', all_sources: 'All sources',
    view_table: 'List', view_wall: 'Visual Wall',
    th_title: 'Content', th_views: 'Views', th_outlier: 'Outlier', th_modz: 'Mod-Z', th_fit: 'Fit', th_signal: 'Signal',
    act_dissect: 'Dissect →',
    shots_unit: n => `${n} shots`,
    ov_thirds: 'Thirds', ov_subject: 'Subject', ov_safe: 'Safe zone', ov_hud: 'X-Ray HUD',
    btn_play: '▶ Play', btn_pause: '❚❚ Pause', mode_video: 'Video', mode_frame: 'Frame',
    sub_hook: 'Hook 0–3s', sub_grammar: 'Grammar & Pakuri', sub_videomd: 'VIDEO.md',
    k_timecode: 'Timecode', k_role: 'Role', k_seen: 'Seen', k_scale: 'Shot scale', k_person: 'Person',
    k_thirds: 'Thirds', k_camera: 'Camera', k_light: 'Light', k_palette: 'Palette', k_line: 'Line',
    people_faces: (p, f) => `${p} people · ${f} faces`,
    k_archetype: 'Archetype', k_scroll: 'Scroll stop', k_vis03: 'Visual 0–3s', k_aud03: 'Audio 0–3s', k_delta: 'Delta', k_cuts: 'Cuts',
    first_at: (c, t) => `${c} · first at ${t}s`,
    hook_details: '0–3s breakdown details', grammar_notes: n => `Visual grammar notes (${n})`,
    h_constants: 'Constants', h_variables: 'Variables', use_in_bp: 'Use in Blueprint →',
    none_recorded: 'None recorded.', loading: 'Loading…',
    first_cut: t => `first cut ${t}s`, avg_shot: t => `avg shot ${t}s`, captions: z => `captions ${z}`,
    formula_constants: 'Formula constants', h_hooks: 'Hooks · 0–3s (click card to preview)', copy_md: 'Copy Markdown', copy: 'Copy', copied: 'Copied',
    shooting_details: 'Shooting details', beat_details: 'Visual & edit details',
    sim_title: 'Side-by-Side 9:16 Pakuri Simulator', sim_play: '▶ Play 0–3s timing', sim_orig: 'ORIGINAL', sim_yours: 'YOUR PAKURI',
    h_storyboard: 'Storyboard', h_platform_notes: 'Platform cut notes', h_markdown: 'Markdown',
    sp_visual: 'Visual', sp_framing: 'Framing', sp_camera: 'Camera', sp_color: 'Color', sp_audio: 'Audio', sp_trigger: 'Trigger',
    busy_research: 'Researching', busy_trends: 'Scanning live trends', busy_dissect: 'Dissecting', busy_upload: f => `Uploading and dissecting ${f}`,
    busy_batch: n => `Dissecting ${n} URLs`, busy_hooks: 'Writing hooks', busy_bp: 'Building blueprint',
    dis_running: 'A dissection is already running', no_llm: 'no LLM', offline: 'offline', no_shots: 'No shots', no_kf: 'No keyframe',
    st_research: '1. Research', st_dissect: '2. Sandbox Dissect', st_blueprint: '3. Neon Blueprint',
  },
  ko: {
    nav_research: '리서치', nav_dissect: '영상 해부', nav_blueprint: '블루프린트',
    h_research: '딥리서치 & 이상치', h_trends: '트렌드 레이더', h_blueprint: '훅 & 파쿠리 블루프린트',
    f_product: '제품명', f_promoting: '무엇을 홍보하나요?', f_summary: '한 줄 요약',
    f_audience: '타겟 오디언스', f_goal: '홍보 목표', f_tone: '톤 & 미감',
    f_keywords: '시드 키워드', f_refs: '참고 URL', f_platforms: '플랫폼',
    f_format: '포맷', f_window: '기간', f_rounds: '탐색 라운드', f_run: '리서치 실행',
    f_region: '지역', f_niche: '분야 / 주제 (선택)',
    ph_name: '제품/프로젝트명', ph_promoting: '핵심 기능과 사람들이 멈춰 볼 이유를 한 줄로',
    ph_audience: '인디 해커, 개발자, 크리에이터', ph_goal: '바이럴 인지도 및 가입 전환',
    ph_tone: '날카롭고 진정성 있는 빠른 컷', ph_keywords: '쉼표로 구분', ph_refs: '쉼표 또는 공백으로 구분',
    ph_url: 'YouTube / Shorts / TikTok / Reels / X / Reddit URL 붙여넣기...', ph_summary: '한 줄 요약',
    ph_niche: '비우면 전체 유행 수집, 또는 AI·SaaS·뷰티 등 입력',
    ph_batch: '영상 URL 여러 개를 줄바꿈으로 붙여넣으면 격리 컨테이너에서 순차 해부합니다...',
    btn_research: '딥리서치 실행', btn_auto: '원클릭 파쿠리', btn_trends: '실시간 트렌드 수집',
    btn_dissect: '해부하기', btn_blueprint: '블루프린트 생성', btn_hooks_only: '훅만 생성', btn_batch: '전체 URL 해부 →',
    lbl_options: '상세 옵션', lbl_upload: '영상 파일 업로드', lbl_cv_only: 'CV 계측만', lbl_batch: '다중 URL 직접 주입',
    saved_runs: '저장된 리서치', saved_trends: '저장된 트렌드', saved_dis: '저장된 해부', saved_bp: '저장된 블루프린트', none: '없음', def: '기본값',
    no_dis_chips: '해부된 영상이 없습니다. 먼저 영상을 해부하면 연출 문법을 가져옵니다.',
    empty_research: '홍보할 제품을 적고 딥리서치를 실행하면 이상치와 상위권 레퍼런스를 찾습니다.',
    empty_trends: '유튜브 쇼츠·틱톡·구글 트렌드·HN에서 지금 뜨는 유행을 수집합니다.',
    empty_filter: '이 필터에 해당하는 항목이 없습니다.',
    empty_dissect: 'URL을 붙여넣거나 영상 파일을 올려 샷별 구도·색감·훅을 해부하세요.',
    empty_bp: '제품명과 소스를 고르고 촬영 가능한 훅·스토리보드를 생성하세요.',
    lbl_read: '요약', lbl_pains: '페인포인트', lbl_angles: '연출 각도', lbl_note: '참고',
    research_details: n => `리서치 분해 · 실행 쿼리 ${n}개 펼치기`,
    chart_radar: '이상치 레이더 · 조회수(log) 대비 채널 중앙값 배수(×)',
    lg_outlier: '이상치', lg_top: '상위권', lg_base: '일반',
    chart_tip_default: '점에 마우스를 올리면 썸네일 프리뷰 카드가 뜹니다 · 클릭 시 아래 행 이동',
    barcode_title: '컬러 바코드 타임라인 · 클릭/드래그하면 영상과 X-Ray HUD가 실시간 동기화됩니다',
    chart_rhythm: '샷 리듬 · 밝기/모션 곡선',
    lg_dur: '샷 막대', lg_luma: '밝기 곡선', lg_motion: '모션 에너지',
    chart_rhythm_tip: '막대를 클릭하면 해당 샷으로 영상이 이동합니다',
    flt_all: '전체', flt_outliers: '이상치', flt_top: '상위권', all_platforms: '전체 플랫폼', all_sources: '전체 소스',
    view_table: '리스트', view_wall: '비주얼 월',
    th_title: '콘텐츠', th_views: '조회수', th_outlier: '이상치 배수', th_modz: 'Mod-Z', th_fit: '적합도', th_signal: '지표',
    act_dissect: '해부 →',
    shots_unit: n => `${n}샷`,
    ov_thirds: '삼분할', ov_subject: '인물 박스', ov_safe: '자막 영역', ov_hud: 'X-Ray HUD',
    btn_play: '▶ 재생', btn_pause: '❚❚ 정지', mode_video: '영상 재생', mode_frame: '키프레임',
    sub_hook: '0–3초 훅', sub_grammar: '연출 문법 & 파쿠리', sub_videomd: 'VIDEO.md',
    k_timecode: '타임코드', k_role: '역할', k_seen: '화면 요약', k_scale: '샷 스케일', k_person: '인물 배치',
    k_thirds: '삼분할 점수', k_camera: '카메라', k_light: '조명/색온도', k_palette: '색감', k_line: '대사',
    people_faces: (p, f) => `인물 ${p} · 얼굴 ${f}`,
    k_archetype: '훅 유형', k_scroll: '스크롤 정지', k_vis03: '0–3초 화면', k_aud03: '0–3초 대사', k_delta: '시청각 델타', k_cuts: '컷 수',
    first_at: (c, t) => `${c}회 · 첫 컷 ${t}s`,
    hook_details: '0–3초 세부 텍스트 펼치기', grammar_notes: n => `시각 문법 메모 (${n}건)`,
    h_constants: '복사할 상수 (Constants)', h_variables: '바꿀 변수 (Variables)', use_in_bp: '블루프린트에 적용 →',
    none_recorded: '기록된 항목 없음.', loading: '불러오는 중…',
    first_cut: t => `첫 컷 ${t}s`, avg_shot: t => `평균 샷 ${t}s`, captions: z => `자막 ${z}`,
    formula_constants: '공통 공식 상수 펼치기', h_hooks: '0–3초 촬영용 훅 (클릭 시 9:16 프리뷰)', copy_md: '마크다운 복사', copy: '복사', copied: '복사됨',
    shooting_details: '촬영·구도·색감 디테일', beat_details: '화면·편집 디테일',
    sim_title: '원본 vs 내 파쿠리 · 9:16 라이브 시뮬레이터', sim_play: '▶ 0–3초 타이밍 재생', sim_orig: '원본 이상치', sim_yours: '내 파쿠리',
    h_storyboard: '샷별 스토리보드', h_platform_notes: '플랫폼별 컷 가이드 펼치기', h_markdown: '마크다운 내보내기',
    sp_visual: '화면 연출', sp_framing: '인물·구도', sp_camera: '카메라', sp_color: '색감·조명', sp_audio: '오디오', sp_trigger: '심리 트리거',
    busy_research: '딥리서치 진행 중', busy_trends: '실시간 트렌드 수집 중', busy_dissect: '영상 해부 중', busy_upload: f => `${f} 업로드 및 해부 중`,
    busy_batch: n => `URL ${n}개 격리 해부 중`, busy_hooks: '훅 변형 생성 중', busy_bp: '블루프린트 합성 중',
    dis_running: '이미 영상 해부가 진행 중입니다', no_llm: 'LLM 미설정', offline: '오프라인', no_shots: '샷 없음', no_kf: '키프레임 없음',
    st_research: '1. 4플랫폼 딥리서치', st_dissect: '2. Docker 격리 해부', st_blueprint: '3. Neon 블루프린트',
  },
};

const savedLang = localStorage.getItem('vp_lang');
let LANG = savedLang === 'ko' || savedLang === 'en'
  ? savedLang
  : (navigator.language && navigator.language.toLowerCase().startsWith('ko') ? 'ko' : 'en');

const t = (key, ...args) => {
  const val = (I18N[LANG] && I18N[LANG][key]) ?? I18N.en[key] ?? key;
  return typeof val === 'function' ? val(...args) : val;
};

function applyStaticI18n() {
  document.documentElement.lang = LANG;
  $$('[data-i18n]').forEach(el => { el.textContent = t(el.dataset.i18n); });
  $$('[data-i18n-ph]').forEach(el => { el.placeholder = t(el.dataset.i18nPh); });
  const btn = $('#lang-toggle');
  if (btn) btn.innerHTML = LANG === 'ko' ? '<b>KO</b> / EN' : 'KO / <b>EN</b>';
}

function setLang(next) {
  LANG = next;
  localStorage.setItem('vp_lang', LANG);
  applyStaticI18n();
  syncSelects();
  renderResearch();
  renderTrends();
  renderDissection();
  renderBlueprint();
}

const S = {
  run: null, rmode: 'deep', trend: null, tsource: '', filter: 'all', platform: '', viewMode: 'wall',
  dis: null, shot: 0, playerMode: 'video', overlay: { thirds: true, subject: true, safe: true, hud: true }, sub: 'hook', layer: 'VIDEO.md',
  bp: null, hooks: [], activeHook: 0, md: null, mdText: '', picked: new Set(),
  ws: { research: [], trends: [], dissections: [], blueprints: [] },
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
    } catch {}
    throw new Error(detail);
  }
  return r.headers.get('content-type')?.includes('json') ? r.json() : r.text();
}

function say(view, text = '', error = false) {
  const el = $(`#${view}-msg`);
  if (!el) return;
  el.textContent = text;
  el.classList.toggle('err', error);
}

async function busy(view, label, controls, task) {
  const t0 = Date.now();
  const tick = () => say(view, `${label}… ${Math.floor((Date.now() - t0) / 1000)}s`);
  controls.forEach(c => { if (c) c.disabled = true; });
  tick();
  const timer = setInterval(tick, 1000);
  try {
    await task();
    say(view);
  } catch (e) {
    say(view, e.message, true);
  } finally {
    clearInterval(timer);
    controls.forEach(c => { if (c) c.disabled = false; });
  }
}

let toastTimer;
function toast(text) {
  const el = $('#toast');
  el.textContent = text;
  el.classList.add('on');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('on'), 1400);
}

async function copy(text) {
  try { await navigator.clipboard.writeText(text); }
  catch {
    const a = document.createElement('textarea');
    a.value = text;
    document.body.append(a);
    a.select();
    document.execCommand('copy');
    a.remove();
  }
  toast(t('copied'));
}

function tab(name) {
  $$('[data-tab]').forEach(b => b.dataset.tab === name ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
  ['research', 'dissect', 'blueprint'].forEach(v => $(`#view-${v}`).hidden = v !== name);
  history.replaceState(null, '', `#${name}`);
  scrollTo(0, 0);
}

/* ---------- workspace ---------- */
const idOf = x => typeof x === 'string' ? x : x.run_id || x.radar_id || x.blueprint_id || x.slug || x.id;
const nameOf = x => typeof x === 'string' ? x : x.title || x.product_name || x.brief?.product_name || (x.region ? `${x.region}${x.niche ? ' · ' + x.niche : ''}` : idOf(x));
const stamp = x => String(x?.created_at || x?.updated_at || x?.timestamp || '');
const newest = list => [...arr(list)].sort((a, b) => stamp(b).localeCompare(stamp(a)));

function fillSelect(el, list, placeholder, value) {
  if (!el) return;
  el.innerHTML = `<option value="">${esc(placeholder)}</option>` + list.map(x => {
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
  fillSelect($('#run-select'), S.ws.research, t('saved_runs'), S.run?.run_id);
  fillSelect($('#trend-select'), S.ws.trends, t('saved_trends'), S.trend?.radar_id);
  fillSelect($('#dis-select'), S.ws.dissections, t('saved_dis'), S.dis?.slug);
  fillSelect($('#bp-select'), S.ws.blueprints, t('saved_bp'), S.bp?.blueprint_id);
  const sel = $('#bp-form').elements.research_run_id;
  fillSelect(sel, S.ws.research, t('none'), sel.value || S.run?.run_id);
  renderChips();
}

function renderChips() {
  $('#chips').innerHTML = S.ws.dissections.length
    ? S.ws.dissections.map(d => {
        const slug = idOf(d);
        const kf = `/api/dissections/${enc(slug)}/artifact/frames/shot_01.jpg`;
        return `<button type="button" data-chip="${esc(slug)}" aria-pressed="${S.picked.has(slug)}" title="${esc(nameOf(d))}"><img src="${kf}" alt="" loading="lazy" onerror="this.remove()"><span>${esc(nameOf(d))}</span></button>`;
      }).join('')
    : `<span class="mute">${esc(t('no_dis_chips'))}</span>`;
}

/* ---------- schema ---------- */
const OPT = {
  tone: ['tone_and_aesthetic', 'tone'],
  keywords: ['keywords', 'seed_keywords', 'custom_keywords'],
  refs: ['reference_urls', 'reference_links', 'references', 'seed_urls'],
  platforms: ['platforms', 'target_platforms'],
  format: ['content_format', 'video_format', 'format_preference', 'format_filter', 'format'],
  window: ['upload_window', 'time_window', 'window', 'timeframe', 'time_range'],
  rounds: ['deep_rounds', 'snowball_rounds', 'rounds', 'max_rounds'],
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
  const fallback = { format: ['all', 'shorts', 'longform', 'video', 'post'], window: ['week', 'month', 'year', 'all'] };
  for (const key of ['format', 'window']) {
    const s = resolveSchema(spec.props?.[fieldName(key)]);
    const values = s.enum || fallback[key];
    $(`[name=${key}]`).innerHTML = `<option value="">${esc(t('def'))}</option>` + values.map(v => `<option value="${esc(v)}">${esc(human(v))}</option>`).join('');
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

/* ---------- SSE Auto Pakuri Theater ---------- */
function renderTheater(stages) {
  const el = $('#pipeline-theater');
  el.hidden = false;
  const order = [['research', t('st_research')], ['dissect', t('st_dissect')], ['blueprint', t('st_blueprint')]];
  el.innerHTML = order.map(([k, lbl]) => {
    const st = stages[k] || { status: 'pending', message: 'Waiting…' };
    return `<div class="th-step ${st.status}"><strong>${esc(lbl)}</strong><span>${esc(st.message)}</span></div>`;
  }).join('');
}

async function runAutoPakuri(form) {
  const controls = $$('button', form);
  controls.forEach(c => c.disabled = true);
  const stages = {
    research: { status: 'running', message: t('busy_research') + '…' },
    dissect: { status: 'pending', message: 'Waiting for top outlier…' },
    blueprint: { status: 'pending', message: 'Waiting for dissection…' },
  };
  renderTheater(stages);
  say('research');
  try {
    const resp = await fetch('/api/pipeline/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(buildBrief(form)),
    });
    if (!resp.ok) throw new Error(await resp.text());
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buf = '';
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const blocks = buf.split('\n\n');
      buf = blocks.pop() || '';
      for (const blk of blocks) {
        const lines = blk.split('\n');
        let ev = 'message', dataStr = '';
        for (const ln of lines) {
          if (ln.startsWith('event:')) ev = ln.slice(6).trim();
          else if (ln.startsWith('data:')) dataStr += ln.slice(5).trim();
        }
        if (!dataStr) continue;
        const payload = JSON.parse(dataStr);
        if (ev === 'step' && payload.stage) {
          stages[payload.stage] = { status: payload.status, message: payload.message };
          renderTheater(stages);
        } else if (ev === 'done') {
          await refreshWorkspace();
          if (payload.run_id) await loadRun(payload.run_id);
          if (payload.dissection_slug) await loadDis(payload.dissection_slug);
          if (payload.blueprint_id) {
            await loadBp(payload.blueprint_id);
            tab('blueprint');
            toast('Auto Pakuri complete');
          }
        } else if (ev === 'error') {
          throw new Error(payload.message || 'Pipeline failed');
        }
      }
    }
  } catch (e) {
    say('research', e.message, true);
  } finally {
    controls.forEach(c => c.disabled = false);
  }
}

/* ---------- thumbnails & charts ---------- */
function resolveThumbUrl(item) {
  if (item.platform === 'youtube' && item.id && item.id.startsWith('yt:')) {
    return `https://i.ytimg.com/vi/${item.id.slice(3)}/mqdefault.jpg`;
  }
  return item.thumbnail_url && /^https?:\/\//i.test(item.thumbnail_url) ? item.thumbnail_url : '';
}

function renderThumb(item, idx = 0) {
  const mono = item.platform === 'youtube' ? 'YT' : item.platform === 'reddit' ? 'RD' : item.platform === 'tiktok' ? 'TT' : 'X';
  const dur = fmtDur(item.duration_s);
  const durHtml = dur ? `<span class="thumb-dur">${dur}</span>` : '';
  const src = resolveThumbUrl(item);
  if (src) {
    const loadAttr = idx < 15 ? 'eager' : 'lazy';
    return `<a class="thumb-link" href="${safeUrl(item.url)}" target="_blank" rel="noopener">
      <img loading="${loadAttr}" decoding="sync" referrerpolicy="no-referrer" src="${esc(src)}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('span'),{className:'thumb-ph',textContent:'${mono}'}))">
      ${durHtml}
    </a>`;
  }
  return `<a class="thumb-link" href="${safeUrl(item.url)}" target="_blank" rel="noopener"><span class="thumb-ph">${mono}</span>${durHtml}</a>`;
}

let RADAR_BY_ID = {};

function renderRadarCard(item) {
  const card = $('#radar-card');
  if (!card || !item) return;
  const m = item.metrics || {};
  const src = resolveThumbUrl(item);
  const liftPct = Math.min(100, Math.max(8, Math.log2(Math.max(1, m.outlier_ratio || 1)) * 18));
  card.hidden = false;
  card.innerHTML = `
    <div class="radar-card-img">
      ${src ? `<img referrerpolicy="no-referrer" src="${esc(src)}" alt="">` : ''}
      <span class="radar-lift">${fx(m.outlier_ratio)}×</span>
    </div>
    <div class="radar-card-body">
      <div class="radar-card-title">${esc(item.title)}</div>
      <div class="radar-card-meta"><span>${esc(item.platform)} · ${esc(item.author || '—')}</span><span>${compact(item.views)} views</span></div>
      <div class="lift-bar" title="Outlier lift vs baseline"><i style="width:${liftPct.toFixed(0)}%"></i></div>
      <div class="radar-card-foot">
        <span class="mono mute">Mod-Z ${fx(m.modified_z_score)} · Fit ${Math.round(item.intent_fit_score || 0)}</span>
        ${item.has_video && /^https?:/i.test(item.url) ? `<button class="link" data-dissect="${esc(item.url)}">${esc(t('act_dissect'))}</button>` : ''}
      </div>
    </div>`;
}

function renderOutlierScatter(items) {
  const pts = arr(items).filter(i => (i.views || 0) > 0 && (i.metrics?.outlier_ratio || 0) > 0);
  if (pts.length < 2) return '';
  RADAR_BY_ID = Object.fromEntries(pts.map(i => [i.id, i]));

  const W = 900, H = 186, PL = 46, PR = 18, PT = 14, PB = 26;
  const xs = pts.map(i => Math.log10(Math.max(10, i.views)));
  const ys = pts.map(i => Math.log10(Math.max(0.25, i.metrics.outlier_ratio)));
  const minX = Math.floor(Math.min(...xs)), maxX = Math.ceil(Math.max(...xs) + 0.1);
  const minY = Math.min(-0.3, Math.floor(Math.min(...ys) * 2) / 2);
  const maxY = Math.max(1.2, Math.ceil(Math.max(...ys) * 2) / 2);

  const sx = v => PL + ((v - minX) / Math.max(0.5, maxX - minX)) * (W - PL - PR);
  const sy = v => PT + (1 - (v - minY) / Math.max(0.5, maxY - minY)) * (H - PT - PB);

  const yTicks = [1, 3, 10, 30, 100].filter(v => Math.log10(v) >= minY && Math.log10(v) <= maxY);
  const yGrid = yTicks.map(v => {
    const y = sy(Math.log10(v)).toFixed(1);
    return `<line class="grid-line" x1="${PL}" y1="${y}" x2="${W - PR}" y2="${y}" ${v === 3 ? 'stroke-dasharray="3 3"' : ''}/>
      <text class="axis-txt" x="${PL - 6}" y="${+y + 3}" text-anchor="end">${v}×</text>`;
  }).join('');

  const xTicks = [];
  for (let p = minX; p <= maxX; p++) xTicks.push(p);
  const xGrid = xTicks.map(p => {
    const x = sx(p).toFixed(1);
    return `<line class="grid-line" x1="${x}" y1="${PT}" x2="${x}" y2="${H - PB}"/>
      <text class="axis-txt" x="${x}" y="${H - 8}" text-anchor="middle">${compact(10 ** p)}</text>`;
  }).join('');

  const circles = pts.map(i => {
    const m = i.metrics || {};
    const x = sx(Math.log10(Math.max(10, i.views))).toFixed(1);
    const y = sy(Math.log10(Math.max(0.25, m.outlier_ratio))).toFixed(1);
    const fit = i.intent_fit_score ?? 50;
    const r = (4 + (Math.min(100, Math.max(0, fit)) / 100) * 5).toFixed(1);
    const fill = m.is_statistical_outlier ? '#e55336' : (m.is_top_performer ? '#eef0f4' : '#5c6370');
    const op = m.is_statistical_outlier ? '0.9' : '0.55';
    return `<circle class="dot-pt" data-jump="${esc(i.id)}" cx="${x}" cy="${y}" r="${r}" fill="${fill}" opacity="${op}"/>`;
  }).join('');

  return `<div class="chart-box" id="radar-box">
    <div class="chart-head">
      <span>${esc(t('chart_radar'))}</span>
      <div class="chart-legend">
        <span><i style="background:#e55336"></i>${esc(t('lg_outlier'))}</span>
        <span><i style="background:#eef0f4"></i>${esc(t('lg_top'))}</span>
        <span><i style="background:#5c6370"></i>${esc(t('lg_base'))}</span>
      </div>
    </div>
    <svg class="chart-svg" viewBox="0 0 ${W} ${H}">${yGrid}${xGrid}${circles}</svg>
    <div id="radar-card" class="radar-card" hidden></div>
    <div class="chart-tip" id="radar-tip">${esc(t('chart_tip_default'))}</div>
  </div>`;
}

function renderColorBarcode(d) {
  const shots = arr(d.shots);
  if (!shots.length) return '';
  const total = Math.max(0.5, d.duration_s || shots[shots.length - 1].end_s || 1);
  const hookPct = Math.min(100, (3.0 / total) * 100).toFixed(2);
  const segs = shots.map((s, idx) => {
    const w = Math.max(0.8, (s.duration_s / total) * 100).toFixed(3);
    const c = hex(s.look?.palette?.[0]?.hex) || '#2d3340';
    return `<div class="barcode-seg ${idx === S.shot ? 'active' : ''}" data-shot-bar="${idx}" style="width:${w}%;background:${c}" title="#${s.shot_number} · ${fx(s.start_s)}–${fx(s.end_s)}s · ${c}"></div>`;
  }).join('');
  return `<div class="barcode-wrap">
    <div class="barcode-head">
      <span>${esc(t('barcode_title'))}</span>
      <span id="barcode-time" class="mono">00.0s / ${fx(total)}s</span>
    </div>
    <div class="barcode-track" id="barcode-track">
      ${segs}
      <div class="barcode-hook-mark" style="width:${hookPct}%" title="0–3s Hook Window"></div>
      <div class="barcode-playhead" id="barcode-playhead"></div>
    </div>
  </div>`;
}

function renderRhythmChart(d) {
  const shots = arr(d.shots);
  if (!shots.length) return '';
  const W = 900, H = 82, PT = 6, PB = 16;
  const totalDur = Math.max(0.5, d.duration_s || shots[shots.length - 1].end_s || 1);
  const maxShotDur = Math.max(...shots.map(s => s.duration_s || 0.1), 1);
  const innerH = H - PT - PB;

  const bars = shots.map((s, idx) => {
    const x = ((s.start_s / totalDur) * W).toFixed(2);
    const bw = Math.max(2, ((s.duration_s / totalDur) * W) - 1.5).toFixed(2);
    const bh = Math.max(5, ((s.duration_s / maxShotDur) * (innerH * 0.7))).toFixed(1);
    const y = (PT + innerH - bh).toFixed(1);
    const c = hex(s.look?.palette?.[0]?.hex) || '#3d4452';
    const active = idx === S.shot;
    const tip = `#${s.shot_number} (${fx(s.start_s)}–${fx(s.end_s)}s) · ${human(s.camera?.move)} · ${human(s.framing?.shot_scale)}`;
    return `<rect class="shot-bar" data-shot-bar="${idx}" data-rtip="${esc(tip)}" x="${x}" y="${y}" width="${bw}" height="${bh}" rx="1.5" fill="${c}" opacity="${active ? '1' : '0.58'}" ${active ? 'stroke="#e55336" stroke-width="1.5"' : ''}/>`;
  }).join('');

  const curve = arr(d.brightness_curve?.mean);
  let lumaLine = '';
  if (curve.length > 1) {
    const maxL = Math.max(...curve, 255);
    const pts = curve.map((v, i) => `${((i / (curve.length - 1)) * W).toFixed(1)},${(PT + (1 - v / maxL) * innerH).toFixed(1)}`).join(' ');
    lumaLine = `<polyline points="${pts}" fill="none" stroke="rgba(238,240,244,0.75)" stroke-width="1.2" pointer-events="none"/>`;
  }

  let motionLine = '';
  if (shots.length > 1) {
    const maxM = Math.max(...shots.map(s => s.camera?.motion_energy || 0), 1);
    const mpts = shots.map(s => {
      const mx = (((s.start_s + s.end_s) / 2) / totalDur) * W;
      const my = PT + (1 - (s.camera?.motion_energy || 0) / maxM) * innerH;
      return `${mx.toFixed(1)},${my.toFixed(1)}`;
    }).join(' ');
    motionLine = `<polyline points="${mpts}" fill="none" stroke="#e55336" stroke-width="1.3" stroke-dasharray="3 2" pointer-events="none"/>`;
  }

  const ticks = [0, 0.25, 0.5, 0.75, 1].map(p => {
    const tx = (p * W).toFixed(1);
    const anchor = p === 0 ? 'start' : p === 1 ? 'end' : 'middle';
    return `<text class="axis-txt" x="${tx}" y="${H - 2}" text-anchor="${anchor}">${fx(p * totalDur)}s</text>`;
  }).join('');

  return `<details class="fold"><summary>${esc(t('chart_rhythm'))}</summary>
    <div class="chart-box" style="margin-top:8px">
      <div class="chart-head">
        <span id="rhythm-tip">${esc(t('chart_rhythm_tip'))}</span>
        <div class="chart-legend">
          <span><i style="background:#8b92a2"></i>${esc(t('lg_dur'))}</span>
          <span><i style="background:#eef0f4"></i>${esc(t('lg_luma'))}</span>
          <span><i style="background:#e55336"></i>${esc(t('lg_motion'))}</span>
        </div>
      </div>
      <svg class="chart-svg" viewBox="0 0 ${W} ${H}">${bars}${lumaLine}${motionLine}${ticks}</svg>
    </div>
  </details>`;
}

/* ---------- research & trends view ---------- */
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
    out.innerHTML = `<p class="empty">${esc(t('empty_research'))}</p>`;
    return;
  }
  const p = r.plan || {};
  const queries = [...arr(p.queries), ...arr(r.snowball_queries)];
  const line = (label, list) => arr(list).length ? `<div class="row"><b>${esc(label)}</b><span>${list.map(esc).join(' <span class="mute">/</span> ')}</span></div>` : '';
  const platforms = [...new Set(arr(r.items).map(i => i.platform))];
  out.innerHTML = `
    <div class="thesis">
      <p>${esc(p.intent_thesis || r.synthesis_summary)}</p>
      <details class="fold">
        <summary>${esc(t('research_details', queries.length))}</summary>
        ${p.intent_thesis && r.synthesis_summary ? `<div class="row"><b>${esc(t('lbl_read'))}</b><span>${esc(r.synthesis_summary)}</span></div>` : ''}
        ${line(t('lbl_pains'), p.audience_pains)}${line(t('lbl_angles'), p.visual_angles)}
        ${queries.map(q => typeof q === 'string'
          ? `<div class="row"><b></b><span class="mono">${esc(q)}</span></div>`
          : `<div class="row"><b>${esc(q.platform)}</b><span><span class="mono">${esc(q.query)}</span> <span class="mute">${q.subreddit ? `r/${esc(q.subreddit)} · ` : ''}${esc(q.angle)}</span></span></div>`).join('')}
        ${arr(r.adapter_notes).map(n => `<div class="row"><b>${esc(t('lbl_note'))}</b><span>${esc(n)}</span></div>`).join('')}
      </details>
    </div>
    ${renderOutlierScatter(r.items)}
    <div class="filters">
      ${[['all', t('flt_all')], ['outliers', t('flt_outliers')], ['top', t('flt_top')]].map(([k, l]) => `<button data-filter="${k}" aria-pressed="${S.filter === k}">${esc(l)}</button>`).join('')}
      <div class="right-tools">
        <select id="platform" class="quiet" aria-label="Platform"><option value="">${esc(t('all_platforms'))}</option>${platforms.map(x => `<option ${x === S.platform ? 'selected' : ''}>${esc(x)}</option>`).join('')}</select>
        <div class="view-seg">
          <button data-vmode="wall" aria-pressed="${S.viewMode === 'wall'}">${esc(t('view_wall'))}</button>
          <button data-vmode="table" aria-pressed="${S.viewMode === 'table'}">${esc(t('view_table'))}</button>
        </div>
      </div>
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

  if (!rows.length) {
    $('#table').innerHTML = `<p class="empty">${esc(t('empty_filter'))}</p>`;
    return;
  }

  if (S.viewMode === 'wall') {
    $('#table').innerHTML = `<div class="wall">${rows.map((i, idx) => {
      const m = i.metrics || {};
      const src = resolveThumbUrl(i);
      const dur = fmtDur(i.duration_s);
      const mono = i.platform === 'youtube' ? 'YT' : i.platform === 'reddit' ? 'RD' : i.platform === 'tiktok' ? 'TT' : 'X';
      const hot = m.is_statistical_outlier ? 'hot' : '';
      return `<article class="wall-card" data-item-id="${esc(i.id)}">
        <a class="wall-thumb" href="${safeUrl(i.url)}" target="_blank" rel="noopener">
          ${src ? `<img loading="${idx < 12 ? 'eager' : 'lazy'}" decoding="sync" referrerpolicy="no-referrer" src="${esc(src)}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('span'),{className:'thumb-ph',textContent:'${mono}'}))">` : `<span class="thumb-ph">${mono}</span>`}
          <span class="wall-lift ${hot}">${has(m.outlier_ratio) ? fx(m.outlier_ratio) + '×' : mono}</span>
          ${dur ? `<span class="thumb-dur">${dur}</span>` : ''}
        </a>
        <div class="wall-body">
          <a class="wall-title" href="${safeUrl(i.url)}" target="_blank" rel="noopener">${esc(i.title || i.url)}</a>
          <span class="kicker">${esc(i.platform)} · ${esc(i.author || '—')}${i.is_short ? ' · short' : ''}</span>
          <div class="wall-foot">
            <span>${compact(i.views)} · Fit ${Math.round(i.intent_fit_score || 0)}</span>
            ${i.has_video && /^https?:/i.test(i.url) ? `<button class="link" data-dissect="${esc(i.url)}">${esc(t('act_dissect'))}</button>` : ''}
          </div>
        </div>
      </article>`;
    }).join('')}</div>`;
    return;
  }

  $('#table').innerHTML = `<table>
    <thead><tr><th>${esc(t('th_title'))}</th><th class="num">${esc(t('th_views'))}</th><th class="num">${esc(t('th_outlier'))}</th><th class="num">${esc(t('th_modz'))}</th><th class="num">${esc(t('th_fit'))}</th><th></th></tr></thead>
    <tbody>${rows.map((i, idx) => {
      const m = i.metrics || {}, fit = i.intent_fit_score;
      return `<tr data-item-id="${esc(i.id)}">
        <td><div class="title-cell">${renderThumb(i, idx)}<div class="title-meta"><a href="${safeUrl(i.url)}" target="_blank" rel="noopener">${esc(i.title || i.url)}</a><span class="kicker">${esc(i.platform)} · ${esc(i.author || '—')}${i.is_short ? ' · short' : ''}</span></div></div></td>
        <td class="num mono">${compact(i.views)}</td>
        <td class="num mono" title="${esc(m.baseline_source)}"><b>${has(m.outlier_ratio) ? fx(m.outlier_ratio) + '×' : '—'}</b></td>
        <td class="num mono dim">${fx(m.modified_z_score)}</td>
        <td class="num mono dim" title="${esc(i.intent_fit_reason)}">${has(fit) ? Math.round(fit) : '—'}</td>
        <td class="num">${i.has_video && /^https?:/i.test(i.url) ? `<button class="link" data-dissect="${esc(i.url)}">${esc(t('act_dissect'))}</button>` : ''}</td>
      </tr>`;
    }).join('')}</tbody></table>`;
}

function setRmode(mode) {
  S.rmode = mode;
  $$('[data-rmode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.rmode === mode));
  $('#pane-deep').hidden = mode !== 'deep';
  $('#pane-trends').hidden = mode !== 'trends';
  $('#run-select').hidden = mode !== 'deep';
  $('#trend-select').hidden = mode !== 'trends';
}

function setTrend(tr) {
  S.trend = tr;
  S.tsource = '';
  syncSelects();
  renderTrends();
}

function renderTrends() {
  const tr = S.trend, out = $('#trend-out');
  if (!out) return;
  if (!tr) {
    out.innerHTML = `<p class="empty">${esc(t('empty_trends'))}</p>`;
    return;
  }
  const sources = [...new Set(arr(tr.signals).map(s => s.source))];
  const rows = arr(tr.signals).filter(s => !S.tsource || s.source === S.tsource);
  out.innerHTML = `
    <div class="filters">
      <button data-tsrc="" aria-pressed="${!S.tsource}">${esc(t('all_sources'))} (${arr(tr.signals).length})</button>
      ${sources.map(src => `<button data-tsrc="${esc(src)}" aria-pressed="${S.tsource === src}">${esc(human(src))} (${tr.source_counts?.[src] ?? 0})</button>`).join('')}
    </div>
    <div class="scroll"><table>
      <thead><tr><th>${esc(t('th_title'))}</th><th class="num">${esc(t('th_signal'))}</th><th></th></tr></thead>
      <tbody>${rows.map((s, idx) => {
        const fakeItem = { platform: s.source.includes('youtube') ? 'youtube' : (s.source.includes('tiktok') ? 'tiktok' : 'x'), id: s.id.replace(/^yts:/, ''), url: s.url, thumbnail_url: s.thumbnail_url, duration_s: s.duration_s };
        return `<tr>
          <td><div class="title-cell">${renderThumb(fakeItem, idx)}<div class="title-meta"><a href="${safeUrl(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a><span class="kicker">${esc(human(s.source))} · ${esc(s.author || s.region)}${s.promo_angle ? ` — ${esc(s.promo_angle)}` : ''}</span></div></div></td>
          <td class="num mono dim">${esc(s.traffic_label || compact(s.views))}</td>
          <td class="num">${s.has_video && /^https?:/i.test(s.url) ? `<button class="link" data-dissect="${esc(s.url)}">${esc(t('act_dissect'))}</button>` : ''}</td>
        </tr>`;
      }).join('')}</tbody>
    </table></div>`;
}

/* ---------- dissect view (Live X-Ray Video HUD + MovieBarcode) ---------- */
function artifact(path) {
  if (!path || !S.dis) return '';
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
    out.innerHTML = `<p class="empty">${esc(t('empty_dissect'))}</p>`;
    return;
  }
  const stats = [
    `${fx(d.duration_s)}s · ${esc(d.aspect)}`,
    esc(t('shots_unit', d.shot_count)),
    `${fx(d.cuts_per_minute)} CPM`,
    `${d.bpm ? Math.round(d.bpm) : '—'} BPM`,
    `${esc(human(d.dominant_lighting))} · ${esc(human(d.dominant_color_temp))}`,
    `VIDEO.md ${d.videomd_valid ? '✓' : '✕'}`,
    d.sandbox_used ? `sandbox:${d.sandbox_used}` : '',
  ].filter(Boolean);

  const firstKf = d.shots?.[0]?.keyframe_path ? artifact(d.shots[0].keyframe_path) : '';
  const videoSrc = artifact('source.mp4');

  out.innerHTML = `
    <h2 style="margin:0">${esc(d.title)} <span class="kicker">${esc(d.platform)}</span></h2>
    <div class="ribbon">${stats.map(s => `<span>${s}</span>`).join('')}</div>
    <div class="palette">${arr(d.dominant_palette).filter(c => hex(c.hex)).map(c => `<button data-copy="${c.hex}" title="${c.hex}" aria-label="${c.hex}" style="background:${c.hex};flex-grow:${+c.share || 0}"></button>`).join('')}</div>
    ${renderColorBarcode(d)}
    <div class="stage">
      <div>
        <div class="viewer" id="viewer">
          <div class="frame">
            ${S.playerMode === 'video'
              ? `<video id="xray-video" src="${esc(videoSrc)}" poster="${esc(firstKf)}" playsinline preload="metadata"></video>`
              : `<img id="xray-img" src="${esc(firstKf)}" alt="Shot keyframe">`}
            <svg id="ov" viewBox="0 0 100 100" preserveAspectRatio="none"></svg>
            <div class="hud-layer" id="hud-layer"></div>
          </div>
        </div>
        <div class="player-bar">
          ${S.playerMode === 'video' ? `<button class="play-btn" id="btn-play">${esc(t('btn_play'))}</button>` : ''}
          <div class="view-seg">
            <button data-pmode="video" aria-pressed="${S.playerMode === 'video'}">${esc(t('mode_video'))}</button>
            <button data-pmode="frame" aria-pressed="${S.playerMode === 'frame'}">${esc(t('mode_frame'))}</button>
          </div>
          <div class="toggles">
            ${[['thirds', t('ov_thirds')], ['subject', t('ov_subject')], ['safe', t('ov_safe')], ['hud', t('ov_hud')]].map(([k, l]) => `<button data-overlay="${k}" aria-pressed="${S.overlay[k]}">${esc(l)}</button>`).join('')}
          </div>
          <span class="mono counter" id="counter"></span>
        </div>
      </div>
      <div id="telemetry"></div>
    </div>
    <div class="strip" id="strip">${arr(d.shots).map((s, i) => `<button data-shot="${i}">${s.keyframe_path ? `<img loading="lazy" src="${esc(artifact(s.keyframe_path))}" alt="Shot ${esc(s.shot_number)}">` : '<span class="ph"></span>'}<span class="mono">${fx(s.start_s)}s</span></button>`).join('')}</div>
    <div id="rhythm-wrap">${renderRhythmChart(d)}</div>
    <div class="subtabs">${[['hook', t('sub_hook')], ['grammar', t('sub_grammar')], ['videomd', t('sub_videomd')]].map(([k, l]) => `<button data-sub="${k}" aria-pressed="${S.sub === k}">${esc(l)}</button>`).join('')}</div>
    <div id="sub"></div>`;

  bindVideoSync();
  renderShot(false);
  renderSub();
}

function bindVideoSync() {
  const vid = $('#xray-video');
  const playBtn = $('#btn-play');
  if (vid) {
    vid.addEventListener('error', () => {
      // Fallback cleanly to keyframe mode if source.mp4 is unavailable
      if (S.playerMode === 'video') {
        S.playerMode = 'frame';
        renderDissection();
      }
    });
    vid.addEventListener('loadedmetadata', () => drawOverlay());
    vid.addEventListener('play', () => { if (playBtn) playBtn.textContent = t('btn_pause'); });
    vid.addEventListener('pause', () => { if (playBtn) playBtn.textContent = t('btn_play'); });
    vid.addEventListener('timeupdate', () => syncFromVideoTime(vid.currentTime));
  }
  if (playBtn && vid) {
    playBtn.addEventListener('click', () => vid.paused ? vid.play() : vid.pause());
  }

  // Scrubbable Color Barcode click/drag
  const track = $('#barcode-track');
  if (track) {
    let dragging = false;
    const seekAt = e => {
      const rect = track.getBoundingClientRect();
      const frac = Math.max(0, Math.min(1, (e.clientX - rect.left) / Math.max(1, rect.width)));
      const sec = frac * (S.dis.duration_s || 1);
      const v = $('#xray-video');
      if (v) v.currentTime = sec;
      syncFromVideoTime(sec, true);
    };
    track.addEventListener('mousedown', e => { dragging = true; seekAt(e); });
    window.addEventListener('mousemove', e => { if (dragging) seekAt(e); });
    window.addEventListener('mouseup', () => { dragging = false; });
  }
}

function syncFromVideoTime(sec, forceRender = false) {
  const d = S.dis;
  if (!d) return;
  const total = Math.max(0.5, d.duration_s || 1);
  const pct = Math.max(0, Math.min(100, (sec / total) * 100));
  const ph = $('#barcode-playhead');
  if (ph) ph.style.left = `${pct.toFixed(2)}%`;
  const bt = $('#barcode-time');
  if (bt) bt.textContent = `${fx(sec)}s / ${fx(total)}s`;

  const shots = arr(d.shots);
  const idx = shots.findIndex(s => sec >= s.start_s && sec < s.end_s);
  const targetIdx = idx >= 0 ? idx : Math.max(0, shots.length - 1);
  if (targetIdx !== S.shot || forceRender) {
    S.shot = targetIdx;
    renderShot(false);
  }
  updateHud(sec);
}

function updateHud(currentSec = null) {
  const hud = $('#hud-layer');
  if (!hud || !S.dis) return;
  if (!S.overlay.hud) { hud.innerHTML = ''; return; }
  const s = arr(S.dis.shots)[S.shot];
  if (!s) { hud.innerHTML = ''; return; }
  const tNow = currentSec !== null ? currentSec : s.start_s;
  const toCut = Math.max(0, s.end_s - tNow);
  const inHook = tNow < 3.0;
  hud.innerHTML = `
    <div class="hud-row">
      <div style="display:flex;gap:6px;flex-wrap:wrap">
        ${inHook ? '<span class="hud-chip hook">HOOK 0–3s</span>' : ''}
        <span class="hud-chip"><i class="hud-dot"></i>#${String(s.shot_number).padStart(2, '0')} · ${esc(human(s.framing?.shot_scale))} · ${esc(human(s.camera?.move))}</span>
      </div>
      <span class="hud-chip cut">-${fx(toCut)}s → CUT</span>
    </div>
    ${s.transcript_segment ? `<div class="hud-sub">“${esc(s.transcript_segment.slice(0, 90))}”</div>` : '<div></div>'}`;
}

function renderShot(seekVideo = true) {
  const shots = arr(S.dis.shots), s = shots[S.shot];
  if (!s) return;
  const f = s.framing || {}, c = s.camera || {}, l = s.look || {};

  if (S.playerMode === 'frame') {
    const img = $('#xray-img');
    if (img && s.keyframe_path) {
      img.src = artifact(s.keyframe_path);
      img.onload = drawOverlay;
    }
  } else if (seekVideo) {
    const vid = $('#xray-video');
    if (vid) {
      try { vid.currentTime = s.start_s + 0.05; } catch {}
    }
    const ph = $('#barcode-playhead');
    if (ph) ph.style.left = `${((s.start_s / Math.max(0.5, S.dis.duration_s || 1)) * 100).toFixed(2)}%`;
  }

  drawOverlay();
  updateHud(S.playerMode === 'video' && $('#xray-video') ? $('#xray-video').currentTime : s.start_s);
  if ($('#counter')) $('#counter').textContent = `${S.shot + 1} / ${shots.length}  ← →`;

  $$('.barcode-seg').forEach((el, i) => el.classList.toggle('active', i === S.shot));

  const rows = [
    [t('k_timecode'), `<span class="mono">${fx(s.start_s).padStart(4, '0')}–${fx(s.end_s).padStart(4, '0')}s · ${fx(s.duration_s)}s</span>`],
    [t('k_role'), esc(human(s.narrative_role))],
    [t('k_scale'), esc(human(f.shot_scale))],
    [t('k_person'), `${esc(human(f.primary_zone))} <span class="mute">${esc(t('people_faces', f.person_count ?? 0, f.face_count ?? 0))}</span>`],
    [t('k_camera'), `${esc(human(c.move))} <span class="mono mute">energy ${fx(c.motion_energy, 2)}</span>`],
    [t('k_light'), `${esc(human(l.lighting_style))} · ${esc(human(l.color_temp_label))} <span class="mono mute">${l.color_temp_k ? Math.round(l.color_temp_k) + 'K' : ''}</span>`],
    [t('k_palette'), dots(l.palette)],
    [t('k_line'), s.transcript_segment ? `“${esc(s.transcript_segment)}”` : '<span class="mute">—</span>'],
  ];
  const extra = s.seen_summary
    ? `<details class="fold"><summary>${esc(t('k_seen'))} / ${esc(t('k_thirds'))}</summary><dl><dt>${esc(t('k_seen'))}</dt><dd>${esc(s.seen_summary)}</dd><dt>${esc(t('k_thirds'))}</dt><dd class="mono">${fx(f.rule_of_thirds_score, 2)}</dd></dl></details>`
    : '';
  $('#telemetry').innerHTML = `<dl>${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v || '—'}</dd>`).join('')}</dl>${extra}`;

  const strip = $('#strip');
  if (strip) {
    $$('button', strip).forEach((b, i) => i === S.shot ? b.setAttribute('aria-current', 'true') : b.removeAttribute('aria-current'));
    const on = strip.children[S.shot];
    if (on && (on.offsetLeft < strip.scrollLeft || on.offsetLeft + on.offsetWidth > strip.scrollLeft + strip.clientWidth)) {
      strip.scrollLeft = on.offsetLeft - strip.clientWidth / 2;
    }
  }
}

function toRect(b, media) {
  if (!b) return null;
  let [x, y, w, h] = Array.isArray(b) ? b : [b.x ?? b.x1, b.y ?? b.y1, b.w ?? b.width, b.h ?? b.height];
  const corners = !Array.isArray(b) && has(b.x2);
  if (corners) { w = b.x2 - x; h = b.y2 - y; }
  if (![x, y, w, h].every(Number.isFinite)) return null;
  const unit = Math.max(x, y, w, h) <= 1.01;
  const W = unit ? 1 : (media.videoWidth || media.naturalWidth || 1);
  const H = unit ? 1 : (media.videoHeight || media.naturalHeight || 1);
  if (!W || !H) return null;
  if (Array.isArray(b) && w > x && h > y && (x + w > W * 1.01 || y + h > H * 1.01)) { w -= x; h -= y; }
  return [x / W * 100, y / H * 100, w / W * 100, h / H * 100];
}

function drawOverlay() {
  const svg = $('#ov');
  const media = $('#xray-video') || $('#xray-img');
  if (!svg || !media || !S.dis) return;
  const s = S.dis.shots[S.shot];
  if (!s) return;
  const f = s.framing || {};
  const rect = ([x, y, w, h], extra = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" ${extra}/>`;
  let g = '';
  if (S.overlay.thirds) g += '<path d="M33.33 0V100M66.67 0V100M0 33.33H100M0 66.67H100" stroke="rgba(255,255,255,0.4)" stroke-dasharray="2 2"/>';
  if (S.overlay.subject) g += arr(f.boxes).map(b => { const r = toRect(b.bbox, media); return r ? rect(r, 'stroke="#34d399" stroke-width="1.6"') : ''; }).join('');
  if (S.overlay.safe) {
    const mw = media.videoWidth || media.naturalWidth || S.dis.width || 16;
    const mh = media.videoHeight || media.naturalHeight || S.dis.height || 9;
    const vertical = mh > mw;
    const zone = f.caption_safe_zone || 'bottom-third';
    const y = /top|upper/i.test(zone) ? 10 : /cent|mid/i.test(zone) ? 42 : 72;
    g += rect([8, y, vertical ? 84 : 84, 18], 'stroke="rgba(229,83,54,0.75)" stroke-dasharray="3 2" style="fill:rgba(229,83,54,.08)"');
  }
  svg.innerHTML = g;
}

function step(i) {
  const n = arr(S.dis?.shots).length;
  if (!n) return;
  S.shot = Math.max(0, Math.min(n - 1, i));
  renderShot(true);
}

const listHtml = list => arr(list).length ? `<ul class="list">${list.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : `<p class="mute">${esc(t('none_recorded'))}</p>`;
const defs = rows => `<dl>${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${has(v) ? esc(v) : '—'}</dd>`).join('')}</dl>`;

function renderSub() {
  const d = S.dis, el = $('#sub');
  if (!el || !d) return;
  if (S.sub === 'hook') {
    const h = d.hook || {};
    el.innerHTML = `
      <p style="font-size:14px"><b>${esc(human(h.archetype))}</b> <span class="mono mute">· ${has(h.hook_cuts) ? esc(t('first_at', h.hook_cuts, fx(h.first_cut_s))) : ''}</span></p>
      ${h.hook_sheet_path ? `<img class="sheet" src="${esc(artifact(h.hook_sheet_path))}" alt="Hook contact sheet">` : ''}
      <details class="fold">
        <summary>${esc(t('hook_details'))}</summary>
        ${defs([
          [t('k_scroll'), h.scroll_stop_mechanism],
          [t('k_vis03'), h.visual_event_0_3s],
          [t('k_aud03'), h.audio_line_0_3s],
          [t('k_delta'), h.visual_audio_delta],
        ])}
      </details>`;
  } else if (S.sub === 'grammar') {
    el.innerHTML = `
      ${d.one_line_format ? `<p style="font-size:14px;margin-bottom:10px">${esc(d.one_line_format)}</p>` : ''}
      <div class="two">
        <div><h2 style="margin-top:8px">${esc(t('h_constants'))}</h2>${listHtml(d.pakuri_constants)}</div>
        <div><h2 style="margin-top:8px">${esc(t('h_variables'))}</h2>${listHtml(d.pakuri_variables)}</div>
      </div>
      ${arr(d.visual_grammar_notes).length ? `<details class="fold"><summary>${esc(t('grammar_notes', d.visual_grammar_notes.length))}</summary>${listHtml(d.visual_grammar_notes)}</details>` : ''}
      <p style="margin-top:18px"><button class="link" data-act="use">${esc(t('use_in_bp'))}</button></p>`;
  } else {
    const layers = ['VIDEO.md', 'timeline', 'content', 'look', 'sound', 'pakuri'];
    const raw = (label, path) => path ? `<a href="${esc(artifact(path))}" target="_blank" rel="noopener">${label}</a>` : '';
    el.innerHTML = `
      <div class="layers">${layers.map(l => `<button data-layer="${l}" aria-pressed="${S.layer === l}">${l}</button>`).join('')}
        <span class="raw"><a href="${esc(artifact('data/timeline.json'))}" target="_blank" rel="noopener">timeline.json</a>${raw('edit.json', d.editast_json_path)}${raw('FCPXML', d.fcpxml_path)}</span></div>
      <pre id="layer">${esc(t('loading'))}</pre>`;
    loadLayer();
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
  return busy('dissect', t('busy_dissect'), [$('button', form), $('#upload')], async () => {
    setDissection(await api('/api/dissect', { json: { source, skip_vlm: $('#skip-vlm').checked } }));
    await refreshWorkspace();
  });
}

/* ---------- blueprint view + 9:16 Side-by-Side Pakuri Simulator ---------- */
function setBlueprint(bp) {
  S.bp = bp;
  S.hooks = arr(bp.hook_variants);
  S.activeHook = 0;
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

const HOOK_SPEC_KEYS = [
  ['sp_visual', 'visual_direction'],
  ['sp_framing', 'person_placement'],
  ['sp_camera', 'camera_and_motion'],
  ['sp_color', 'color_and_lighting'],
  ['sp_audio', 'audio_cue'],
  ['sp_trigger', 'psychological_trigger'],
];

const hooksMarkdown = () => S.hooks.map((h, i) => [
  `## ${i + 1}. ${h.hook_title} (${human(h.archetype)}, ${h.time_window})`,
  `> ${h.spoken_line}`,
  `- On-screen: ${h.on_screen_text}`,
  ...HOOK_SPEC_KEYS.map(([lk, k]) => `- ${t(lk)}: ${h[k] ?? ''}`),
].join('\n')).join('\n\n');

function loose(v) {
  if (Array.isArray(v)) return v.map(loose).join(' · ');
  if (v && typeof v === 'object') return Object.entries(v).map(([k, x]) => `${human(k)}: ${loose(x)}`).join(' · ');
  return String(v ?? '');
}

let simTimer = null;
function playSim() {
  clearInterval(simTimer);
  const bp = S.bp;
  const cutAt = Math.min(2.8, Math.max(0.8, Number(bp?.recommended_pacing?.first_cut_s || 1.8)));
  const t0 = performance.now();
  const bar1 = $('#sim-bar-orig'), bar2 = $('#sim-bar-yours');
  const flash = $('#sim-flash'), clock = $('#sim-clock');
  let flashed = false;
  simTimer = setInterval(() => {
    const elap = (performance.now() - t0) / 1000;
    const pct = Math.min(100, (elap / 3.0) * 100);
    if (bar1) bar1.style.width = `${pct}%`;
    if (bar2) bar2.style.width = `${pct}%`;
    if (clock) clock.textContent = `${elap.toFixed(1)}s / 3.0s`;
    if (!flashed && elap >= cutAt) {
      flashed = true;
      if (flash) {
        flash.classList.add('on');
        setTimeout(() => flash.classList.remove('on'), 280);
      }
    }
    if (elap >= 3.0) {
      clearInterval(simTimer);
      if (clock) clock.textContent = `Cut @ ${fx(cutAt)}s`;
    }
  }, 40);
}

function renderSimulator() {
  const bp = S.bp, hooks = S.hooks;
  if (!hooks.length) return '';
  const h = hooks[S.activeHook] || hooks[0];
  const refSlug = arr(bp?.source_dissections)[0] || S.dis?.slug;
  const origImg = refSlug ? `/api/dissections/${enc(refSlug)}/artifact/frames/shot_01.jpg` : '';
  const cutS = bp?.recommended_pacing?.first_cut_s ?? 1.8;
  const pal = arr(bp?.recommended_visual_system?.palette);
  const gradBg = pal.length >= 2
    ? `linear-gradient(155deg, ${hex(pal[0]) || '#141824'} 0%, ${hex(pal[1]) || '#0b0d12'} 100%)`
    : 'linear-gradient(155deg, #1b1f2b 0%, #0a0b0d 100%)';

  return `<div class="sim-stage">
    <div class="phones">
      <div class="phone">
        <div class="phone-top"><span>${esc(t('sim_orig'))}</span><span>${fx(cutS)}s</span></div>
        <div class="phone-screen">
          ${origImg ? `<img src="${origImg}" alt="Original outlier shot 1" onerror="this.remove()">` : ''}
          <div class="phone-grid"></div>
          <div></div>
          <div class="phone-osd orig">${esc(refSlug || 'Outlier Ref')}</div>
        </div>
        <div class="phone-bar"><i id="sim-bar-orig"></i></div>
      </div>
      <span class="phone-arrow">→</span>
      <div class="phone pakuri">
        <div class="phone-top"><span>${esc(t('sim_yours'))}</span><span id="sim-clock">Cut @ ${fx(cutS)}s</span></div>
        <div class="phone-screen" style="background:${gradBg}">
          <div class="phone-grid"></div>
          <div class="phone-flash" id="sim-flash">CUT!</div>
          <div class="phone-subject">${esc(bp?.product_name || 'YOUR PRODUCT')}<br><span style="color:#34d399">${esc(human(bp?.recommended_visual_system?.dominant_shot_scale || 'MCU'))}</span></div>
          <div class="phone-osd">${esc(h.on_screen_text || h.hook_title)}</div>
        </div>
        <div class="phone-bar"><i id="sim-bar-yours"></i></div>
      </div>
    </div>
    <div class="sim-info">
      <span class="kicker">${esc(t('sim_title'))} · ${esc(human(h.archetype))}</span>
      <blockquote>“${esc(h.spoken_line)}”</blockquote>
      <p class="dim">${esc(h.visual_direction)}</p>
      <p class="mute mono">${esc(h.person_placement)}</p>
      <div class="sim-controls">
        <button class="primary" type="button" data-act="play-sim">${esc(t('sim_play'))}</button>
        <span class="mono mute">${dots(pal)}</span>
      </div>
    </div>
  </div>`;
}

function renderBlueprint() {
  const out = $('#bp-out'), bp = S.bp;
  if (!bp && !S.hooks.length) {
    out.innerHTML = `<p class="empty">${esc(t('empty_bp'))}</p>`;
    return;
  }
  let html = '';
  if (bp) {
    const p = bp.recommended_pacing || {}, v = bp.recommended_visual_system || {};
    const stats = [
      has(p.target_cpm) && `${fx(p.target_cpm)} CPM`,
      has(p.first_cut_s) && esc(t('first_cut', fx(p.first_cut_s))),
      has(p.avg_shot_length_s) && esc(t('avg_shot', fx(p.avg_shot_length_s))),
      ...['dominant_shot_scale', 'primary_person_zone', 'lighting_style', 'color_temp'].map(k => v[k] && esc(human(v[k]))),
      v.caption_safe_zone && esc(t('captions', human(loose(v.caption_safe_zone)))),
      arr(v.palette).length && dots(v.palette),
    ].filter(Boolean);
    html += `<div class="ribbon">${stats.map(s => `<span>${s}</span>`).join('')}</div>
      ${arr(bp.formula_constants).length ? `<details class="fold"><summary>${esc(t('formula_constants'))}</summary>${listHtml(bp.formula_constants)}</details>` : ''}`;
  }

  html += renderSimulator();

  html += `<div class="sect"><h2>${esc(t('h_hooks'))}</h2><button class="link" data-act="copy-hooks">${esc(t('copy_md'))}</button></div>
    <div class="deck">${S.hooks.map((h, idx) => `<article class="hook ${idx === S.activeHook ? 'selected' : ''}" data-hook-idx="${idx}">
      <div class="kicker">${esc(human(h.archetype))} · <span class="mono">${esc(h.time_window)}</span></div>
      <h3>${esc(h.hook_title)}</h3>
      <blockquote>“${esc(h.spoken_line)}”</blockquote>
      <span class="osd mono">${esc(h.on_screen_text)}</span>
      <details class="fold">
        <summary>${esc(t('shooting_details'))}</summary>
        <div class="specs">${HOOK_SPEC_KEYS.filter(([, k]) => has(h[k])).map(([lk, k]) => `<div><small>${esc(t(lk))}</small>${esc(h[k])}</div>`).join('')}</div>
      </details>
    </article>`).join('')}</div>`;

  if (bp) {
    const beats = arr(bp.storyboard);
    const barHtml = beats.length ? `<div class="timeline-bar">${beats.map(b => {
      const role = String(b.narrative_role || '').toLowerCase();
      const cls = role === 'hook' ? 'is-hook' : (role === 'cta' ? 'is-cta' : '');
      return `<div class="timeline-seg ${cls}" style="flex:${Math.max(1, +b.duration_s || 3)}" title="${esc(b.time_range)} · ${esc(role)}">${esc(role.toUpperCase())} ${fx(b.duration_s)}s</div>`;
    }).join('')}</div>` : '';

    html += `<h2>${esc(t('h_storyboard'))}</h2>${barHtml}<div class="board">${beats.map(b => `<div>
      <div><span class="mono">${esc(b.time_range)}</span><p class="dim">${esc(human(b.narrative_role))}</p></div>
      <div>
        <p>${b.spoken_script ? `“${esc(b.spoken_script)}”` : ''}</p>
        <p class="mono dim">${esc(b.on_screen_text)}</p>
        <details class="fold">
          <summary>${esc(t('beat_details'))}</summary>
          <p class="dim" style="margin-top:6px">${esc(b.visual_action)}</p>
          <p class="mute">${[b.editing_note, b.audio_and_sfx].filter(Boolean).map(esc).join(' · ')}</p>
        </details>
      </div>
      <div class="dim"><p>${esc(human(b.shot_scale))}</p><p class="mute">${esc(human(b.camera_move))}</p><p>${dots(b.color_tokens)}</p></div>
    </div>`).join('')}</div>
    <details class="fold" style="margin-top:24px">
      <summary>${esc(t('h_platform_notes'))}</summary>
      <dl style="margin-top:8px">${Object.entries(bp.platform_adaptations || {}).map(([k, v]) => `<dt>${esc(human(k))}</dt><dd>${esc(loose(v))}</dd>`).join('')}</dl>
    </details>
    <h2>${esc(t('h_markdown'))}</h2>
    <div class="layers">${[['formula', 'formula.md'], ['blueprint', 'promo-blueprint.md']].map(([k, l]) => `<button data-md="${k}" aria-pressed="${S.md === k}">${l}</button>`).join('')}
      <span class="raw" ${S.md ? '' : 'hidden'}><button class="link" data-act="copy-md">${esc(t('copy'))}</button></span></div>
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
document.addEventListener('mouseover', e => {
  const dot = e.target.closest('.dot-pt');
  if (dot) {
    const item = RADAR_BY_ID[dot.dataset.jump];
    if (item) {
      renderRadarCard(item);
      if ($('#radar-tip')) $('#radar-tip').textContent = `${item.platform.toUpperCase()} · ${fx(item.metrics?.outlier_ratio)}× · ${compact(item.views)} — ${item.title}`;
    }
    return;
  }
  const bar = e.target.closest('.shot-bar');
  if (bar && $('#rhythm-tip')) {
    $('#rhythm-tip').textContent = bar.dataset.rtip || '';
  }
});

document.addEventListener('click', e => {
  const dot = e.target.closest('.dot-pt');
  if (dot) {
    const item = RADAR_BY_ID[dot.dataset.jump];
    if (item) renderRadarCard(item);
    const targetEl = $(`[data-item-id="${CSS.escape(dot.dataset.jump)}"]`);
    if (targetEl) {
      targetEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
      targetEl.classList.add('flash');
      setTimeout(() => targetEl.classList.remove('flash'), 1200);
    }
    return;
  }
  const bar = e.target.closest('.shot-bar');
  if (bar) { step(+bar.dataset.shotBar); return; }

  const hookCard = e.target.closest('.hook[data-hook-idx]');
  if (hookCard && !e.target.closest('summary, details, button, a')) {
    S.activeHook = +hookCard.dataset.hookIdx;
    renderBlueprint();
    return;
  }

  const b = e.target.closest('button');
  if (!b) return;
  if (b.id === 'lang-toggle') { setLang(LANG === 'ko' ? 'en' : 'ko'); return; }
  const d = b.dataset;
  if (d.tab) tab(d.tab);
  else if (d.rmode) setRmode(d.rmode);
  else if (d.vmode) {
    S.viewMode = d.vmode;
    $$('[data-vmode]').forEach(x => x.setAttribute('aria-pressed', x === b));
    renderTable();
  } else if (d.pmode) {
    S.playerMode = d.pmode;
    renderDissection();
  } else if (d.tsrc !== undefined) { S.tsource = d.tsrc; renderTrends(); }
  else if (d.filter) {
    S.filter = d.filter;
    $$('[data-filter]').forEach(x => x.setAttribute('aria-pressed', x === b));
    renderTable();
  } else if (d.dissect) {
    tab('dissect');
    if ($('#dissect-form button').disabled) toast(t('dis_running'));
    else dissect(d.dissect);
  } else if (d.copy) copy(d.copy);
  else if (d.shot) step(+d.shot);
  else if (d.overlay) {
    S.overlay[d.overlay] = !S.overlay[d.overlay];
    b.setAttribute('aria-pressed', S.overlay[d.overlay]);
    drawOverlay();
    updateHud();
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
  else if (d.act === 'use') { S.picked.add(S.dis.slug); renderChips(); tab('blueprint'); }
  else if (d.act === 'play-sim') playSim();
  else if (d.act === 'copy-hooks') copy(hooksMarkdown());
  else if (d.act === 'copy-md') copy(S.mdText);
});

document.addEventListener('keydown', e => {
  if ($('#view-dissect').hidden || !S.dis || e.metaKey || e.ctrlKey || e.altKey || e.target.closest('input, select, textarea')) return;
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault();
    step(S.shot + (e.key === 'ArrowRight' ? 1 : -1));
  } else if (e.key === ' ') {
    const vid = $('#xray-video');
    if (vid) { e.preventDefault(); vid.paused ? vid.play() : vid.pause(); }
  }
});

async function load(view, url, apply) {
  try { apply(await api(url)); say(view); }
  catch (e) { say(view, e.message, true); }
}
const loadRun = id => load('research', `/api/research/${enc(id)}`, setRun);
const loadTrend = id => load('trend', `/api/trends/${enc(id)}`, setTrend);
const loadDis = slug => load('dissect', `/api/dissections/${enc(slug)}`, setDissection);
const loadBp = id => load('bp', `/api/blueprints/${enc(id)}`, setBlueprint);

document.addEventListener('change', e => {
  const target = e.target;
  if (target.id === 'platform') { S.platform = target.value; renderTable(); }
  else if (target.id === 'run-select' && target.value) loadRun(target.value);
  else if (target.id === 'trend-select' && target.value) loadTrend(target.value);
  else if (target.id === 'dis-select' && target.value) loadDis(target.value);
  else if (target.id === 'bp-select' && target.value) loadBp(target.value);
});

$('#research-form').addEventListener('submit', e => {
  e.preventDefault();
  const form = e.target;
  if (e.submitter?.value === 'auto') {
    runAutoPakuri(form);
    return;
  }
  busy('research', t('busy_research'), $$('button', form), async () => {
    setRun(await api('/api/research', { json: buildBrief(form) }));
    await refreshWorkspace();
  });
});

$('#trend-form').addEventListener('submit', e => {
  e.preventDefault();
  const f = new FormData(e.target);
  const prod = $('#research-form').elements.product_name.value.trim() || null;
  const summ = $('#research-form').elements.product_summary.value.trim() || null;
  busy('trend', t('busy_trends'), [$('.primary', e.target)], async () => {
    setTrend(await api('/api/trends', { json: { region: f.get('region'), niche: f.get('niche').trim(), product_name: prod, product_summary: summ } }));
    await refreshWorkspace();
  });
});

$('#batch-form').addEventListener('submit', e => {
  e.preventDefault();
  const raw = new FormData(e.target).get('sources');
  const urls = raw.split(/[\s,]+/).map(u => u.trim()).filter(u => /^https?:\/\//i.test(u));
  if (!urls.length) return;
  busy('dissect', t('busy_batch', urls.length), [$('button', e.target), $('#dissect-form button')], async () => {
    const res = await api('/api/dissect/batch', { json: { sources: urls, skip_vlm: $('#skip-vlm').checked } });
    if (arr(res.succeeded).length) setDissection(res.succeeded[res.succeeded.length - 1]);
    await refreshWorkspace();
    toast(`${arr(res.succeeded).length} OK / ${arr(res.failed).length} failed`);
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
  busy('dissect', t('busy_upload', file.name), [$('#dissect-form button'), input], async () => {
    setDissection(await api('/api/dissect/upload', { method: 'POST', body }));
    await refreshWorkspace();
  }).finally(() => input.value = '');
});

$('#bp-form').addEventListener('submit', e => {
  e.preventDefault();
  const form = e.target, hooksOnly = e.submitter?.value === 'hooks';
  const f = new FormData(form);
  const runId = f.get('research_run_id') || null;
  busy('bp', hooksOnly ? t('busy_hooks') : t('busy_bp'), $$('.actions button', form), async () => {
    const body = {
      product_name: f.get('product_name').trim(),
      product_summary: f.get('product_summary').trim(),
      research_run_id: runId,
      dissection_slugs: [...S.picked].filter(s => S.ws.dissections.some(d => idOf(d) === s)),
    };
    if (runId) {
      const brief = (S.run?.run_id === runId ? S.run : await api(`/api/research/${enc(runId)}`)).brief || {};
      if (brief.target_audience) body.target_audience = brief.target_audience;
      if (brief.promo_goal) body.promo_goal = brief.promo_goal;
      if (brief.tone_and_aesthetic) body.tone = brief.tone_and_aesthetic;
    }
    if (hooksOnly) {
      S.hooks = arr((await api('/api/hooks', { json: { ...body, count: 6 } })).hook_variants);
      S.activeHook = 0;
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
  applyStaticI18n();
  const hash = location.hash.slice(1);
  if (['dissect', 'blueprint'].includes(hash)) tab(hash);
  renderResearch();
  renderTrends();
  renderDissection();
  renderBlueprint();

  api('/api/health').then(h => {
    const el = $('#status');
    el.classList.add('ok');
    $('span', el).textContent = h.llm_configured ? h.llm_model : t('no_llm');
    const sp = $('#sandbox-pill');
    if (sp) sp.textContent = h.sandbox_active === 'docker' ? 'sandbox: docker' : 'sandbox: local';
    el.title = [
      ...Object.entries(h.adapters || {}).map(([k, v]) => `${k}: ${v}`),
      `vlm: ${h.vlm_model}`,
      `sandbox: ${h.sandbox_active} (docker ${h.sandbox_docker_ready ? 'ready' : 'not built'})`,
      `rea video: ${h.rea_video_installed ? 'installed' : 'missing'}`,
      `v${h.version} · ${h.workspace}`,
    ].join('\n');
  }).catch(() => $('#status span').textContent = t('offline'));

  loadSchema();
  try { await refreshWorkspace(); }
  catch (e) { return say('research', e.message, true); }

  const { research, trends, dissections, blueprints } = S.ws;
  if (research[0]) await loadRun(idOf(research[0]));
  if (trends && trends[0]) await loadTrend(idOf(trends[0]));
  if (dissections[0]) await loadDis(idOf(dissections[0]));
  if (blueprints[0]) await loadBp(idOf(blueprints[0]));
})();
