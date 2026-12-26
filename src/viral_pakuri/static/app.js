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
    nav_research: 'Discover', nav_trends: 'Trends', nav_dissect: 'Dissect', nav_board: 'Remix Board', nav_blueprint: 'Blueprint',
    lib_runs: 'Research Runs', lib_dissections: 'Dissected Films', lib_blueprints: 'Blueprints',
    h_research: 'Discover Outliers', sub_research: 'Find low-follower breakout videos and high-lift creative formats across YouTube, Reddit, X, and TikTok.',
    h_trends: 'Live Trend Radar', sub_trends: 'Real-time momentum across YouTube Shorts (7d), TikTok Trending, Google Trends, and Hacker News.',
    h_dissect: 'X-Ray Dissector', sub_dissect: 'Shot-by-shot camera motion, person framing, color palette, 0–3s hook forensics, and official VIDEO.md.',
    h_blueprint: 'Pakuri Blueprint', sub_blueprint: 'Turn measured outlier grammar into shootable 0–3s hooks, 9:16 timing previews, and shot-by-shot storyboards.',
    f_audience: 'Target audience', f_goal: 'Promo goal', f_tone: 'Visual tone', f_keywords: 'Keywords',
    f_refs: 'Reference URLs', f_platforms: 'Platforms', f_format: 'Format', f_window: 'Window', f_rounds: 'Rounds',
    ph_name: 'Product', ph_promoting: "Describe what you're promoting and who it's for…",
    ph_audience: 'indie founders, creators', ph_goal: 'awareness and signups', ph_tone: 'sharp, authentic',
    ph_keywords: 'comma separated', ph_refs: 'optional seed URLs',
    ph_url: 'Paste any YouTube, Shorts, TikTok, Reels, X, or Reddit video URL…',
    ph_summary: 'One-line product value proposition…',
    ph_niche: 'Optional niche (e.g. AI, SaaS, beauty) or leave blank for global trends…',
    ph_batch: 'Paste multiple URLs (one per line) to dissect inside the isolated Docker sandbox…',
    btn_research: 'Search', btn_auto: 'Auto Pakuri', btn_trends: 'Scan live trends',
    btn_dissect: 'Dissect', btn_blueprint: 'Build blueprint', btn_hooks_only: 'Hooks only', btn_batch: 'Dissect all URLs',
    lbl_options: 'Filters & targeting', lbl_upload: 'Upload MP4', lbl_cv_only: 'CV only (skip VLM)', lbl_batch: 'Batch URLs',
    saved_trends: 'Saved scans', none: 'No research run', def: 'Default',
    no_dis_chips: 'No dissected films yet — dissect a video first to inherit its pacing and palette.',
    empty_research: 'Describe your product above and hit Search to discover breakout outliers.',
    empty_trends: 'Scan live YouTube Shorts, TikTok, Google Trends, and Hacker News.',
    empty_filter: 'Nothing matches this filter.',
    empty_dissect: 'Paste a video URL or upload an MP4 to open the live X-Ray Dissector.',
    empty_bp: 'Select dissected references above and build a shootable promotion blueprint.',
    lbl_read: 'Read', lbl_pains: 'Pains', lbl_angles: 'Angles', lbl_note: 'note',
    research_details: n => `Research thesis & ${n} executed queries`,
    chart_radar: 'Outlier Radar · Views (log) vs. Channel Lift (×)',
    lg_outlier: 'Outlier', lg_top: 'Top', lg_base: 'Baseline',
    chart_tip_default: 'Hover any dot for live preview card · click to highlight',
    barcode_title: 'Color Barcode Timeline · click or scrub to sync video & X-Ray HUD',
    chart_rhythm: 'Shot Pacing & Brightness / Motion Curve',
    lg_dur: 'Shot bar', lg_luma: 'Brightness', lg_motion: 'Motion',
    chart_rhythm_tip: 'Click any bar to seek video',
    flt_all: 'All', flt_outliers: 'Outliers', flt_top: 'Top Performers', all_platforms: 'All platforms', all_sources: 'All sources',
    view_table: 'List', view_wall: 'Gallery',
    th_title: 'Content', th_views: 'Views', th_outlier: 'Lift', th_modz: 'Mod-Z', th_fit: 'Fit', th_signal: 'Signal',
    act_dissect: 'Dissect →',
    shots_unit: n => `${n} shots`,
    ov_thirds: 'Thirds', ov_subject: 'Subject', ov_safe: 'Safe zone', ov_hud: 'HUD',
    btn_play: '▶ Play', btn_pause: '❚❚ Pause', mode_video: 'Video', mode_frame: 'Frame',
    sub_hook: 'Hook 0–3s', sub_grammar: 'Grammar & Pakuri', sub_videomd: 'VIDEO.md',
    k_timecode: 'Timecode', k_role: 'Role', k_seen: 'Seen', k_scale: 'Shot scale', k_person: 'Person',
    k_thirds: 'Thirds', k_camera: 'Camera', k_light: 'Lighting', k_palette: 'Palette', k_line: 'Line',
    people_faces: (p, f) => `${p} people · ${f} faces`,
    k_archetype: 'Archetype', k_scroll: 'Scroll stop', k_vis03: 'Visual 0–3s', k_aud03: 'Audio 0–3s', k_delta: 'Delta', k_cuts: 'Cuts',
    first_at: (c, t) => `${c} cuts · first at ${t}s`,
    hook_details: '0–3s text breakdown', grammar_notes: n => `Visual grammar notes (${n})`,
    h_constants: 'Constants (Keep)', h_variables: 'Variables (Swap)', use_in_bp: 'Send to Blueprint →',
    none_recorded: 'None recorded.', loading: 'Loading…',
    first_cut: t => `first cut ${t}s`, avg_shot: t => `avg shot ${t}s`, captions: z => `captions ${z}`,
    formula_constants: 'Formula constants', h_hooks: '0–3s Hook Deck', copy_md: 'Copy Markdown', copy: 'Copy', copied: 'Copied',
    shooting_details: 'Shooting specs', beat_details: 'Visual & edit notes',
    sim_title: 'Side-by-Side 9:16 Pakuri Preview', sim_play: '▶ Play 0–3s timing', sim_orig: 'ORIGINAL', sim_yours: 'YOUR PAKURI',
    h_storyboard: 'Storyboard', h_platform_notes: 'Platform cut notes', h_markdown: 'Export Markdown',
    sp_visual: 'Visual', sp_framing: 'Framing', sp_camera: 'Camera', sp_color: 'Color', sp_audio: 'Audio', sp_trigger: 'Trigger',
    busy_research: 'Searching platforms', busy_trends: 'Scanning live trends', busy_dissect: 'Dissecting video', busy_upload: f => `Uploading ${f}`,
    busy_batch: n => `Dissecting ${n} URLs`, busy_hooks: 'Generating hooks', busy_bp: 'Synthesizing blueprint',
    dis_running: 'A dissection is already running', no_llm: 'no LLM', offline: 'offline',
    st_research: '1. 4-Platform Research', st_dissect: '2. Docker Dissect', st_blueprint: '3. Neon Blueprint',
    sb_none: 'Empty', h_board: 'Remix Board', sub_board: 'Toggle outlier films and pinned pain threads to remix palette, cut rhythm, and hook DNA into your blueprint.', btn_add_note: '+ Quick Note', btn_board_synth: 'Synthesize Connected', ph_note: 'Add a creative insight, hook quote, or competitor URL to this board…', btn_pin: 'Pin', btn_pinned: 'Pinned ✓', col_sources: '1. Project Sources (click to connect)', col_dna: '2. Live Merged Pakuri DNA', col_output: '3. Active Promo Output', dna_pal: 'Color & Look DNA', dna_pace: 'Cut Rhythm & Framing DNA', dna_hooks: 'Hook & Pain DNA', out_kicker: 'PROJECT BLUEPRINT', open_sim: 'Open 9:16 Simulator →', compare_head: 'Connected Reference Comparison', pinned_toast: 'Pinned to Remix Board', ph_proj_name: 'Project / campaign name…', ph_proj_sum: 'One-line summary (optional)', btn_create_proj: 'Create', btn_cancel: 'Cancel', proj_created: 'Project created',
  },
  ko: {
    nav_research: '이상치 탐색', nav_trends: '트렌드', nav_dissect: '영상 해부', nav_board: '리믹스 보드', nav_blueprint: '블루프린트',
    lib_runs: '리서치 기록', lib_dissections: '해부된 영상', lib_blueprints: '블루프린트',
    h_research: '바이럴 이상치 탐색', sub_research: 'YouTube · Reddit · X · TikTok에서 저팔로워 폭주 영상과 검증된 연출 포맷을 발굴합니다.',
    h_trends: '실시간 트렌드 레이더', sub_trends: '유튜브 쇼츠(7일) · 틱톡 트렌딩 · 구글 트렌드 · Hacker News 급상승 피드를 한 번에 스캔합니다.',
    h_dissect: 'X-Ray 영상 해부기', sub_dissect: '실제 영상 재생과 동기화된 카메라 무브, 인물 배치, 색감 팔레트, 0–3초 훅, 공식 VIDEO.md 추출.',
    h_blueprint: '파쿠리 블루프린트', sub_blueprint: '계측된 이상치 문법을 0–3초 촬영용 훅, 9:16 타이밍 프리뷰, 샷별 스토리보드로 변환합니다.',
    f_audience: '타겟 오디언스', f_goal: '홍보 목표', f_tone: '시각 톤', f_keywords: '시드 키워드',
    f_refs: '참고 URL', f_platforms: '플랫폼', f_format: '포맷', f_window: '기간', f_rounds: '탐색 라운드',
    ph_name: '제품명', ph_promoting: '무엇을 홍보하고 누구의 어떤 문제를 해결하는지 한 줄로…',
    ph_audience: '인디 파운더, 크리에이터', ph_goal: '바이럴 인지도 및 가입', ph_tone: '날카롭고 진정성 있는 컷',
    ph_keywords: '쉼표로 구분', ph_refs: '참고 영상 URL (선택)',
    ph_url: 'YouTube · Shorts · TikTok · Reels · X · Reddit 영상 URL 붙여넣기…',
    ph_summary: '한 줄 핵심 가치…',
    ph_niche: '분야/주제 (예: AI, SaaS, 뷰티) 또는 비워두고 전체 유행 스캔…',
    ph_batch: '영상 URL 여러 개를 줄바꿈으로 붙여넣으면 격리 Docker에서 순차 해부합니다…',
    btn_research: '탐색', btn_auto: '원클릭 파쿠리', btn_trends: '실시간 스캔',
    btn_dissect: '해부하기', btn_blueprint: '블루프린트 생성', btn_hooks_only: '훅만 생성', btn_batch: '전체 URL 해부',
    lbl_options: '필터 · 상세 설정', lbl_upload: 'MP4 업로드', lbl_cv_only: 'CV 계측만 (VLM 생략)', lbl_batch: '다중 URL 배치',
    saved_trends: '저장된 스캔', none: '리서치 미연결', def: '기본값',
    no_dis_chips: '해부된 영상이 없습니다. 먼저 영상을 해부하면 리듬과 색감을 자동으로 가져옵니다.',
    empty_research: '위 커맨드바에 제품을 적고 탐색을 누르면 이상치 레퍼런스를 찾아줍니다.',
    empty_trends: '유튜브 쇼츠·틱톡·구글 트렌드·HN에서 지금 뜨는 유행을 스캔하세요.',
    empty_filter: '조건에 맞는 항목이 없습니다.',
    empty_dissect: 'URL을 붙여넣거나 MP4를 올려 라이브 X-Ray 영상 해부를 시작하세요.',
    empty_bp: '해부된 레퍼런스를 고르고 바로 촬영할 수 있는 훅과 스토리보드를 만드세요.',
    lbl_read: '요약', lbl_pains: '페인포인트', lbl_angles: '연출 각도', lbl_note: '참고',
    research_details: n => `리서치 분해 · 실행 쿼리 ${n}개 펼치기`,
    chart_radar: '이상치 레이더 · 조회수(log) 대비 채널 중앙값 배수(×)',
    lg_outlier: '이상치', lg_top: '상위권', lg_base: '일반',
    chart_tip_default: '점에 마우스를 올리면 썸네일 카드가 뜹니다 · 클릭 시 아래로 이동',
    barcode_title: '컬러 바코드 타임라인 · 클릭/드래그하면 영상과 X-Ray HUD가 실시간 동기화됩니다',
    chart_rhythm: '샷 리듬 · 밝기/모션 곡선',
    lg_dur: '샷 막대', lg_luma: '밝기', lg_motion: '모션',
    chart_rhythm_tip: '막대를 클릭하면 해당 샷으로 이동합니다',
    flt_all: '전체', flt_outliers: '이상치', flt_top: '상위권', all_platforms: '전체 플랫폼', all_sources: '전체 소스',
    view_table: '리스트', view_wall: '갤러리',
    th_title: '콘텐츠', th_views: '조회수', th_outlier: '배수', th_modz: 'Mod-Z', th_fit: '적합도', th_signal: '지표',
    act_dissect: '해부 →',
    shots_unit: n => `${n}샷`,
    ov_thirds: '삼분할', ov_subject: '인물 박스', ov_safe: '자막 영역', ov_hud: 'HUD',
    btn_play: '▶ 재생', btn_pause: '❚❚ 정지', mode_video: '영상', mode_frame: '프레임',
    sub_hook: '0–3초 훅', sub_grammar: '연출 문법 & 파쿠리', sub_videomd: 'VIDEO.md',
    k_timecode: '타임코드', k_role: '역할', k_seen: '화면 요약', k_scale: '샷 스케일', k_person: '인물 배치',
    k_thirds: '삼분할', k_camera: '카메라', k_light: '조명/색온도', k_palette: '색감', k_line: '대사',
    people_faces: (p, f) => `인물 ${p} · 얼굴 ${f}`,
    k_archetype: '훅 유형', k_scroll: '스크롤 정지', k_vis03: '0–3초 화면', k_aud03: '0–3초 대사', k_delta: '시청각 델타', k_cuts: '컷 수',
    first_at: (c, t) => `${c}컷 · 첫 컷 ${t}s`,
    hook_details: '0–3초 세부 텍스트 펼치기', grammar_notes: n => `시각 문법 메모 (${n}건)`,
    h_constants: '복사할 상수', h_variables: '내 제품으로 바꿀 변수', use_in_bp: '블루프린트에 적용 →',
    none_recorded: '기록 없음.', loading: '불러오는 중…',
    first_cut: t => `첫 컷 ${t}s`, avg_shot: t => `평균 샷 ${t}s`, captions: z => `자막 ${z}`,
    formula_constants: '공통 공식 상수 펼치기', h_hooks: '0–3초 촬영용 훅 덱', copy_md: '마크다운 복사', copy: '복사', copied: '복사됨',
    shooting_details: '촬영·구도·색감 스펙', beat_details: '화면·편집 메모',
    sim_title: '원본 vs 내 파쿠리 · 9:16 프리뷰', sim_play: '▶ 0–3초 타이밍 재생', sim_orig: '원본 이상치', sim_yours: '내 파쿠리',
    h_storyboard: '샷별 스토리보드', h_platform_notes: '플랫폼별 컷 가이드 펼치기', h_markdown: '마크다운 내보내기',
    sp_visual: '화면 연출', sp_framing: '인물·구도', sp_camera: '카메라', sp_color: '색감·조명', sp_audio: '오디오', sp_trigger: '심리 트리거',
    busy_research: '플랫폼 탐색 중', busy_trends: '실시간 트렌드 스캔 중', busy_dissect: '영상 해부 중', busy_upload: f => `${f} 업로드 중`,
    busy_batch: n => `URL ${n}개 격리 해부 중`, busy_hooks: '훅 변형 생성 중', busy_bp: '블루프린트 합성 중',
    dis_running: '이미 해부가 진행 중입니다', no_llm: 'LLM 미설정', offline: '오프라인',
    st_research: '1. 4플랫폼 딥리서치', st_dissect: '2. Docker 격리 해부', st_blueprint: '3. Neon 블루프린트',
    sb_none: '없음', h_board: '리믹스 보드', sub_board: '이상치 영상과 핀한 레딧/X 스레드를 켜고 끄면 색감·컷 리듬·훅 DNA가 실시간 재조합되어 블루프린트로 연결됩니다.', btn_add_note: '+ 메모 핀', btn_board_synth: '연결된 노드로 합성', ph_note: '아이디어, 후킹 문구, 참고 URL을 보드에 핀하세요…', btn_pin: '핀', btn_pinned: '핀됨 ✓', col_sources: '1. 프로젝트 소스 (클릭해 연결 ON/OFF)', col_dna: '2. 실시간 합성 파쿠리 DNA', col_output: '3. 최종 프로모션 출력', dna_pal: '색감 · 조명 DNA', dna_pace: '컷 리듬 · 구도 DNA', dna_hooks: '훅 · 오디언스 페인 DNA', out_kicker: '프로젝트 블루프린트', open_sim: '9:16 시뮬레이터 열기 →', compare_head: '연결된 레퍼런스 나란히 비교', pinned_toast: '리믹스 보드에 핀했습니다', ph_proj_name: '새 프로젝트 / 캠페인명…', ph_proj_sum: '한 줄 요약 (선택)', btn_create_proj: '생성', btn_cancel: '취소', proj_created: '프로젝트 생성됨',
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
  syncLibrary();
  renderResearch();
  renderTrends();
  renderDissection();
  renderBoard();
  renderBlueprint();
}

