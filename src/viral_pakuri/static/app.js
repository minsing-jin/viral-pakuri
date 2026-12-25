const state = {
  researchRun: null,
  researchFilter: "all",
  dissection: null,
  selectedShotIdx: 0,
  hooks: [],
  blueprint: null,
  workspace: { research: [], dissections: [], blueprints: [] },
};

const $ = (id) => document.getElementById(id);

function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), 2800);
}

function esc(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function switchTab(name) {
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".panel-section").forEach((s) => s.classList.toggle("active", s.id === `tab-${name}`));
}

async function api(path, opts = {}) {
  const resp = await fetch(path, opts);
  if (!resp.ok) {
    let detail = resp.statusText;
    try {
      const j = await resp.json();
      detail = j.detail || JSON.stringify(j);
    } catch {}
    throw new Error(detail);
  }
  const ct = resp.headers.get("content-type") || "";
  return ct.includes("application/json") ? resp.json() : resp.text();
}

async function init() {
  document.querySelectorAll(".tab").forEach((btn) =>
    btn.addEventListener("click", () => switchTab(btn.dataset.tab))
  );

  try {
    const h = await api("/api/health");
    const llmPill = $("llmPill");
    llmPill.textContent = h.llm_configured ? `LLM/VLM: ${h.llm_model}` : "LLM: Offline Heuristic Mode";
    llmPill.className = `pill ${h.llm_configured ? "ok" : "warn"}`;
    const ad = h.adapters;
    $("adapterPill").textContent = `YT:${ad.youtube} · RD:${ad.reddit} · X:${ad.x}`;
  } catch (e) {
    $("llmPill").textContent = "Backend unreachable";
  }

  await refreshWorkspace();
  bindEvents();
}

async function refreshWorkspace() {
  const ws = await api("/api/workspace");
  state.workspace = ws;

  const rSel = $("savedResearchSelect");
  const hRunSel = $("hResearchRun");
  const curR = rSel.value;
  const curHR = hRunSel.value;
  rSel.innerHTML = `<option value="">Load saved run (${ws.research.length})...</option>`;
  hRunSel.innerHTML = `<option value="">None</option>`;
  ws.research.forEach((r) => {
    const label = `${r.product_name || r.run_id} (${r.outliers} outliers / ${r.total_items})`;
    rSel.innerHTML += `<option value="${esc(r.run_id)}">${esc(label)}</option>`;
    hRunSel.innerHTML += `<option value="${esc(r.run_id)}">${esc(label)}</option>`;
  });
  if (curR) rSel.value = curR;
  if (curHR) hRunSel.value = curHR;

  const dSel = $("savedDissectSelect");
  const curD = dSel.value;
  dSel.innerHTML = `<option value="">Load saved dissection (${ws.dissections.length})...</option>`;
  const cbWrap = $("hDissectionCheckboxes");
  const checkedSlugs = new Set([...cbWrap.querySelectorAll("input:checked")].map((x) => x.value));
  cbWrap.innerHTML = "";
  ws.dissections.forEach((d) => {
    const label = `${d.slug} (${d.duration_s}s · ${d.shot_count} shots · ${d.cuts_per_minute} CPM)`;
    dSel.innerHTML += `<option value="${esc(d.slug)}">${esc(label)}</option>`;
    const checked = checkedSlugs.has(d.slug) || (state.dissection && state.dissection.slug === d.slug);
    cbWrap.innerHTML += `<label class="chip-check"><input type="checkbox" value="${esc(d.slug)}" ${checked ? "checked" : ""} /> ${esc(d.slug)} (${d.cuts_per_minute} CPM)</label>`;
  });
  if (!ws.dissections.length) {
    cbWrap.innerHTML = `<span class="muted">Dissect a video in Tab 2 first to inject real visual telemetry into hooks.</span>`;
  }
  if (curD) dSel.value = curD;

  const bSel = $("savedBlueprintSelect");
  bSel.innerHTML = `<option value="">Load saved blueprint (${ws.blueprints.length})...</option>`;
  ws.blueprints.forEach((b) => {
    bSel.innerHTML += `<option value="${esc(b.blueprint_id)}">${esc(b.product_name)} (${b.hook_count} hooks · ${b.beat_count} beats)</option>`;
  });
}