const S = {
  projectId: localStorage.getItem('vp_project') || 'default', project: null, projects: [],
  run: null, trend: null, tsource: '', filter: 'all', platform: '', viewMode: 'wall',
  dis: null, shot: 0, playerMode: 'video', overlay: { thirds: true, subject: true, safe: true, hud: true }, sub: 'hook', layer: 'VIDEO.md',
  bp: null, hooks: [], activeHook: 0, md: null, mdText: '', picked: new Set(),
  board: { connected_runs: [], connected_dissections: [], pins: [] }, disCache: {},
  ws: { research: [], trends: [], dissections: [], blueprints: [] },
};

/* ---------- helpers ---------- */
async function api(path, opts = {}) {
  if (opts.json) {
    opts = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(opts.json) };
  }
  if (path.startsWith('/api/') && !path.startsWith('/api/health') && !path.startsWith('/api/projects') && !path.includes('project_id=')) {
    path += (path.includes('?') ? '&' : '?') + `project_id=${enc(S.projectId)}`;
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
  try { await task(); say(view); }
  catch (e) { say(view, e.message, true); }
  finally { clearInterval(timer); controls.forEach(c => { if (c) c.disabled = false; }); }
}

let toastTimer;
function toast(text) {
  const el = $('#toast');
  el.textContent = text;
  el.classList.add('on');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('on'), 1500);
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
  $$('.sb-nav [data-tab]').forEach(b => b.dataset.tab === name ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
  ['research', 'trends', 'dissect', 'board', 'blueprint'].forEach(v => {
    const sec = $(`#view-${v}`);
    if (sec) sec.hidden = v !== name;
  });
  history.replaceState(null, '', `#${name}`);
  scrollTo(0, 0);
  if (name === 'board') { renderBoard(); requestAnimationFrame(drawBoardWires); }
}

/* ---------- workspace & sidebar library ---------- */
const idOf = x => typeof x === 'string' ? x : x.run_id || x.radar_id || x.blueprint_id || x.slug || x.id;
const nameOf = x => typeof x === 'string' ? x : x.title || x.product_name || x.brief?.product_name || (x.region ? `${x.region}${x.niche ? ' · ' + x.niche : ''}` : idOf(x));
const stamp = x => String(x?.created_at || x?.updated_at || '');
const newest = list => [...arr(list)].sort((a, b) => stamp(b).localeCompare(stamp(a)));

async function refreshWorkspace() {
  const ws = await api('/api/workspace');
  S.project = ws.project || null;
  S.projects = arr(ws.projects);
  if (S.project?.project_id) {
    S.projectId = S.project.project_id;
    localStorage.setItem('vp_project', S.projectId);
  }
  if (ws.board) S.board = ws.board;
  for (const k of Object.keys(S.ws)) S.ws[k] = newest(ws[k]);
  syncLibrary();
}