function bindEvents() {
  // Research
  $("researchForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const platforms = [...document.querySelectorAll('input[name="rPlat"]:checked')].map((x) => x.value);
    if (!platforms.length) return showToast("Select at least one platform.");
    const brief = {
      product_name: $("rProduct").value.trim(),
      product_summary: $("rSummary").value.trim(),
      target_audience: $("rAudience").value.trim(),
      promo_goal: $("rGoal").value.trim(),
      tone_and_aesthetic: $("rAesthetic").value.trim(),
      keywords: $("rKeywords").value.split(",").map((s) => s.trim()).filter(Boolean),
      reference_urls: $("rUrls").value.split(",").map((s) => s.trim()).filter(Boolean),
      platforms,
      content_format: $("rFormat").value,
      upload_window: $("rWindow").value,
      deep_rounds: Number($("rRounds").value),
      max_results_per_platform: 20,
    };
    $("btnRunResearch").disabled = true;
    $("researchSpinner").classList.remove("hidden");
    try {
      const run = await api("/api/research", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(brief),
      });
      renderResearchRun(run);
      await refreshWorkspace();
      showToast(`Deep research complete: ${run.outliers.length} outliers found.`);
    } catch (err) {
      showToast(`Research failed: ${err.message}`);
    } finally {
      $("btnRunResearch").disabled = false;
      $("researchSpinner").classList.add("hidden");
    }
  });

  $("savedResearchSelect").addEventListener("change", async (e) => {
    if (!e.target.value) return;
    const run = await api(`/api/research/${encodeURIComponent(e.target.value)}`);
    renderResearchRun(run);
  });

  $("resultFilters").addEventListener("click", (e) => {
    const btn = e.target.closest(".filter-btn");
    if (!btn) return;
    state.researchFilter = btn.dataset.filter;
    $("resultFilters").querySelectorAll(".filter-btn").forEach((b) => b.classList.toggle("active", b === btn));
    renderResearchTable();
  });

  $("btnSendResearchToHooks").addEventListener("click", () => {
    if (state.researchRun) {
      syncBriefToHooks(state.researchRun.brief, state.researchRun.run_id);
    }
    switchTab("hooks");
  });

  // Dissect
  $("dissectUrlForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    await runDissectUrl($("dUrl").value.trim(), $("dTitle").value.trim() || null, $("dSkipVlm").checked);
  });

  $("dissectUploadForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const file = $("dFile").files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    if ($("dTitle").value.trim()) fd.append("title", $("dTitle").value.trim());
    fd.append("skip_vlm", $("dSkipVlm").checked ? "true" : "false");
    $("btnDissectUpload").disabled = true;
    $("dissectSpinner").classList.remove("hidden");
    try {
      const res = await api("/api/dissect/upload", { method: "POST", body: fd });
      await renderDissection(res);
      await refreshWorkspace();
      showToast(`Dissected ${res.slug} (${res.shot_count} shots)`);
    } catch (err) {
      showToast(`Upload dissect failed: ${err.message}`);
    } finally {
      $("btnDissectUpload").disabled = false;
      $("dissectSpinner").classList.add("hidden");
    }
  });

  $("savedDissectSelect").addEventListener("change", async (e) => {
    if (!e.target.value) return;
    const res = await api(`/api/dissections/${encodeURIComponent(e.target.value)}`);
    await renderDissection(res);
  });

  ["toggleThirds", "toggleBoxes", "toggleSafeZone"].forEach((id) =>
    $(id).addEventListener("change", () => renderShotOverlay())
  );

  $("videomdLayerTabs").addEventListener("click", async (e) => {
    const btn = e.target.closest(".filter-btn");
    if (!btn || !state.dissection) return;
    $("videomdLayerTabs").querySelectorAll(".filter-btn").forEach((b) => b.classList.toggle("active", b === btn));
    await loadVideomdLayer(state.dissection.slug, btn.dataset.layer);
  });

  $("btnSendDissectToHooks").addEventListener("click", async () => {
    await refreshWorkspace();
    if (state.researchRun) syncBriefToHooks(state.researchRun.brief, state.researchRun.run_id);
    switchTab("hooks");
  });

  // Hook Lab & Blueprints
  $("btnGenHooks").addEventListener("click", async () => {
    const req = collectHookRequest();
    if (!req) return;
    $("btnGenHooks").disabled = true;
    $("hookSpinner").classList.remove("hidden");
    try {
      const res = await api("/api/hooks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(req),
      });
      state.hooks = res.hook_variants || [];
      renderHooks(state.hooks);
      showToast(`Generated ${state.hooks.length} hook variants.`);
    } catch (err) {
      showToast(`Hook generation failed: ${err.message}`);
    } finally {
      $("btnGenHooks").disabled = false;
      $("hookSpinner").classList.add("hidden");
    }
  });

  $("blueprintForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const req = collectHookRequest();
    if (!req) return;
    $("btnGenBlueprint").disabled = true;
    $("hookSpinner").classList.remove("hidden");
    try {
      const bp = await api("/api/blueprints", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(req),
      });
      renderBlueprint(bp);
      await refreshWorkspace();
      showToast(`Built full Pakuri Blueprint: ${bp.blueprint_id}`);
    } catch (err) {
      showToast(`Blueprint failed: ${err.message}`);
    } finally {
      $("btnGenBlueprint").disabled = false;
      $("hookSpinner").classList.add("hidden");
    }
  });

  $("savedBlueprintSelect").addEventListener("change", async (e) => {
    if (!e.target.value) return;
    const bp = await api(`/api/blueprints/${encodeURIComponent(e.target.value)}`);
    renderBlueprint(bp);
  });

  $("btnCopyAllHooks").addEventListener("click", () => {
    const md = state.hooks
      .map(
        (h) =>
          `### ${h.id}: ${h.archetype}\n- Spoken: "${h.spoken_line}"\n- Text: ${h.on_screen_text}\n- Visual: ${h.visual_direction}\n- Person Placement: ${h.person_placement}\n- Camera: ${h.camera_and_motion}\n- Color/Light: ${h.color_and_lighting}\n- Audio: ${h.audio_cue}`
      )
      .join("\n\n");
    navigator.clipboard.writeText(md);
    showToast("Copied all hooks as Markdown.");
  });

  $("btnViewFormulaMd").addEventListener("click", () => loadBlueprintMd("formula"));
  $("btnViewBlueprintMd").addEventListener("click", () => loadBlueprintMd("blueprint"));
  $("btnCopyMdPreview").addEventListener("click", () => {
    navigator.clipboard.writeText($("bpMdPreview").textContent || "");
    showToast("Copied Markdown.");
  });
}