async function switchProject(pid) {
  S.projectId = pid || 'default';
  localStorage.setItem('vp_project', S.projectId);
  S.run = null; S.trend = null; S.dis = null; S.bp = null; S.hooks = []; S.picked = new Set(); S.md = null; S.disCache = {};
  await refreshWorkspace();
  // Prefill project defaults into forms when project has no runs yet
  if (S.project) {
    const rf = $('#research-form'), bf = $('#bp-form');
    rf.elements.product_name.value = S.project.product_name || '';
    rf.elements.product_summary.value = S.project.product_summary || '';
    bf.elements.product_name.value = S.project.product_name || '';
    bf.elements.product_summary.value = S.project.product_summary || '';
  }
  renderResearch(); renderTrends(); renderDissection(); renderBlueprint();
  const { research, trends, dissections, blueprints } = S.ws;
  if (research[0]) await loadRun(idOf(research[0]));
  if (trends && trends[0]) await loadTrend(idOf(trends[0]));
  const preferredDis = dissections.find(d => d.slug === 'sandbox-e2e-short') || dissections[0];
  if (preferredDis) await loadDis(preferredDis.slug);
  if (blueprints[0]) await loadBp(idOf(blueprints[0]));
}

function syncLibrary() {
  const ps = $('#project-select');
  if (ps && S.projects.length) {
    ps.innerHTML = S.projects.map(p => `<option value="${esc(p.project_id)}">${esc(p.name)} (${p.counts?.dissections ?? 0})</option>`).join('');
    ps.value = S.projectId;
  }
  // Sidebar clickable library (zero ugly dropdowns!)
  $('#sb-runs').innerHTML = S.ws.research.length
    ? S.ws.research.slice(0, 6).map(r => `<button class="sb-item ${S.run?.run_id === r.run_id ? 'active' : ''}" data-open-run="${esc(r.run_id)}" title="${esc(r.run_id)}"><span>${esc(r.product_name || r.run_id)} (${r.outliers})</span></button>`).join('')
    : `<div class="sb-empty">${esc(t('sb_none'))}</div>`;

  $('#sb-dissections').innerHTML = S.ws.dissections.length
    ? S.ws.dissections.slice(0, 8).map(d => {
        const kf = `/api/dissections/${enc(d.slug)}/artifact/frames/shot_01.jpg?project_id=${enc(S.projectId)}`;
        return `<button class="sb-item ${S.dis?.slug === d.slug ? 'active' : ''}" data-open-dis="${esc(d.slug)}" title="${esc(d.title || d.slug)}"><img src="${kf}" alt="" loading="lazy" onerror="this.remove()"><span>${esc(d.title || d.slug)}</span></button>`;
      }).join('')
    : `<div class="sb-empty">${esc(t('sb_none'))}</div>`;

  $('#sb-blueprints').innerHTML = S.ws.blueprints.length
    ? S.ws.blueprints.slice(0, 6).map(b => `<button class="sb-item ${S.bp?.blueprint_id === b.blueprint_id ? 'active' : ''}" data-open-bp="${esc(b.blueprint_id)}"><span>${esc(b.product_name || b.blueprint_id)}</span></button>`).join('')
    : `<div class="sb-empty">${esc(t('sb_none'))}</div>`;

  // Trend selector & Blueprint run selector
  const trSel = $('#trend-select');
  if (trSel) {
    trSel.innerHTML = `<option value="">${esc(t('saved_trends'))}</option>` + S.ws.trends.map(x => `<option value="${esc(x.radar_id)}">${esc(nameOf(x))} (${x.signal_count})</option>`).join('');
    trSel.value = S.trend?.radar_id || '';
  }
  const runSel = $('#bp-form').elements.research_run_id;
  if (runSel) {
    const prev = runSel.value || S.run?.run_id || '';
    runSel.innerHTML = `<option value="">${esc(t('none'))}</option>` + S.ws.research.map(r => `<option value="${esc(r.run_id)}">${esc(r.product_name || r.run_id)}</option>`).join('');
    runSel.value = prev;
  }
  renderChips();
}

function renderChips() {
  $('#chips').innerHTML = S.ws.dissections.length
    ? S.ws.dissections.map(d => {
        const slug = d.slug;
        const kf = `/api/dissections/${enc(slug)}/artifact/frames/shot_01.jpg?project_id=${enc(S.projectId)}`;
        return `<button type="button" data-chip="${esc(slug)}" aria-pressed="${S.picked.has(slug)}" title="${esc(d.title || slug)}"><img src="${kf}" alt="" loading="lazy" onerror="this.remove()"><span>${esc(d.title || slug)}</span></button>`;
      }).join('')
    : `<span class="mute">${esc(t('no_dis_chips'))}</span>`;
}

/* ---------- schema ---------- */
const OPT = {
  tone: ['tone_and_aesthetic', 'tone'],
  keywords: ['keywords'],
  refs: ['reference_urls'],
  platforms: ['platforms'],
  format: ['content_format'],
  window: ['upload_window'],
  rounds: ['deep_rounds'],
};
let spec = {};

async function loadSchema() {
  try {
    const all = (await api('/openapi.json')).components.schemas;
    spec = { all, props: (all.ResearchBrief || all['ResearchBrief-Input']).properties };
  } catch { spec = {}; }
  const fallback = { format: ['all', 'shorts', 'longform', 'video', 'post'], window: ['week', 'month', 'year', 'all'] };
  for (const key of ['format', 'window']) {
    $(`[name=${key}]`).innerHTML = `<option value="">${esc(t('def'))}</option>` + fallback[key].map(v => `<option value="${esc(v)}">${esc(human(v))}</option>`).join('');
  }
}

function buildBrief(form) {
  const f = new FormData(form);
  const body = {};
  for (const k of ['product_name', 'product_summary', 'target_audience', 'promo_goal']) {
    const v = (f.get(k) || '').trim();
    if (v) body[k] = v;
  }
  const tone = (f.get('tone') || '').trim();
  if (tone) body.tone_and_aesthetic = tone;
  const kws = (f.get('keywords') || '').split(',').map(s => s.trim()).filter(Boolean);
  if (kws.length) body.keywords = kws;
  const refs = (f.get('refs') || '').split(/[\s,]+/).filter(Boolean);
  if (refs.length) body.reference_urls = refs;
  const plats = f.getAll('platforms');
  if (plats.length) body.platforms = plats;
  if (f.get('format')) body.content_format = f.get('format');
  if (f.get('window')) body.upload_window = f.get('window');
  if (f.get('rounds')) body.deep_rounds = Number(f.get('rounds'));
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
    const resp = await fetch(`/api/pipeline/stream?project_id=${enc(S.projectId)}`, {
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
        let ev = 'message', dataStr = '';
        for (const ln of blk.split('\n')) {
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
            toast('Auto Pakuri ready');
          }
        } else if (ev === 'error') throw new Error(payload.message || 'Pipeline error');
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
  const liftPct = Math.min(100, Math.max(10, Math.log2(Math.max(1, m.outlier_ratio || 1)) * 18));
  card.hidden = false;
  card.innerHTML = `
    <div class="radar-card-img">
      ${src ? `<img referrerpolicy="no-referrer" src="${esc(src)}" alt="">` : ''}
      <span class="radar-lift">${fx(m.outlier_ratio)}×</span>
    </div>
    <div class="radar-card-body">
      <div class="radar-card-title">${esc(item.title)}</div>
      <div class="radar-card-meta"><span>${esc(item.platform)} · ${esc(item.author || '—')}</span><span>${compact(item.views)} views</span></div>
      <div class="lift-bar"><i style="width:${liftPct.toFixed(0)}%"></i></div>
      <div class="radar-card-foot">
        <span class="mono mute">Mod-Z ${fx(m.modified_z_score)} · Fit ${Math.round(item.intent_fit_score || 0)}</span>
        ${item.has_video && /^https?:/i.test(item.url) ? `<button class="act-pill" data-dissect="${esc(item.url)}">${esc(t('act_dissect'))}</button>` : ''}
      </div>
    </div>`;
}

function renderOutlierScatter(items) {
  const pts = arr(items).filter(i => (i.views || 0) > 0 && (i.metrics?.outlier_ratio || 0) > 0);
  if (pts.length < 2) return '';
  RADAR_BY_ID = Object.fromEntries(pts.map(i => [i.id, i]));

  const W = 900, H = 178, PL = 46, PR = 18, PT = 14, PB = 26;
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
    const r = (4.5 + (Math.min(100, Math.max(0, fit)) / 100) * 5).toFixed(1);
    const fill = m.is_statistical_outlier ? '#e11d48' : (m.is_top_performer ? '#4f46e5' : '#94a3b8');
    const op = m.is_statistical_outlier ? '0.88' : '0.55';
    return `<circle class="dot-pt" data-jump="${esc(i.id)}" cx="${x}" cy="${y}" r="${r}" fill="${fill}" opacity="${op}"/>`;
  }).join('');

  return `<div class="chart-card" id="radar-box">
    <div class="chart-head">
      <span>${esc(t('chart_radar'))}</span>
      <div class="chart-legend">
        <span><i style="background:#e11d48"></i>${esc(t('lg_outlier'))}</span>
        <span><i style="background:#4f46e5"></i>${esc(t('lg_top'))}</span>
        <span><i style="background:#94a3b8"></i>${esc(t('lg_base'))}</span>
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
    const c = hex(s.look?.palette?.[0]?.hex) || '#cbd5e1';
    return `<div class="barcode-seg ${idx === S.shot ? 'active' : ''}" data-shot-bar="${idx}" style="width:${w}%;background:${c}" title="#${s.shot_number} · ${fx(s.start_s)}–${fx(s.end_s)}s · ${c}"></div>`;
  }).join('');
  return `<div class="barcode-card">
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
    const c = hex(s.look?.palette?.[0]?.hex) || '#94a3b8';
    const active = idx === S.shot;
    const tip = `#${s.shot_number} (${fx(s.start_s)}–${fx(s.end_s)}s) · ${human(s.camera?.move)} · ${human(s.framing?.shot_scale)}`;
    return `<rect class="shot-bar" data-shot-bar="${idx}" data-rtip="${esc(tip)}" x="${x}" y="${y}" width="${bw}" height="${bh}" rx="2" fill="${c}" stroke="rgba(15,23,42,0.18)" stroke-width="${active ? '1.8' : '0.6'}" opacity="${active ? '1' : '0.75'}"/>`;
  }).join('');

  const curve = arr(d.brightness_curve?.mean);
  let lumaLine = '';
  if (curve.length > 1) {
    const maxL = Math.max(...curve, 255);
    const pts = curve.map((v, i) => `${((i / (curve.length - 1)) * W).toFixed(1)},${(PT + (1 - v / maxL) * innerH).toFixed(1)}`).join(' ');
    lumaLine = `<polyline points="${pts}" fill="none" stroke="#16181d" stroke-width="1.3" opacity="0.7" pointer-events="none"/>`;
  }

  let motionLine = '';
  if (shots.length > 1) {
    const maxM = Math.max(...shots.map(s => s.camera?.motion_energy || 0), 1);
    const mpts = shots.map(s => {
      const mx = (((s.start_s + s.end_s) / 2) / totalDur) * W;
      const my = PT + (1 - (s.camera?.motion_energy || 0) / maxM) * innerH;
      return `${mx.toFixed(1)},${my.toFixed(1)}`;
    }).join(' ');
    motionLine = `<polyline points="${mpts}" fill="none" stroke="#e11d48" stroke-width="1.5" stroke-dasharray="3 2" pointer-events="none"/>`;
  }

  const ticks = [0, 0.25, 0.5, 0.75, 1].map(p => {
    const tx = (p * W).toFixed(1);
    const anchor = p === 0 ? 'start' : p === 1 ? 'end' : 'middle';
    return `<text class="axis-txt" x="${tx}" y="${H - 2}" text-anchor="${anchor}">${fx(p * totalDur)}s</text>`;
  }).join('');

  return `<details style="margin-top:14px"><summary>${esc(t('chart_rhythm'))}</summary>
    <div class="chart-card" style="margin-top:8px">
      <div class="chart-head">
        <span id="rhythm-tip">${esc(t('chart_rhythm_tip'))}</span>
        <div class="chart-legend">
          <span><i style="background:#94a3b8"></i>${esc(t('lg_dur'))}</span>
          <span><i style="background:#16181d"></i>${esc(t('lg_luma'))}</span>
          <span><i style="background:#e11d48"></i>${esc(t('lg_motion'))}</span>
        </div>
      </div>
      <svg class="chart-svg" viewBox="0 0 ${W} ${H}">${bars}${lumaLine}${motionLine}${ticks}</svg>
    </div>
  </details>`;
}

/* ---------- discover view ---------- */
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
  syncLibrary();
  if ($('#bp-form').elements.research_run_id) $('#bp-form').elements.research_run_id.value = run.run_id;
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
  const line = (label, list) => arr(list).length ? `<div class="row"><b>${esc(label)}</b><span>${list.map(esc).join(' · ')}</span></div>` : '';
  const platforms = [...new Set(arr(r.items).map(i => i.platform))];
  out.innerHTML = `
    <div class="thesis-card">
      <p>${esc(p.intent_thesis || r.synthesis_summary)}</p>
      <details style="margin-top:8px">
        <summary>${esc(t('research_details', queries.length))}</summary>
        ${p.intent_thesis && r.synthesis_summary ? `<div class="row"><b>${esc(t('lbl_read'))}</b><span>${esc(r.synthesis_summary)}</span></div>` : ''}
        ${line(t('lbl_pains'), p.audience_pains)}${line(t('lbl_angles'), p.visual_angles)}
        ${queries.map(q => `<div class="row"><b>${esc(q.platform || '')}</b><span class="mono">${esc(q.query || q)} <span class="mute">${q.angle || ''}</span></span></div>`).join('')}
        ${arr(r.adapter_notes).map(n => `<div class="row"><b>${esc(t('lbl_note'))}</b><span>${esc(n)}</span></div>`).join('')}
      </details>
    </div>
    ${renderOutlierScatter(r.items)}
    <div class="filters">
      ${[['all', t('flt_all')], ['outliers', t('flt_outliers')], ['top', t('flt_top')]].map(([k, l]) => `<button class="seg-tab" data-filter="${k}" aria-pressed="${S.filter === k}">${esc(l)}</button>`).join('')}
      <div class="right-tools">
        <select id="platform" class="pill-select" aria-label="Platform"><option value="">${esc(t('all_platforms'))}</option>${platforms.map(x => `<option ${x === S.platform ? 'selected' : ''}>${esc(x)}</option>`).join('')}</select>
        <div class="view-seg">
          <button data-vmode="wall" aria-pressed="${S.viewMode === 'wall'}">${esc(t('view_wall'))}</button>
          <button data-vmode="table" aria-pressed="${S.viewMode === 'table'}">${esc(t('view_table'))}</button>
        </div>
      </div>
    </div>
    <div id="table"></div>`;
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
      const liftPct = Math.min(100, Math.max(8, Math.log2(Math.max(1, m.outlier_ratio || 1)) * 18));
      const fitPct = Math.min(100, Math.max(5, Math.round(i.intent_fit_score || 0)));
      return `<article class="wall-card" data-item-id="${esc(i.id)}">
        <a class="wall-thumb" href="${safeUrl(i.url)}" target="_blank" rel="noopener">
          ${src ? `<img loading="${idx < 12 ? 'eager' : 'lazy'}" decoding="sync" referrerpolicy="no-referrer" src="${esc(src)}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('span'),{className:'thumb-ph',textContent:'${mono}'}))">` : `<span class="thumb-ph">${mono}</span>`}
          <span class="wall-lift ${hot}">${has(m.outlier_ratio) ? fx(m.outlier_ratio) + '×' : mono}</span>
          ${dur ? `<span class="thumb-dur">${dur}</span>` : ''}
        </a>
        <div class="wall-body">
          <a class="wall-title" href="${safeUrl(i.url)}" target="_blank" rel="noopener">${esc(i.title || i.url)}</a>
          <div class="wall-author">${esc(i.author || '—')} · ${compact(i.views)} views</div>
          <div class="wall-metrics">
            <div class="wm-item">
              <div class="wm-top"><span>Lift</span><b>${fx(m.outlier_ratio)}×</b></div>
              <div class="wm-bar"><i style="width:${liftPct.toFixed(0)}%"></i></div>
            </div>
            <div class="wm-item">
              <div class="wm-top"><span>Fit</span><b>${fitPct}</b></div>
              <div class="wm-bar fit"><i style="width:${fitPct}%"></i></div>
            </div>
          </div>
          <div class="wall-foot">
            <span class="plat-tag">${esc(i.platform)}${i.is_short ? ' · short' : ''}</span>
            <div style="display:flex;gap:6px;align-items:center">
              <button class="pin-btn ${isPinnedUrl(i.url) ? 'pinned' : ''}" data-pin-item="${esc(i.id)}">${esc(isPinnedUrl(i.url) ? t('btn_pinned') : t('btn_pin'))}</button>
              ${i.has_video && /^https?:/i.test(i.url) ? `<button class="act-pill" data-dissect="${esc(i.url)}">${esc(t('act_dissect'))}</button>` : ''}
            </div>
          </div>
        </div>
      </article>`;
    }).join('')}</div>`;
    return;
  }

  $('#table').innerHTML = `<div class="table-card"><table>
    <thead><tr><th>${esc(t('th_title'))}</th><th class="num">${esc(t('th_views'))}</th><th class="num">${esc(t('th_outlier'))}</th><th class="num">${esc(t('th_modz'))}</th><th class="num">${esc(t('th_fit'))}</th><th></th></tr></thead>
    <tbody>${rows.map((i, idx) => {
      const m = i.metrics || {}, fit = i.intent_fit_score;
      return `<tr data-item-id="${esc(i.id)}">
        <td><div class="title-cell">${renderThumb(i, idx)}<div class="title-meta"><a href="${safeUrl(i.url)}" target="_blank" rel="noopener">${esc(i.title || i.url)}</a><span class="kicker">${esc(i.platform)} · ${esc(i.author || '—')}${i.is_short ? ' · short' : ''}</span></div></div></td>
        <td class="num mono">${compact(i.views)}</td>
        <td class="num mono"><b>${has(m.outlier_ratio) ? fx(m.outlier_ratio) + '×' : '—'}</b></td>
        <td class="num mono dim">${fx(m.modified_z_score)}</td>
        <td class="num mono dim">${has(fit) ? Math.round(fit) : '—'}</td>
        <td class="num"><div style="display:inline-flex;gap:6px;align-items:center"><button class="pin-btn ${isPinnedUrl(i.url) ? 'pinned' : ''}" data-pin-item="${esc(i.id)}">${esc(isPinnedUrl(i.url) ? t('btn_pinned') : t('btn_pin'))}</button>${i.has_video && /^https?:/i.test(i.url) ? `<button class="act-pill" data-dissect="${esc(i.url)}">${esc(t('act_dissect'))}</button>` : ''}</div></td>
      </tr>`;
    }).join('')}</tbody></table></div>`;
}

/* ---------- trends view ---------- */
function setTrend(tr) {
  S.trend = tr;
  S.tsource = '';
  syncLibrary();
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
      <button class="seg-tab" data-tsrc="" aria-pressed="${!S.tsource}">${esc(t('all_sources'))} (${arr(tr.signals).length})</button>
      ${sources.map(src => `<button class="seg-tab" data-tsrc="${esc(src)}" aria-pressed="${S.tsource === src}">${esc(human(src))} (${tr.source_counts?.[src] ?? 0})</button>`).join('')}
    </div>
    <div class="table-card"><table>
      <thead><tr><th>${esc(t('th_title'))}</th><th class="num">${esc(t('th_signal'))}</th><th></th></tr></thead>
      <tbody>${rows.map((s, idx) => {
        const fakeItem = { platform: s.source.includes('youtube') ? 'youtube' : (s.source.includes('tiktok') ? 'tiktok' : 'x'), id: s.id.replace(/^yts:/, ''), url: s.url, thumbnail_url: s.thumbnail_url, duration_s: s.duration_s };
        return `<tr>
          <td><div class="title-cell">${renderThumb(fakeItem, idx)}<div class="title-meta"><a href="${safeUrl(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a><span class="kicker">${esc(human(s.source))} · ${esc(s.author || s.region)}${s.promo_angle ? ` — ${esc(s.promo_angle)}` : ''}</span></div></div></td>
          <td class="num mono dim">${esc(s.traffic_label || compact(s.views))}</td>
          <td class="num">${s.has_video && /^https?:/i.test(s.url) ? `<button class="act-pill" data-dissect="${esc(s.url)}">${esc(t('act_dissect'))}</button>` : ''}</td>
        </tr>`;
      }).join('')}</tbody>
    </table></div>`;
}