function syncBriefToHooks(brief, runId) {
  if (!brief) return;
  $("hProduct").value = brief.product_name || "";
  $("hSummary").value = brief.product_summary || "";
  $("hAudience").value = brief.target_audience || "";
  $("hGoal").value = brief.promo_goal || "";
  if (runId) $("hResearchRun").value = runId;
}

function renderResearchRun(run) {
  state.researchRun = run;
  syncBriefToHooks(run.brief, run.run_id);

  $("runIdBadge").textContent = run.run_id;
  $("planEmpty").classList.add("hidden");
  $("planContent").classList.remove("hidden");
  $("planThesis").textContent = run.plan.intent_thesis;
  $("planPains").innerHTML = (run.plan.audience_pains || []).map((p) => `<li>${esc(p)}</li>`).join("");
  $("planAngles").innerHTML = (run.plan.visual_angles || []).map((a) => `<li>${esc(a)}</li>`).join("");

  const allQ = [...(run.plan.queries || []), ...(run.snowball_queries || [])];
  $("planQueries").innerHTML = allQ
    .map(
      (q) =>
        `<span class="q-chip"><strong>${esc(q.platform)}</strong> [${esc(q.angle)}] ${esc(q.query)}${
          q.subreddit ? ` (r/${esc(q.subreddit)})` : ""
        }</span>`
    )
    .join("");
  $("planSynthesis").textContent = run.synthesis_summary || "";
  $("adapterNotes").textContent = (run.adapter_notes || []).join(" · ");
  renderResearchTable();
}

function renderResearchTable() {
  const run = state.researchRun;
  const tbody = $("researchTableBody");
  if (!run || !run.items.length) {
    tbody.innerHTML = `<tr><td colspan="9" class="empty-cell">No items found.</td></tr>`;
    return;
  }
  const f = state.researchFilter;
  const rows = run.items.filter((it) => {
    if (f === "outlier") return it.metrics.is_statistical_outlier;
    if (f === "top") return it.metrics.is_top_performer;
    if (f === "video") return it.has_video;
    if (f === "youtube" || f === "reddit" || f === "x") return it.platform === f;
    return true;
  });

  tbody.innerHTML = rows
    .slice(0, 60)
    .map((it) => {
      const b = it.metrics.bucket;
      const bCls = b === "both" ? "badge-both" : b === "outlier" ? "badge-outlier" : b === "top_performer" ? "badge-top" : "";
      const bTxt = b === "both" ? "OUTLIER+TOP" : b.toUpperCase();
      const dissectBtn = it.has_video
        ? `<button class="btn btn-primary btn-xs" onclick="window.quickDissect('${esc(it.url)}','${esc(it.title.replaceAll("'", ""))}')">Dissect →</button>`
        : `<a class="btn btn-secondary btn-xs" href="${esc(it.url)}" target="_blank">Open ↗</a>`;
      return `<tr>
        <td><span class="badge ${bCls}">${bTxt}</span></td>
        <td><strong>${esc(it.platform)}</strong>${it.is_short ? " · short" : ""}</td>
        <td>
          <a class="item-title" href="${esc(it.url)}" target="_blank">${esc(it.title.slice(0, 95))}</a>
          <div class="item-sub">${esc(it.author || "unknown")} · ${esc(it.metrics.baseline_source)} · ${esc(it.intent_fit_reason.slice(0, 65))}</div>
        </td>
        <td class="num">${Number(it.views || 0).toLocaleString()}</td>
        <td class="num"><strong>${Number(it.metrics.outlier_ratio).toFixed(2)}x</strong></td>
        <td class="num">${Number(it.metrics.viral_score).toFixed(0)}</td>
        <td class="num">${Number(it.metrics.modified_z_score).toFixed(1)}</td>
        <td class="num">${Number(it.intent_fit_score).toFixed(0)}</td>
        <td>${dissectBtn}</td>
      </tr>`;
    })
    .join("");
}

window.quickDissect = async (url, title) => {
  switchTab("dissect");
  $("dUrl").value = url;
  $("dTitle").value = title.slice(0, 60);
  await runDissectUrl(url, title.slice(0, 60), false);
};

async function runDissectUrl(source, title, skipVlm) {
  $("btnDissectUrl").disabled = true;
  $("dissectSpinner").classList.remove("hidden");
  try {
    const res = await api("/api/dissect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source, title, skip_vlm: skipVlm }),
    });
    await renderDissection(res);
    await refreshWorkspace();
    showToast(`Dissected '${res.slug}' — VIDEO.md valid: ${res.videomd_valid}`);
  } catch (err) {
    showToast(`Dissect failed: ${err.message}`);
  } finally {
    $("btnDissectUrl").disabled = false;
    $("dissectSpinner").classList.add("hidden");
  }
}