/* ---------- dissect view ---------- */
function artifact(path) {
  if (!path || !S.dis) return '';
  const slug = S.dis.slug;
  let p = String(path).replace(/\\/g, '/');
  const at = p.lastIndexOf(`/${slug}/`);
  if (at >= 0) p = p.slice(at + slug.length + 2);
  else if (p.startsWith(`${slug}/`)) p = p.slice(slug.length + 1);
  else if (p.startsWith('/')) p = p.split('/').slice(-2).join('/');
  return `/api/dissections/${enc(slug)}/artifact/${p.split('/').map(enc).join('/')}?project_id=${enc(S.projectId)}`;
}

const dots = list => `<span class="dots">${arr(list).map(c => {
  const h = hex(c?.hex ?? c);
  return h ? `<i style="background:${h}" title="${h}"></i>` : `<span class="mono">${esc(c?.hex ?? c)}</span>`;
}).join('')}</span>`;

function setDissection(d) {
  S.dis = d;
  S.disCache[d.slug] = d;
  S.shot = 0;
  S.layer = 'VIDEO.md';
  S.picked.add(d.slug);
  syncLibrary();
  renderDissection();
}

function renderDissection() {
  const d = S.dis, out = $('#dissect-out');
  if (!d) {
    out.innerHTML = `<p class="empty">${esc(t('empty_dissect'))}</p>`;
    return;
  }
  const firstKf = d.shots?.[0]?.keyframe_path ? artifact(d.shots[0].keyframe_path) : '';
  const videoSrc = artifact('source.mp4');

  out.innerHTML = `
    <div style="display:flex;align-items:baseline;gap:10px;flex-wrap:wrap">
      <h2 style="margin:0;font-size:19px">${esc(d.title)}</h2>
      <span class="plat-tag">${esc(d.platform)}</span>
    </div>
    <div class="kpi-strip">
      <span class="kpi-chip">${fx(d.duration_s)}s · ${esc(d.aspect)}</span>
      <span class="kpi-chip">${esc(t('shots_unit', d.shot_count))}</span>
      <span class="kpi-chip">${fx(d.cuts_per_minute)} CPM</span>
      <span class="kpi-chip">${d.bpm ? Math.round(d.bpm) : '—'} BPM</span>
      <span class="kpi-chip">${esc(human(d.dominant_lighting))} · ${esc(human(d.dominant_color_temp))}</span>
      <span class="kpi-chip ${d.videomd_valid ? 'ok' : ''}">VIDEO.md ${d.videomd_valid ? '✓' : '✕'}</span>
      ${d.sandbox_used ? `<span class="kpi-chip ok">sandbox:${esc(d.sandbox_used)}</span>` : ''}
    </div>
    <div class="palette-bar">${arr(d.dominant_palette).filter(c => hex(c.hex)).map(c => `<button data-copy="${c.hex}" title="Copy ${c.hex}" aria-label="${c.hex}" style="background:${c.hex};flex-grow:${+c.share || 0}"></button>`).join('')}</div>
    ${renderColorBarcode(d)}
    <div class="stage">
      <div class="cinema-box">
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
          <div class="cinema-seg">
            <button data-pmode="video" aria-pressed="${S.playerMode === 'video'}">${esc(t('mode_video'))}</button>
            <button data-pmode="frame" aria-pressed="${S.playerMode === 'frame'}">${esc(t('mode_frame'))}</button>
          </div>
          <div class="toggles">
            ${[['thirds', t('ov_thirds')], ['subject', t('ov_subject')], ['safe', t('ov_safe')], ['hud', t('ov_hud')]].map(([k, l]) => `<button data-overlay="${k}" aria-pressed="${S.overlay[k]}">${esc(l)}</button>`).join('')}
          </div>
          <span class="mono counter" id="counter"></span>
        </div>
      </div>
      <div class="inspector-card" id="telemetry"></div>
    </div>
    <div class="strip" id="strip">${arr(d.shots).map((s, i) => `<button data-shot="${i}">${s.keyframe_path ? `<img loading="lazy" src="${esc(artifact(s.keyframe_path))}" alt="Shot ${esc(s.shot_number)}">` : '<span class="ph"></span>'}<span class="mono">${fx(s.start_s)}s</span></button>`).join('')}</div>
    <div id="rhythm-wrap">${renderRhythmChart(d)}</div>
    <div class="subtabs">${[['hook', t('sub_hook')], ['grammar', t('sub_grammar')], ['videomd', t('sub_videomd')]].map(([k, l]) => `<button data-sub="${k}" aria-pressed="${S.sub === k}">${esc(l)}</button>`).join('')}</div>
    <div class="sub-card" id="sub"></div>`;

  bindVideoSync();
  renderShot(false);
  renderSub();
}

function bindVideoSync() {
  const vid = $('#xray-video');
  const playBtn = $('#btn-play');
  if (vid) {
    vid.addEventListener('error', () => {
      if (S.playerMode === 'video') { S.playerMode = 'frame'; renderDissection(); }
    });
    vid.addEventListener('loadedmetadata', () => drawOverlay());
    vid.addEventListener('play', () => { if (playBtn) playBtn.textContent = t('btn_pause'); });
    vid.addEventListener('pause', () => { if (playBtn) playBtn.textContent = t('btn_play'); });
    vid.addEventListener('timeupdate', () => syncFromVideoTime(vid.currentTime));
  }
  if (playBtn && vid) playBtn.addEventListener('click', () => vid.paused ? vid.play() : vid.pause());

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
  if ($('#barcode-playhead')) $('#barcode-playhead').style.left = `${pct.toFixed(2)}%`;
  if ($('#barcode-time')) $('#barcode-time').textContent = `${fx(sec)}s / ${fx(total)}s`;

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
    if (img && s.keyframe_path) { img.src = artifact(s.keyframe_path); img.onload = drawOverlay; }
  } else if (seekVideo) {
    const vid = $('#xray-video');
    if (vid) { try { vid.currentTime = s.start_s + 0.05; } catch {} }
    if ($('#barcode-playhead')) $('#barcode-playhead').style.left = `${((s.start_s / Math.max(0.5, S.dis.duration_s || 1)) * 100).toFixed(2)}%`;
  }

  drawOverlay();
  updateHud(S.playerMode === 'video' && $('#xray-video') ? $('#xray-video').currentTime : s.start_s);
  if ($('#counter')) $('#counter').textContent = `${S.shot + 1} / ${shots.length}  ← →`;
  $$('.barcode-seg').forEach((el, i) => el.classList.toggle('active', i === S.shot));

  const rows = [
    [t('k_timecode'), `<span class="mono">${fx(s.start_s).padStart(4, '0')}–${fx(s.end_s).padStart(4, '0')}s · ${fx(s.duration_s)}s</span>`],
    [t('k_role'), `<span class="plat-tag">${esc(human(s.narrative_role))}</span>`],
    [t('k_scale'), esc(human(f.shot_scale))],
    [t('k_person'), `${esc(human(f.primary_zone))} <span class="mute">${esc(t('people_faces', f.person_count ?? 0, f.face_count ?? 0))}</span>`],
    [t('k_camera'), `${esc(human(c.move))} <span class="mono mute">energy ${fx(c.motion_energy, 2)}</span>`],
    [t('k_light'), `${esc(human(l.lighting_style))} · ${esc(human(l.color_temp_label))} <span class="mono mute">${l.color_temp_k ? Math.round(l.color_temp_k) + 'K' : ''}</span>`],
    [t('k_palette'), dots(l.palette)],
    [t('k_line'), s.transcript_segment ? `“${esc(s.transcript_segment)}”` : '<span class="mute">—</span>'],
  ];
  $('#telemetry').innerHTML = `<dl>${rows.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${v || '—'}</dd>`).join('')}</dl>`;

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
  if (!Array.isArray(b) && has(b.x2)) { w = b.x2 - x; h = b.y2 - y; }
  if (![x, y, w, h].every(Number.isFinite)) return null;
  const unit = Math.max(x, y, w, h) <= 1.01;
  const W = unit ? 1 : (media.videoWidth || media.naturalWidth || 1);
  const H = unit ? 1 : (media.videoHeight || media.naturalHeight || 1);
  if (!W || !H) return null;
  if (Array.isArray(b) && w > x && h > y && (x + w > W * 1.01 || y + h > H * 1.01)) { w -= x; h -= y; }
  return [x / W * 100, y / H * 100, w / W * 100, h / H * 100];
}

function drawOverlay() {
  const svg = $('#ov'), media = $('#xray-video') || $('#xray-img');
  if (!svg || !media || !S.dis) return;
  const s = S.dis.shots[S.shot];
  if (!s) return;
  const f = s.framing || {};
  const rect = ([x, y, w, h], extra = '') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" ${extra}/>`;
  let g = '';
  if (S.overlay.thirds) g += '<path d="M33.33 0V100M66.67 0V100M0 33.33H100M0 66.67H100" stroke="rgba(255,255,255,0.42)" stroke-dasharray="2 2"/>';
  if (S.overlay.subject) g += arr(f.boxes).map(b => { const r = toRect(b.bbox, media); return r ? rect(r, 'stroke="#34d399" stroke-width="1.6"') : ''; }).join('');
  if (S.overlay.safe) {
    const zone = f.caption_safe_zone || 'bottom-third';
    const y = /top|upper/i.test(zone) ? 10 : /cent|mid/i.test(zone) ? 42 : 72;
    g += rect([8, y, 84, 18], 'stroke="rgba(225,29,72,0.8)" stroke-dasharray="3 2" style="fill:rgba(225,29,72,.1)"');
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
      <p style="font-size:14.5px;font-weight:600">${esc(human(h.archetype))} <span class="mono mute" style="font-weight:400">· ${has(h.hook_cuts) ? esc(t('first_at', h.hook_cuts, fx(h.first_cut_s))) : ''}</span></p>
      ${h.hook_sheet_path ? `<img class="sheet" src="${esc(artifact(h.hook_sheet_path))}" alt="Hook contact sheet">` : ''}
      <details style="margin-top:12px">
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
      ${d.one_line_format ? `<p style="font-size:14.5px;font-weight:500;margin-bottom:14px">${esc(d.one_line_format)}</p>` : ''}
      <div class="two">
        <div><h3 style="margin-bottom:6px">${esc(t('h_constants'))}</h3>${listHtml(d.pakuri_constants)}</div>
        <div><h3 style="margin-bottom:6px">${esc(t('h_variables'))}</h3>${listHtml(d.pakuri_variables)}</div>
      </div>
      ${arr(d.visual_grammar_notes).length ? `<details style="margin-top:14px"><summary>${esc(t('grammar_notes', d.visual_grammar_notes.length))}</summary>${listHtml(d.visual_grammar_notes)}</details>` : ''}
      <p style="margin-top:18px"><button class="act-pill" data-act="use">${esc(t('use_in_bp'))}</button></p>`;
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

/* ---------- blueprint view + 9:16 iPhone Simulator ---------- */
function setBlueprint(bp) {
  S.bp = bp;
  S.hooks = arr(bp.hook_variants);
  S.activeHook = 0;
  S.md = null;
  prefill($('#bp-form'), { product_name: bp.product_name });
  if (arr(bp.source_dissections).length) {
    S.picked = new Set(bp.source_dissections);
  }
  syncLibrary();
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
  const cutAt = Math.min(2.8, Math.max(0.8, Number(S.bp?.recommended_pacing?.first_cut_s || 1.8)));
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
      if (flash) { flash.classList.add('on'); setTimeout(() => flash.classList.remove('on'), 280); }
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
  const origImg = refSlug ? `/api/dissections/${enc(refSlug)}/artifact/frames/shot_01.jpg?project_id=${enc(S.projectId)}` : '';
  const cutS = bp?.recommended_pacing?.first_cut_s ?? 1.8;
  const pal = arr(bp?.recommended_visual_system?.palette);
  const gradBg = pal.length >= 2
    ? `linear-gradient(155deg, ${hex(pal[0]) || '#1e293b'} 0%, ${hex(pal[1]) || '#0f172a'} 100%)`
    : 'linear-gradient(155deg, #1e293b 0%, #0f172a 100%)';

  return `<div class="sim-stage">
    <div class="phones">
      <div class="phone">
        <div class="phone-notch"></div>
        <div class="phone-top"><span>${esc(t('sim_orig'))}</span><span>${fx(cutS)}s</span></div>
        <div class="phone-screen">
          ${origImg ? `<img src="${origImg}" alt="Original shot" onerror="this.remove()">` : ''}
          <div class="phone-grid"></div>
          <div></div>
          <div class="phone-osd orig">${esc(refSlug || 'Outlier')}</div>
        </div>
        <div class="phone-bar"><i id="sim-bar-orig"></i></div>
      </div>
      <span class="phone-arrow">→</span>
      <div class="phone pakuri">
        <div class="phone-notch"></div>
        <div class="phone-top"><span>${esc(t('sim_yours'))}</span><span id="sim-clock">Cut @ ${fx(cutS)}s</span></div>
        <div class="phone-screen" style="background:${gradBg}">
          <div class="phone-grid"></div>
          <div class="phone-flash" id="sim-flash">CUT!</div>
          <div class="phone-subject">${esc(bp?.product_name || 'PRODUCT')}<br><span style="color:#34d399">${esc(human(bp?.recommended_visual_system?.dominant_shot_scale || 'MCU'))}</span></div>
          <div class="phone-osd">${esc(h.on_screen_text || h.hook_title)}</div>
        </div>
        <div class="phone-bar"><i id="sim-bar-yours"></i></div>
      </div>
    </div>
    <div class="sim-info">
      <span class="sim-kicker">${esc(t('sim_title'))} · ${esc(human(h.archetype))}</span>
      <blockquote>“${esc(h.spoken_line)}”</blockquote>
      <p class="dim">${esc(h.visual_direction)}</p>
      <p class="mute mono">${esc(h.person_placement)}</p>
      <div class="sim-controls">
        <button class="btn-dark" type="button" data-act="play-sim">${esc(t('sim_play'))}</button>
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
    const chips = [
      has(p.target_cpm) && `${fx(p.target_cpm)} CPM`,
      has(p.first_cut_s) && esc(t('first_cut', fx(p.first_cut_s))),
      has(p.avg_shot_length_s) && esc(t('avg_shot', fx(p.avg_shot_length_s))),
      ...['dominant_shot_scale', 'primary_person_zone', 'lighting_style', 'color_temp'].map(k => v[k] && esc(human(v[k]))),
    ].filter(Boolean);
    html += `<div class="kpi-strip">${chips.map(c => `<span class="kpi-chip">${c}</span>`).join('')}</div>`;
  }

  html += renderSimulator();

  html += `<div class="sect"><h2>${esc(t('h_hooks'))}</h2><button class="link" data-act="copy-hooks">${esc(t('copy_md'))}</button></div>
    <div class="deck">${S.hooks.map((h, idx) => `<article class="hook ${idx === S.activeHook ? 'selected' : ''}" data-hook-idx="${idx}">
      <span class="kicker">${esc(human(h.archetype))} · <span class="mono">${esc(h.time_window)}</span></span>
      <h3>${esc(h.hook_title)}</h3>
      <blockquote>“${esc(h.spoken_line)}”</blockquote>
      <span class="osd mono">${esc(h.on_screen_text)}</span>
      <details style="margin-top:6px">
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
        <p style="font-weight:500">${b.spoken_script ? `“${esc(b.spoken_script)}”` : ''}</p>
        <p class="mono dim">${esc(b.on_screen_text)}</p>
        <details style="margin-top:6px">
          <summary>${esc(t('beat_details'))}</summary>
          <p class="dim" style="margin-top:6px">${esc(b.visual_action)}</p>
          <p class="mute">${[b.editing_note, b.audio_and_sfx].filter(Boolean).map(esc).join(' · ')}</p>
        </details>
      </div>
      <div class="dim"><p>${esc(human(b.shot_scale))}</p><p class="mute">${esc(human(b.camera_move))}</p><p>${dots(b.color_tokens)}</p></div>
    </div>`).join('')}</div>
    <details style="margin-top:20px">
      <summary>${esc(t('h_platform_notes'))}</summary>
      <div class="sub-card" style="margin-top:8px"><dl>${Object.entries(bp.platform_adaptations || {}).map(([k, v]) => `<dt>${esc(human(k))}</dt><dd>${esc(loose(v))}</dd>`).join('')}</dl></div>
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
    try { S.mdText = await api(`/api/blueprints/${enc(S.bp.blueprint_id)}/md/${kind}`); S.md = kind; }
    catch (e) { return say('bp', e.message, true); }
  }
  const y = scrollY;
  renderBlueprint();
  scrollTo(0, y);
}


/* ---------- Remix Board (Poppy AI × FigJam × Motion) ---------- */
function isPinnedUrl(url) {
  return Boolean(url && arr(S.board?.pins).some(p => p.url === url));
}

function medianVal(nums) {
  const a = nums.filter(Number.isFinite).sort((x, y) => x - y);
  if (!a.length) return null;
  const m = Math.floor(a.length / 2);
  return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2;
}

function computeLiveDna() {
  const conDisSlugs = new Set(arr(S.board?.connected_dissections));
  const disList = S.ws.dissections.filter(d => conDisSlugs.has(d.slug));
  const cpms = disList.map(d => +d.cuts_per_minute).filter(v => v > 0);
  const durs = disList.map(d => +d.duration_s).filter(v => v > 0);
  const shots = disList.map(d => +d.shot_count).filter(v => v > 0);
  const palCounts = {};
  for (const d of disList) {
    for (const sw of arr(d.dominant_palette).slice(0, 4)) {
      const h = hex(sw?.hex ?? sw);
      if (h) palCounts[h] = (palCounts[h] || 0) + (Number(sw?.share) || 0.2);
    }
  }
  const palette = Object.entries(palCounts).sort((a, b) => b[1] - a[1]).slice(0, 5).map(([h]) => h);
  const hookTypes = [...new Set(disList.map(d => d.hook_archetype).filter(Boolean))];
  const avgSl = disList.length && shots.length
    ? medianVal(disList.map(d => d.shot_count > 0 ? d.duration_s / d.shot_count : 2.5))
    : null;
  const pinnedNotes = arr(S.board?.pins).filter(p => p.connected !== false).map(p => p.title);
  const runPains = (S.run && arr(S.board?.connected_runs).includes(S.run.run_id))
    ? arr(S.run.plan?.audience_pains).slice(0, 3)
    : [];
  return {
    disList,
    cpm: medianVal(cpms),
    avgSl,
    dur: medianVal(durs),
    palette: palette.length ? palette : ['#16181d', '#4f46e5', '#059669', '#e11d48', '#f4f5f7'],
    hookTypes,
    pains: [...runPains, ...pinnedNotes].slice(0, 4),
  };
}

function renderBoard() {
  const out = $('#board-out');
  if (!out) return;
  const b = S.board || { connected_runs: [], connected_dissections: [], pins: [] };
  const conDis = new Set(arr(b.connected_dissections));
  const conRuns = new Set(arr(b.connected_runs));
  const dna = computeLiveDna();
  const bp = S.bp;
  const h0 = arr(bp?.hook_variants)[0];

  const disNodes = S.ws.dissections.map(d => {
    const on = conDis.has(d.slug);
    const kf = `/api/dissections/${enc(d.slug)}/artifact/frames/shot_01.jpg?project_id=${enc(S.projectId)}`;
    return `<div class="b-node selectable ${on ? 'on' : 'off'}" data-board-dis="${esc(d.slug)}" data-src-node="1">
      <div class="bn-top">
        <img class="bn-thumb" src="${kf}" alt="" onerror="this.style.display='none'">
        <div style="min-width:0;flex:1">
          <div class="bn-title">${esc(d.title || d.slug)}</div>
          <div class="bn-meta"><span>${fx(d.duration_s)}s · ${fx(d.cuts_per_minute)} CPM</span>${dots(d.dominant_palette)}</div>
        </div>
      </div>
      <div class="bn-meta">
        <span class="bn-badge ${on ? 'ok' : ''}">${on ? 'CONNECTED' : 'MUTED'}</span>
        <span>${esc(d.hook_archetype || d.platform)}</span>
      </div>
      <span class="port port-r"></span>
    </div>`;
  }).join('');

  const runNodes = S.ws.research.slice(0, 2).map(r => {
    const on = conRuns.has(r.run_id);
    return `<div class="b-node selectable ${on ? 'on' : 'off'}" data-board-run="${esc(r.run_id)}" data-src-node="1">
      <div class="bn-title">${esc(r.product_name || r.run_id)} · Research</div>
      <div class="bn-meta">
        <span class="bn-badge ${on ? 'ok' : ''}">${on ? 'CONNECTED' : 'MUTED'}</span>
        <span>${r.outliers} outliers / ${r.total_items} items</span>
      </div>
      <span class="port port-r"></span>
    </div>`;
  }).join('');

  const pinNodes = arr(b.pins).map(p => {
    const on = p.connected !== false;
    const src = p.thumbnail_url && /^https?:\/\//i.test(p.thumbnail_url) ? p.thumbnail_url : '';
    return `<div class="b-node selectable ${on ? 'on' : 'off'}" data-board-pin="${esc(p.pin_id)}" data-src-node="1">
      <div class="bn-top">
        ${src ? `<img class="bn-thumb" referrerpolicy="no-referrer" src="${esc(src)}" alt="" onerror="this.remove()">` : ''}
        <div style="min-width:0;flex:1">
          <div class="bn-title">${esc(p.title)}</div>
          <div class="bn-meta">
            <span>${esc(p.platform)}${p.outlier_ratio ? ` · ${fx(p.outlier_ratio)}×` : ''}</span>
            <button type="button" class="bn-del" data-del-pin="${esc(p.pin_id)}" title="Remove pin">×</button>
          </div>
        </div>
      </div>
      <span class="port port-r"></span>
    </div>`;
  }).join('');

  const cmpTable = dna.disList.length ? `
    <h2>${esc(t('compare_head'))} (${dna.disList.length})</h2>
    <div class="table-card"><table>
      <thead><tr><th>Film</th><th class="num">Duration</th><th class="num">Shots</th><th class="num">CPM</th><th>Hook Archetype</th><th>Palette</th><th></th></tr></thead>
      <tbody>${dna.disList.map(d => `<tr>
        <td><b>${esc(d.title || d.slug)}</b><span class="kicker">${esc(d.platform)}</span></td>
        <td class="num mono">${fx(d.duration_s)}s</td>
        <td class="num mono">${d.shot_count}</td>
        <td class="num mono"><b>${fx(d.cuts_per_minute)}</b></td>
        <td class="dim">${esc(d.hook_archetype || '—')}</td>
        <td>${dots(d.dominant_palette)}</td>
        <td class="num"><button class="act-pill" data-open-dis="${esc(d.slug)}">X-Ray →</button></td>
      </tr>`).join('')}</tbody>
    </table></div>` : '';

  out.innerHTML = `
    <div class="remix-canvas" id="remix-canvas">
      <svg class="board-wires" id="board-wires"></svg>
      <div class="board-cols">
        <div class="board-col" id="col-sources">
          <div class="col-head"><span>${esc(t('col_sources'))}</span><span>${dna.disList.length + arr(b.pins).filter(p => p.connected !== false).length} active</span></div>
          ${disNodes}${runNodes}${pinNodes}
          ${(!disNodes && !runNodes && !pinNodes) ? '<p class="mute" style="padding:18px 6px">Run Discover or Dissect a video to populate nodes here.</p>' : ''}
        </div>
        <div class="board-col" id="col-dna">
          <div class="col-head"><span>${esc(t('col_dna'))}</span><span>AUTO</span></div>
          <div class="b-node dna" data-dna-node="pal">
            <span class="port port-l"></span>
            <div class="dna-kicker">${esc(t('dna_pal'))}</div>
            <div class="dna-pal">${dna.palette.map(c => `<span style="background:${c}">${c}</span>`).join('')}</div>
            <div class="bn-meta"><span>Blended from ${dna.disList.length} film(s)</span></div>
            <span class="port port-r"></span>
          </div>
          <div class="b-node dna" data-dna-node="pace">
            <span class="port port-l"></span>
            <div class="dna-kicker">${esc(t('dna_pace'))}</div>
            <div class="dna-big">${dna.cpm ? fx(dna.cpm) + ' CPM' : '—'} <span class="mute" style="font-size:13px;font-weight:500">· ${dna.avgSl ? fx(dna.avgSl) + 's avg shot' : 'no films'}</span></div>
            <div class="bn-meta"><span>Median pacing target for your promo cut</span></div>
            <span class="port port-r"></span>
          </div>
          <div class="b-node dna" data-dna-node="hooks">
            <span class="port port-l"></span>
            <div class="dna-kicker">${esc(t('dna_hooks'))}</div>
            <ul class="dna-list">
              ${dna.hookTypes.slice(0, 2).map(h => `<li><b>Hook:</b> ${esc(h)}</li>`).join('')}
              ${dna.pains.slice(0, 3).map(x => `<li>• ${esc(x)}</li>`).join('')}
              ${(!dna.hookTypes.length && !dna.pains.length) ? '<li class="mute">Connect a research run or pin Reddit/X threads</li>' : ''}
            </ul>
            <span class="port port-r"></span>
          </div>
        </div>
        <div class="board-col" id="col-output">
          <div class="col-head"><span>${esc(t('col_output'))}</span><span>${bp ? arr(bp.hook_variants).length + ' hooks' : 'READY'}</span></div>
          <div class="b-node out-node" data-out-node="1">
            <span class="port port-l"></span>
            <div class="dna-kicker">${esc(t('out_kicker'))}</div>
            <h3>${esc(bp?.product_name || S.project?.product_name || 'Your Product')}</h3>
            ${h0
              ? `<div class="out-quote">“${esc(h0.spoken_line)}”</div>
                 <div class="bn-meta"><span class="bn-badge hot">${esc(h0.on_screen_text)}</span><span>${arr(bp.storyboard).length} beats</span></div>`
              : '<p class="dim" style="margin-top:8px">Click Synthesize to generate 6 shootable 0–3s hooks & storyboard from the connected DNA.</p>'}
            <div class="out-actions">
              <button class="btn-dark btn-sm" type="button" data-act="board-synth">${esc(t('btn_board_synth'))}</button>
              ${bp ? `<button class="act-pill" type="button" data-tab="blueprint">${esc(t('open_sim'))}</button>` : ''}
            </div>
          </div>
        </div>
      </div>
    </div>
    ${cmpTable}`;

  requestAnimationFrame(drawBoardWires);
}

function drawBoardWires() {
  const canvas = $('#remix-canvas'), svg = $('#board-wires');
  if (!canvas || !svg || canvas.offsetWidth === 0) return;
  const cr = canvas.getBoundingClientRect();
  svg.setAttribute('viewBox', `0 0 ${cr.width} ${cr.height}`);
  const srcs = $$('[data-src-node]', canvas);
  const dnas = $$('[data-dna-node]', canvas);
  const out = $('[data-out-node]', canvas);
  const paths = [];

  const bez = (x1, y1, x2, y2, stroke, width, dash = '', opacity = 0.7) => {
    const dx = Math.max(36, Math.abs(x2 - x1) * 0.48);
    return `<path d="M ${x1.toFixed(1)} ${y1.toFixed(1)} C ${(x1 + dx).toFixed(1)} ${y1.toFixed(1)}, ${(x2 - dx).toFixed(1)} ${y2.toFixed(1)}, ${x2.toFixed(1)} ${y2.toFixed(1)}" stroke="${stroke}" stroke-width="${width}" ${dash} opacity="${opacity}"/>`;
  };

  for (const sEl of srcs) {
    const on = sEl.classList.contains('on');
    const sr = sEl.getBoundingClientRect();
    const x1 = sr.right - cr.left, y1 = sr.top + sr.height / 2 - cr.top;
    const isDis = Boolean(sEl.dataset.boardDis);
    const targets = isDis ? dnas : [dnas[2]].filter(Boolean);
    for (const dEl of targets) {
      const dr = dEl.getBoundingClientRect();
      const x2 = dr.left - cr.left, y2 = dr.top + dr.height / 2 - cr.top;
      paths.push(bez(x1, y1, x2, y2, on ? '#4f46e5' : '#cbd5e1', on ? 1.8 : 1.1, on ? '' : 'stroke-dasharray="4 4"', on ? 0.42 : 0.45));
    }
  }
  if (out) {
    const or = out.getBoundingClientRect();
    const x2 = or.left - cr.left, y2 = or.top + or.height / 2 - cr.top;
    for (const dEl of dnas) {
      const dr = dEl.getBoundingClientRect();
      const x1 = dr.right - cr.left, y1 = dr.top + dr.height / 2 - cr.top;
      paths.push(bez(x1, y1, x2, y2, '#16181d', 2.0, '', 0.55));
    }
  }
  svg.innerHTML = paths.join('');
}

async function saveBoardConnections() {
  try {
    S.board = await api('/api/board', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        connected_runs: arr(S.board.connected_runs),
        connected_dissections: arr(S.board.connected_dissections),
      }),
    });
  } catch {}
}

async function synthesizeFromBoard() {
  const prod = ($('#bp-form').elements.product_name.value || S.project?.product_name || S.project?.name || 'Product').trim();
  const summ = ($('#bp-form').elements.product_summary.value || S.project?.product_summary || 'Viral product promotion').trim();
  const runId = arr(S.board.connected_runs)[0] || S.run?.run_id || null;
  const disSlugs = arr(S.board.connected_dissections);
  busy('board', t('busy_bp'), [$('#btn-board-synth')], async () => {
    const bp = await api('/api/blueprints', {
      json: {
        product_name: prod,
        product_summary: summ,
        target_audience: S.project?.target_audience || 'tech builders, creators, and indie founders',
        promo_goal: S.project?.promo_goal || 'viral awareness and signups',
        research_run_id: runId,
        dissection_slugs: disSlugs,
      },
    });
    setBlueprint(bp);
    await refreshWorkspace();
    renderBoard();
    toast('Blueprint synthesized from board');
  });
}

window.addEventListener('resize', () => {
  if (!$('#view-board')?.hidden) drawBoardWires();
});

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
  if ($('#radar-card') && !$('#radar-card').hidden && !e.target.closest('#radar-box')) $('#radar-card').hidden = true;
  const bar = e.target.closest('.shot-bar');
  if (bar && $('#rhythm-tip')) $('#rhythm-tip').textContent = bar.dataset.rtip || '';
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
  if ($('#radar-card') && !$('#radar-card').hidden && !e.target.closest('#radar-box')) $('#radar-card').hidden = true;
  const bar = e.target.closest('.shot-bar');
  if (bar) { step(+bar.dataset.shotBar); return; }

  const hookCard = e.target.closest('.hook[data-hook-idx]');
  if (hookCard && !e.target.closest('summary, details, button, a')) {
    S.activeHook = +hookCard.dataset.hookIdx;
    renderBlueprint();
    return;
  }

  const delPin = e.target.closest('[data-del-pin]');
  if (delPin) {
    e.stopPropagation();
    api(`/api/board/pins/${enc(delPin.dataset.delPin)}`, { method: 'DELETE' })
      .then(nb => { S.board = nb; renderBoard(); renderTable(); });
    return;
  }
  const bDis = e.target.closest('[data-board-dis]');
  if (bDis) {
    const slug = bDis.dataset.boardDis;
    const set = new Set(arr(S.board.connected_dissections));
    set.has(slug) ? set.delete(slug) : set.add(slug);
    S.board.connected_dissections = [...set];
    renderBoard();
    saveBoardConnections();
    return;
  }
  const bRun = e.target.closest('[data-board-run]');
  if (bRun) {
    const rid = bRun.dataset.boardRun;
    const set = new Set(arr(S.board.connected_runs));
    set.has(rid) ? set.delete(rid) : set.add(rid);
    S.board.connected_runs = [...set];
    renderBoard();
    saveBoardConnections();
    return;
  }
  const bPin = e.target.closest('[data-board-pin]');
  if (bPin) {
    api(`/api/board/pins/${enc(bPin.dataset.boardPin)}/toggle`, { method: 'POST' })
      .then(nb => { S.board = nb; renderBoard(); });
    return;
  }
  const pinBtn = e.target.closest('[data-pin-item]');
  if (pinBtn) {
    const it = arr(S.run?.items).find(x => x.id === pinBtn.dataset.pinItem);
    if (it) {
      api('/api/board/pins', {
        json: {
          kind: it.has_video ? 'video' : 'pain_thread',
          platform: it.platform,
          title: it.title,
          url: it.url,
          author: it.author || '',
          thumbnail_url: resolveThumbUrl(it) || null,
          outlier_ratio: it.metrics?.outlier_ratio ?? null,
          views: it.views || 0,
        },
      }).then(nb => { S.board = nb; renderTable(); renderBoard(); toast(t('pinned_toast')); });
    }
    return;
  }

  const b = e.target.closest('button');
  if (!b) return;
  if (b.id === 'lang-toggle') { setLang(LANG === 'ko' ? 'en' : 'ko'); return; }
  const d = b.dataset;
  if (d.tab) tab(d.tab);
  else if (d.openRun) { loadRun(d.openRun); tab('research'); }
  else if (d.openDis) { loadDis(d.openDis); tab('dissect'); }
  else if (d.openBp) { loadBp(d.openBp); tab('blueprint'); }
  else if (d.vmode) {
    S.viewMode = d.vmode;
    $$('[data-vmode]').forEach(x => x.setAttribute('aria-pressed', x === b));
    renderTable();
  } else if (d.pmode) { S.playerMode = d.pmode; renderDissection(); }
  else if (d.tsrc !== undefined) { S.tsource = d.tsrc; renderTrends(); }
  else if (d.filter) {
    S.filter = d.filter;
    $$('[data-filter]').forEach(x => x.setAttribute('aria-pressed', x === b));
    renderTable();
  } else if (d.dissect) {
    tab('dissect');
    if ($('#dissect-form button[type="submit"], #dissect-form .btn-dark').disabled) toast(t('dis_running'));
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
  else if (d.act === 'board-synth') synthesizeFromBoard();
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
  else if (target.id === 'trend-select' && target.value) loadTrend(target.value);
  else if (target.id === 'project-select' && target.value) switchProject(target.value);
});

$('#research-form').addEventListener('submit', e => {
  e.preventDefault();
  const form = e.target;
  if (e.submitter?.value === 'auto') { runAutoPakuri(form); return; }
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
  busy('trend', t('busy_trends'), [$('.btn-dark', e.target)], async () => {
    setTrend(await api('/api/trends', { json: { region: f.get('region'), niche: f.get('niche').trim(), product_name: prod, product_summary: summ } }));
    await refreshWorkspace();
  });
});

$('#batch-form').addEventListener('submit', e => {
  e.preventDefault();
  const raw = new FormData(e.target).get('sources');
  const urls = raw.split(/[\s,]+/).map(u => u.trim()).filter(u => /^https?:\/\//i.test(u));
  if (!urls.length) return;
  busy('dissect', t('busy_batch', urls.length), [$('button', e.target), $('#dissect-form .btn-dark')], async () => {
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
  busy('dissect', t('busy_upload', file.name), [$('#dissect-form .btn-dark'), input], async () => {
    setDissection(await api('/api/dissect/upload', { method: 'POST', body }));
    await refreshWorkspace();
  }).finally(() => input.value = '');
});

$('#bp-form').addEventListener('submit', e => {
  e.preventDefault();
  const form = e.target, hooksOnly = e.submitter?.value === 'hooks';
  const f = new FormData(form);
  const runId = f.get('research_run_id') || null;
  busy('bp', hooksOnly ? t('busy_hooks') : t('busy_bp'), $$('button', form), async () => {
    const body = {
      product_name: f.get('product_name').trim(),
      product_summary: f.get('product_summary').trim(),
      research_run_id: runId,
      dissection_slugs: [...S.picked].filter(s => S.ws.dissections.some(d => d.slug === s)),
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
      renderBlueprint();
    } else {
      setBlueprint(await api('/api/blueprints', { json: body }));
      await refreshWorkspace();
    }
  });
});


$('#btn-new-proj').addEventListener('click', () => {
  const f = $('#new-proj-form');
  f.hidden = !f.hidden;
  if (!f.hidden) f.elements.name.focus();
});
$('#btn-cancel-proj').addEventListener('click', () => { $('#new-proj-form').hidden = true; });
$('#new-proj-form').addEventListener('submit', async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const name = (fd.get('name') || '').trim();
  const product_summary = (fd.get('product_summary') || '').trim();
  if (!name) return;
  try {
    const created = await api('/api/projects', { json: { name, product_name: name, product_summary } });
    e.target.reset();
    e.target.hidden = true;
    await switchProject(created.project_id);
    toast(t('proj_created'));
  } catch (err) {
    toast(err.message);
  }
});


$('#btn-board-synth')?.addEventListener('click', synthesizeFromBoard);
$('#btn-add-note')?.addEventListener('click', () => {
  const f = $('#board-note-form');
  f.hidden = !f.hidden;
  if (!f.hidden) f.elements.title.focus();
});
$('#board-note-form')?.addEventListener('submit', async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const title = (fd.get('title') || '').trim();
  const url = (fd.get('url') || '').trim();
  if (!title) return;
  S.board = await api('/api/board/pins', { json: { kind: 'note', platform: 'note', title, url } });
  e.target.reset();
  e.target.hidden = true;
  renderBoard();
  toast(t('pinned_toast'));
});

/* ---------- init ---------- */
(async function init() {
  applyStaticI18n();
  const hash = location.hash.slice(1);
  if (['trends', 'dissect', 'board', 'blueprint'].includes(hash)) tab(hash);
  renderResearch();
  renderTrends();
  renderDissection();
  renderBoard();
  renderBoard();
  renderBlueprint();

  api('/api/health').then(h => {
    const el = $('#status');
    el.classList.add('ok');
    const shortModel = (h.llm_model || '').split('/').pop() || t('no_llm');
    $('span', el).textContent = `${shortModel} · ${h.sandbox_active}`;
    const sp = $('#sandbox-pill');
    if (sp) sp.textContent = h.sandbox_active === 'docker' ? 'Docker Sandbox Active' : 'Local Mode';
    el.title = [
      `model: ${h.llm_model}`,
      `sandbox: ${h.sandbox_active}`,
      ...Object.entries(h.adapters || {}).map(([k, v]) => `${k}: ${v}`),
    ].join('\n');
  }).catch(() => $('#status span').textContent = t('offline'));

  loadSchema();
  try { await refreshWorkspace(); }
  catch (e) { return say('research', e.message, true); }

  const { research, trends, dissections, blueprints } = S.ws;
  if (research[0]) await loadRun(idOf(research[0]));
  if (trends && trends[0]) await loadTrend(idOf(trends[0]));
  const preferredDis = dissections.find(d => d.slug === 'sandbox-e2e-short') || dissections[0];
  if (preferredDis) await loadDis(preferredDis.slug);
  if (blueprints[0]) await loadBp(idOf(blueprints[0]));
  renderBoard();
})();