async function renderDissection(d) {
  state.dissection = d;
  state.selectedShotIdx = 0;

  $("dissectEmpty").classList.add("hidden");
  $("dissectWorkspace").classList.remove("hidden");

  $("dHeaderTitle").textContent = d.title;
  $("dOneLine").textContent = d.one_line_format || `${d.duration_s}s ${d.aspect} ${d.platform}`;
  const vBadge = $("dVideomdBadge");
  vBadge.textContent = d.videomd_valid ? "VIDEO.md (videomd: 1) PASS" : "VIDEO.md CHECK WARN";
  vBadge.className = `badge ${d.videomd_valid ? "badge-pass" : "badge-outlier"}`;

  const kpis = [
    ["Duration", `${d.duration_s}s (${d.aspect})`],
    ["Shots", `${d.shot_count}`],
    ["Cuts / Min", `${d.cuts_per_minute} CPM`],
    ["Avg Shot", `${d.avg_shot_length_s}s`],
    ["BPM", d.bpm ? `${d.bpm}` : "n/a"],
    ["Framing", d.dominant_shot_scale || "mixed"],
    ["Lighting", d.dominant_lighting || "balanced"],
    ["Color Temp", d.dominant_color_temp || "neutral"],
  ];
  $("dKpiGrid").innerHTML = kpis
    .map(([k, v]) => `<div class="kpi"><div class="kpi-label">${esc(k)}</div><div class="kpi-val">${esc(v)}</div></div>`)
    .join("");

  // Palette bar
  $("dPaletteBar").innerHTML = (d.dominant_palette || [])
    .map((sw) => {
      const pct = Math.max(12, Math.round(sw.share * 100));
      return `<div class="swatch" style="flex:${pct};background:${esc(sw.hex)}" title="Click to copy ${esc(sw.hex)}" onclick="navigator.clipboard.writeText('${esc(sw.hex)}');showToast('Copied ${esc(sw.hex)}')">${esc(sw.hex)}</div>`;
    })
    .join("");

  // Brightness SVG sparkline
  const meanArr = (d.brightness_curve && d.brightness_curve.mean) || [];
  const svg = $("dBrightnessSvg");
  if (meanArr.length > 1) {
    const pts = meanArr
      .map((val, i) => {
        const x = (i / (meanArr.length - 1)) * 420;
        const y = 68 - (Math.min(255, Math.max(0, val)) / 255) * 60;
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
    svg.innerHTML = `<polyline fill="none" stroke="#38bdf8" stroke-width="2" points="${pts}" />`;
  } else {
    svg.innerHTML = "";
  }

  // Hook forensics
  const hk = d.hook || {};
  $("dHookArchetype").textContent = hk.archetype || "Hook";
  $("dHookDetails").innerHTML = [
    ["0–3s Cuts", `${hk.hook_cuts ?? 0} (first cut: ${hk.first_cut_s ?? "n/a"}s)`],
    ["Visual Event", hk.visual_event_0_3s || "—"],
    ["Audio Line", hk.audio_line_0_3s || "—"],
    ["Visual-Audio Delta", hk.visual_audio_delta || "—"],
    ["Scroll-Stop Trigger", hk.scroll_stop_mechanism || "—"],
  ]
    .map(([k, v]) => `<div class="kv-row"><span class="kv-key">${esc(k)}</span><span>${esc(v)}</span></div>`)
    .join("");

  const hookImg = $("dHookSheetImg");
  if (hk.hook_sheet_path) {
    hookImg.src = `/api/dissections/${encodeURIComponent(d.slug)}/artifact/${hk.hook_sheet_path}`;
    hookImg.classList.remove("hidden");
  } else {
    hookImg.classList.add("hidden");
  }

  // Grammar & Pakuri contract
  $("dGrammarList").innerHTML = (d.visual_grammar_notes || []).map((x) => `<li>${esc(x)}</li>`).join("");
  $("dConstantsList").innerHTML = (d.pakuri_constants || []).map((x) => `<li>${esc(x)}</li>`).join("");
  $("dVariablesList").innerHTML = (d.pakuri_variables || []).map((x) => `<li>${esc(x)}</li>`).join("");

  // Artifacts download links
  const links = [`<a class="btn btn-secondary btn-xs" href="/api/dissections/${encodeURIComponent(d.slug)}/artifact/data/timeline.json" target="_blank">timeline.json</a>`];
  if (d.editast_json_path) {
    links.push(`<a class="btn btn-secondary btn-xs" href="/api/dissections/${encodeURIComponent(d.slug)}/artifact/${d.editast_json_path}" target="_blank">editast.json</a>`);
  }
  if (d.fcpxml_path) {
    links.push(`<a class="btn btn-secondary btn-xs" href="/api/dissections/${encodeURIComponent(d.slug)}/artifact/${d.fcpxml_path}" target="_blank">FCPXML</a>`);
  }
  $("dArtifactLinks").innerHTML = links.join("");

  // Shot timeline strip
  $("dShotCountLabel").textContent = `${d.shots.length} measured shots`;
  $("shotTimelineStrip").innerHTML = d.shots
    .map((s, idx) => {
      const dots = (s.look.palette || [])
        .slice(0, 4)
        .map((c) => `<span class="dot" style="background:${esc(c.hex)}" title="${esc(c.hex)}"></span>`)
        .join("");
      const imgUrl = s.keyframe_path
        ? `/api/dissections/${encodeURIComponent(d.slug)}/artifact/${s.keyframe_path}`
        : "";
      return `<div class="shot-card ${idx === 0 ? "active" : ""}" data-idx="${idx}">
        ${imgUrl ? `<img src="${imgUrl}" loading="lazy" alt="Shot ${s.shot_number}" />` : ""}
        <div class="shot-card-body">
          <div class="shot-card-top"><span>#${String(s.shot_number).padStart(2, "0")} · ${s.start_s}–${s.end_s}s</span><span>${esc(s.narrative_role || "")}</span></div>
          <div class="muted">${esc(s.framing.shot_scale)} · ${esc(s.camera.move)}</div>
          <div class="shot-dots">${dots}</div>
        </div>
      </div>`;
    })
    .join("");

  $("shotTimelineStrip").querySelectorAll(".shot-card").forEach((card) =>
    card.addEventListener("click", () => selectShot(Number(card.dataset.idx)))
  );

  if (d.shots.length) selectShot(0);
  await loadVideomdLayer(d.slug, "VIDEO.md");
}

function selectShot(idx) {
  const d = state.dissection;
  if (!d || !d.shots[idx]) return;
  state.selectedShotIdx = idx;
  $("shotTimelineStrip")
    .querySelectorAll(".shot-card")
    .forEach((c) => c.classList.toggle("active", Number(c.dataset.idx) === idx));

  const s = d.shots[idx];
  if (s.keyframe_path) {
    $("shotFrameImg").src = `/api/dissections/${encodeURIComponent(d.slug)}/artifact/${s.keyframe_path}`;
  }

  const swatches = (s.look.palette || [])
    .slice(0, 5)
    .map((c) => `<span class="badge" style="border-color:${esc(c.hex)}">${esc(c.hex)} ${(c.share * 100).toFixed(0)}%</span>`)
    .join(" ");

  $("shotInspectorMeta").innerHTML = `
    <div><strong>Shot #${s.shot_number}</strong> (${s.start_s}s – ${s.end_s}s, ${s.duration_s}s) · <span class="badge badge-accent">${esc(s.narrative_role || "body")}</span></div>
    <div><strong>Seen:</strong> ${esc(s.seen_summary || "Measured keyframe")}</div>
    <div><strong>Shot Scale:</strong> ${esc(s.framing.shot_scale)}</div>
    <div><strong>Person Placement:</strong> zone=<code>${esc(s.framing.primary_zone)}</code> · persons=${s.framing.person_count} · faces=${s.framing.face_count}</div>
    <div><strong>Composition:</strong> Rule-of-Thirds=${s.framing.rule_of_thirds_score} · Subject Area=${s.framing.subject_area_pct}% · Headroom=${s.framing.headroom_pct ?? "n/a"}%</div>
    <div><strong>Camera:</strong> <code>${esc(s.camera.move)}</code> (pan=${s.camera.pan_x}, ${s.camera.pan_y} · zoom=${s.camera.zoom_rate} · energy=${s.camera.motion_energy})</div>
    <div><strong>Lighting &amp; Grade:</strong> ${esc(s.look.lighting_style)} · ${s.look.color_temp_k}K (${esc(s.look.color_temp_label)}) · luma=${s.look.luma_mean} · sat=${s.look.saturation}</div>
    <div><strong>Caption Safe Zone:</strong> <code>${esc(s.framing.caption_safe_zone)}</code></div>
    <div><strong>Palette:</strong> ${swatches}</div>
    ${s.transcript_segment ? `<div><strong>Line:</strong> "${esc(s.transcript_segment)}"</div>` : ""}
  `;
  renderShotOverlay();
}

function renderShotOverlay() {
  const d = state.dissection;
  const svg = $("frameOverlay");
  if (!d || !d.shots[state.selectedShotIdx]) {
    svg.innerHTML = "";
    return;
  }
  const s = d.shots[state.selectedShotIdx];
  const parts = [];

  if ($("toggleThirds").checked) {
    parts.push(`
      <line x1="33.33" y1="0" x2="33.33" y2="100" stroke="rgba(255,255,255,0.45)" stroke-width="0.4" stroke-dasharray="2,2"/>
      <line x1="66.66" y1="0" x2="66.66" y2="100" stroke="rgba(255,255,255,0.45)" stroke-width="0.4" stroke-dasharray="2,2"/>
      <line x1="0" y1="33.33" x2="100" y2="33.33" stroke="rgba(255,255,255,0.45)" stroke-width="0.4" stroke-dasharray="2,2"/>
      <line x1="0" y1="66.66" x2="100" y2="66.66" stroke="rgba(255,255,255,0.45)" stroke-width="0.4" stroke-dasharray="2,2"/>
      <circle cx="33.33" cy="33.33" r="1.2" fill="#ff5e3a"/>
      <circle cx="66.66" cy="33.33" r="1.2" fill="#ff5e3a"/>
    `);
  }
  if ($("toggleSafeZone").checked) {
    const y = s.framing.caption_safe_zone === "top-third" ? 4 : 74;
    parts.push(
      `<rect x="6" y="${y}" width="88" height="20" fill="rgba(56,189,248,0.14)" stroke="#38bdf8" stroke-width="0.5" stroke-dasharray="2,1"/>`
    );
  }
  if ($("toggleBoxes").checked && s.framing.boxes) {
    s.framing.boxes.forEach((b) => {
      const [x, y, w, h] = b.bbox.map((v) => v * 100);
      const color = b.kind === "face" ? "#22c55e" : "#f59e0b";
      parts.push(
        `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${h.toFixed(1)}" fill="none" stroke="${color}" stroke-width="0.8"/>`
      );
    });
  }
  svg.innerHTML = parts.join("");
}

async function loadVideomdLayer(slug, layer) {
  try {
    const txt = await api(`/api/dissections/${encodeURIComponent(slug)}/layer/${encodeURIComponent(layer)}`);
    $("videomdViewer").textContent = txt;
  } catch (e) {
    $("videomdViewer").textContent = `Could not load ${layer}: ${e.message}`;
  }
}

function collectHookRequest() {
  const product_name = $("hProduct").value.trim();
  const product_summary = $("hSummary").value.trim();
  if (!product_name || !product_summary) {
    showToast("Enter Product Name and Summary first.");
    return null;
  }
  const dissection_slugs = [...$("hDissectionCheckboxes").querySelectorAll("input:checked")].map((x) => x.value);
  return {
    product_name,
    product_summary,
    target_audience: $("hAudience").value.trim(),
    promo_goal: $("hGoal").value.trim(),
    research_run_id: $("hResearchRun").value || null,
    dissection_slugs,
  };
}

function renderHooks(hooks) {
  $("hooksResultCard").classList.remove("hidden");
  $("hooksGrid").innerHTML = hooks
    .map(
      (h) => `
    <div class="hook-card">
      <div class="card-head" style="margin-bottom:0">
        <span class="badge badge-outlier">${esc(h.archetype)}</span>
        <span class="muted">${esc(h.time_window)}</span>
      </div>
      <div class="hook-spoken">"${esc(h.spoken_line)}"</div>
      <div><span class="hook-screen">${esc(h.on_screen_text)}</span></div>
      <div class="hook-field"><strong>Visual:</strong> ${esc(h.visual_direction)}</div>
      <div class="hook-field"><strong>Person Placement:</strong> ${esc(h.person_placement)}</div>
      <div class="hook-field"><strong>Camera:</strong> ${esc(h.camera_and_motion)}</div>
      <div class="hook-field"><strong>Color / Light:</strong> ${esc(h.color_and_lighting)}</div>
      <div class="hook-field"><strong>Audio / SFX:</strong> ${esc(h.audio_cue)}</div>
      <div class="hook-field"><strong>Trigger:</strong> ${esc(h.psychological_trigger)}</div>
    </div>`
    )
    .join("");
}

function renderBlueprint(bp) {
  state.blueprint = bp;
  state.hooks = bp.hook_variants || [];
  renderHooks(state.hooks);

  $("blueprintResultCard").classList.remove("hidden");
  $("bpTitle").textContent = `Pakuri Blueprint · ${bp.product_name}`;
  $("bpMeta").textContent = `${bp.blueprint_id} · Sources: ${(bp.source_dissections || []).join(", ") || "Research only"}`;

  const p = bp.recommended_pacing || {};
  const v = bp.recommended_visual_system || {};
  $("bpSystemBox").innerHTML = [
    ["Target Pacing", `${p.target_cpm ?? "—"} CPM · first cut ${p.first_cut_s ?? "—"}s · avg shot ${p.avg_shot_length_s ?? "—"}s`],
    ["Framing & Person", `${v.dominant_shot_scale ?? "—"} · zone: ${v.primary_person_zone ?? "—"}`],
    ["Lighting & Grade", `${v.lighting_style ?? "—"} · ${v.color_temp ?? "—"}`],
    ["Caption Safe Zone", v.caption_safe_zone ?? "bottom-third"],
    [
      "Color Tokens",
      (v.palette || [])
        .map((c) => `<span class="badge" style="border-color:${esc(c)}">${esc(c)}</span>`)
        .join(" "),
    ],
  ]
    .map(([k, val]) => `<div class="kv-row"><span class="kv-key">${esc(k)}</span><span>${val}</span></div>`)
    .join("");

  $("bpConstants").innerHTML = (bp.formula_constants || []).map((c) => `<li>${esc(c)}</li>`).join("");

  $("bpStoryboard").innerHTML = (bp.storyboard || [])
    .map((b) => {
      const dots = (b.color_tokens || [])
        .map((c) => `<span class="dot" style="background:${esc(c)}" title="${esc(c)}"></span>`)
        .join("");
      return `<div class="beat-row">
        <div>
          <div class="beat-time">BEAT ${String(b.beat_number).padStart(2, "0")}</div>
          <div class="beat-time">${esc(b.time_range)}</div>
          <div class="mt-6"><span class="badge badge-accent">${esc(b.narrative_role.toUpperCase())}</span></div>
          <div class="shot-dots mt-6">${dots}</div>
        </div>
        <div>
          <div><strong>Script:</strong> "${esc(b.spoken_script)}"</div>
          <div class="mt-6"><span class="hook-screen">${esc(b.on_screen_text)}</span></div>
          <div class="hook-field mt-6"><strong>Visual Action:</strong> ${esc(b.visual_action)}</div>
          <div class="hook-field"><strong>Editing Note:</strong> ${esc(b.editing_note)}</div>
        </div>
        <div class="hook-field">
          <div><strong>Scale:</strong> ${esc(b.shot_scale)}</div>
          <div><strong>Person:</strong> ${esc(b.person_placement)}</div>
          <div><strong>Camera:</strong> <code>${esc(b.camera_move)}</code></div>
          <div><strong>Audio:</strong> ${esc(b.audio_and_sfx)}</div>
        </div>
      </div>`;
    })
    .join("");

  $("bpPlatformAdaptations").innerHTML = Object.entries(bp.platform_adaptations || {})
    .map(
      ([plat, text]) =>
        `<div class="hook-card"><strong>${esc(plat.replaceAll("_", " ").toUpperCase())}</strong><div class="hook-field">${esc(text)}</div></div>`
    )
    .join("");
}

async function loadBlueprintMd(kind) {
  if (!state.blueprint) return;
  const txt = await api(`/api/blueprints/${encodeURIComponent(state.blueprint.blueprint_id)}/md/${kind}`);
  $("bpMdPreviewWrap").classList.remove("hidden");
  $("bpMdPreviewTitle").textContent = kind === "formula" ? "formula.md" : "promo-blueprint.md";
  $("bpMdPreview").textContent = txt;
}

window.showToast = showToast;
init();
