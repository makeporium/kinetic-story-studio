/* After Video Workspace: 1. Thumbnails -> 2. SEO -> 3. Analytics -> 4. Planner */

const avState = {
  activeTab: "thumbnails",
  backend: "auto",
  presets: [],
  thumbnails: [],
  seoPacks: [],
  videos: [],
  agents: [],
  settings: {},
  brandLogoReady: false,
  bgFilename: "",
  currentImagePrompt: "",
  currentSeo: null,
  selectedVideoId: null,
  loaded: false,
  projects: [],
  projectId: "",
  projectDetail: null,
  insights: null,
  youtube: {},
  variantUsage: {},
  currentThumb: null,
  ideas: [],
  nextSlot: null,
};

const avEl = {
  studioShell: document.querySelector(".shell"),
  appModeSeg: document.getElementById("appModeSeg"),
  afterVideoShell: document.getElementById("afterVideoShell"),
  backBtn: document.getElementById("avBackToStudioBtn"),
  openSettingsBtn: document.getElementById("avOpenSettingsBtn"),
  tabSeg: document.getElementById("avTabSeg"),
  backendSelect: document.getElementById("avBackendSelect"),
  statusBar: document.getElementById("avStatusBar"),

  sharedScriptCard: document.getElementById("avSharedScriptCard"),
  scriptInput: document.getElementById("avScriptInput"),
  scriptMeta: document.getElementById("avScriptMeta"),
  channelName: document.getElementById("avChannelName"),
  language: document.getElementById("avLanguage"),
  formatType: document.getElementById("avFormatType"),
  pullScriptBtn: document.getElementById("avPullScriptBtn"),
  projectSelect: document.getElementById("avProjectSelect"),
  panePlanner: document.getElementById("avPanePlanner"),
  seoEnglishBtn: document.getElementById("avSeoEnglishBtn"),
  shipCard: document.getElementById("avShipCard"),
  shipMeta: document.getElementById("avShipMeta"),
  abPackBtn: document.getElementById("avAbPackBtn"),
  upPrivacy: document.getElementById("avUpPrivacy"),
  upPublishAt: document.getElementById("avUpPublishAt"),
  upThumb: document.getElementById("avUpThumb"),
  upSynthetic: document.getElementById("avUpSynthetic"),
  uploadBtn: document.getElementById("avUploadBtn"),
  uploadStatus: document.getElementById("avUploadStatus"),
  platReels: document.getElementById("avPlatReels"),
  platTiktok: document.getElementById("avPlatTiktok"),
  platformBtn: document.getElementById("avPlatformBtn"),
  platformOut: document.getElementById("avPlatformOut"),
  ideaForm: document.getElementById("avIdeaForm"),
  ideaTitle: document.getElementById("avIdeaTitle"),
  ideaPlanned: document.getElementById("avIdeaPlanned"),
  ideaDupNote: document.getElementById("avIdeaDupNote"),
  ideaList: document.getElementById("avIdeaList"),
  ideaSuggestBtn: document.getElementById("avIdeaSuggestBtn"),
  ideaSuggestions: document.getElementById("avIdeaSuggestions"),
  nextSlot: document.getElementById("avNextSlot"),

  paneThumbnails: document.getElementById("avPaneThumbnails"),
  paneSeo: document.getElementById("avPaneSeo"),
  paneAnalytics: document.getElementById("avPaneAnalytics"),

  thumbPreset: document.getElementById("avThumbPreset"),
  thumbRatio: document.getElementById("avThumbRatio"),
  thumbHeadline: document.getElementById("avThumbHeadline"),
  thumbPunchline: document.getElementById("avThumbPunchline"),
  thumbSubline: document.getElementById("avThumbSubline"),
  thumbBadge: document.getElementById("avThumbBadge"),
  thumbAccentWord: document.getElementById("avThumbAccentWord"),
  thumbStat: document.getElementById("avThumbStat"),
  thumbBgInput: document.getElementById("avThumbBgInput"),
  thumbBgBtn: document.getElementById("avThumbBgBtn"),
  thumbBgLabel: document.getElementById("avThumbBgLabel"),
  thumbBgClearBtn: document.getElementById("avThumbBgClearBtn"),
  photoQuery: document.getElementById("avPhotoQuery"),
  photoSearchBtn: document.getElementById("avPhotoSearchBtn"),
  photoResults: document.getElementById("avPhotoResults"),
  thumbGrade: document.getElementById("avThumbGrade"),
  thumbScrim: document.getElementById("avThumbScrim"),
  thumbScrimVal: document.getElementById("avThumbScrimVal"),
  safeZoneChk: document.getElementById("avSafeZoneChk"),
  mobilePreviewChk: document.getElementById("avMobilePreviewChk"),
  thumbIncludeLogo: document.getElementById("avThumbIncludeLogo"),
  brandLogoNote: document.getElementById("avBrandLogoNote"),
  thumbAiBtn: document.getElementById("avThumbAiBtn"),
  thumbAiSceneBtn: document.getElementById("avThumbAiSceneBtn"),
  thumbRenderBtn: document.getElementById("avThumbRenderBtn"),
  thumbPromptWrap: document.getElementById("avThumbPromptWrap"),
  thumbPromptText: document.getElementById("avThumbPromptText"),
  thumbVisualDir: document.getElementById("avThumbVisualDir"),
  thumbGalleryMeta: document.getElementById("avThumbGalleryMeta"),
  thumbGrid: document.getElementById("avThumbGrid"),
  thumbHistoryWrap: document.getElementById("avThumbHistoryWrap"),
  thumbHistoryList: document.getElementById("avThumbHistoryList"),

  seoGenerateBtn: document.getElementById("avSeoGenerateBtn"),
  seoCopyAllBtn: document.getElementById("avSeoCopyAllBtn"),
  seoExportJsonBtn: document.getElementById("avSeoExportJsonBtn"),
  seoResult: document.getElementById("avSeoResult"),
  seoHistoryWrap: document.getElementById("avSeoHistoryWrap"),
  seoHistoryList: document.getElementById("avSeoHistoryList"),

  ytSyncStatus: document.getElementById("avYtSyncStatus"),
  toggleAddVideoBtn: document.getElementById("avToggleAddVideoBtn"),
  addVideoForm: document.getElementById("avAddVideoForm"),
  cancelAddVideoBtn: document.getElementById("avCancelAddVideoBtn"),
  vidTitle: document.getElementById("avVidTitle"),
  vidUrl: document.getElementById("avVidUrl"),
  vidFormat: document.getElementById("avVidFormat"),
  vidPublished: document.getElementById("avVidPublished"),
  videoList: document.getElementById("avVideoList"),
  analyticsDetail: document.getElementById("avAnalyticsDetail"),

  lightbox: document.getElementById("lightbox"),
  lightboxImg: document.getElementById("lightboxImg"),
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function showStatus(msg, kind = "info", autoClearMs = 0) {
  if (!msg) {
    avEl.statusBar.hidden = true;
    avEl.statusBar.textContent = "";
    return;
  }
  avEl.statusBar.hidden = false;
  avEl.statusBar.className = `av-status-bar ${kind}`;
  avEl.statusBar.textContent = msg;
  if (autoClearMs > 0) {
    window.setTimeout(() => {
      if (avEl.statusBar.textContent === msg) avEl.statusBar.hidden = true;
    }, autoClearMs);
  }
}

async function copyText(text, btn = null) {
  try {
    await navigator.clipboard.writeText(text);
    if (btn) {
      const orig = btn.textContent;
      btn.textContent = "Copied!";
      window.setTimeout(() => { btn.textContent = orig; }, 1400);
    }
  } catch {
    showStatus("Clipboard copy blocked by browser — select text manually.", "warn", 3500);
  }
}

function fmtRelDate(iso) {
  if (!iso) return "";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return `${dt.toLocaleString("en-IN", { timeZone: "Asia/Kolkata", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })} IST`;
}

function fmtNum(n) {
  return Number(n || 0).toLocaleString();
}

async function postJson(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

async function pollTask(taskId, onTick) {
  for (;;) {
    const res = await fetch(`/api/after-video/tasks/${taskId}`);
    const t = await res.json();
    if (!res.ok) throw new Error(t.error || "Task lost");
    onTick?.(t);
    if (t.status !== "running") return t;
    await new Promise((r) => window.setTimeout(r, 1500));
  }
}

function fmtDateTime(iso) {
  if (!iso) return "";
  const dt = new Date(iso);
  return Number.isNaN(dt.getTime()) ? iso : `${dt.toLocaleString("en-IN", { timeZone: "Asia/Kolkata", weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })} IST`;
}

function updateScriptMeta() {
  const txt = avEl.scriptInput.value.trim();
  const words = txt ? txt.split(/\s+/).length : 0;
  avEl.scriptMeta.textContent = `${words} word${words === 1 ? "" : "s"} · shared across Thumbnails & SEO`;
}

function setAppMode(mode) {
  const isAV = mode === "after-video";
  if (avEl.studioShell) avEl.studioShell.hidden = isAV;
  avEl.afterVideoShell.hidden = !isAV;
  document.querySelectorAll("#appModeSeg .seg-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.appMode === mode);
  });
  if (isAV) {
    if (!avEl.scriptInput.value.trim()) {
      const studioScript = document.getElementById("scriptInput")?.value?.trim();
      if (studioScript) {
        avEl.scriptInput.value = studioScript;
        updateScriptMeta();
      }
    }
    loadAfterVideoState();
  }
}

function setAvTab(tab) {
  avState.activeTab = tab;
  avEl.tabSeg.querySelectorAll(".seg-btn").forEach((b) => {
    const active = b.dataset.avTab === tab;
    b.classList.toggle("active", active);
    b.setAttribute("aria-selected", String(active));
  });
  avEl.paneThumbnails.hidden = tab !== "thumbnails";
  avEl.paneSeo.hidden = tab !== "seo";
  avEl.paneAnalytics.hidden = tab !== "analytics";
  avEl.panePlanner.hidden = tab !== "planner";
  avEl.sharedScriptCard.hidden = tab === "analytics" || tab === "planner";
  if (tab === "planner") loadPlanner();
}

function populateBackends() {
  avEl.backendSelect.innerHTML = "";
  const agyOk = avState.agents.some((a) => a.id === "agy" && a.available);
  const claudeOk = avState.agents.some((a) => a.id === "claude" && a.available);
  const gemOk = Boolean(avState.settings?.gemini_configured);

  const opts = [
    { id: "auto", label: agyOk ? "AI: Auto (Antigravity)" : gemOk ? "AI: Auto (Gemini API)" : "AI: Auto" },
  ];
  if (agyOk) opts.push({ id: "agy", label: "Antigravity CLI (agy)" });
  if (claudeOk) opts.push({ id: "claude", label: "Claude Code CLI" });
  if (gemOk) opts.push({ id: "aistudio", label: "Gemini API Key" });

  opts.forEach((o) => {
    const opt = document.createElement("option");
    opt.value = o.id;
    opt.textContent = o.label;
    avEl.backendSelect.appendChild(opt);
  });
  if ([...avEl.backendSelect.options].some((o) => o.value === avState.backend)) {
    avEl.backendSelect.value = avState.backend;
  } else {
    avState.backend = avEl.backendSelect.value;
  }
}

async function loadAfterVideoState() {
  try {
    const res = await fetch("/api/after-video/state");
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed to load After Video state");
    avState.presets = data.presets || [];
    avState.thumbnails = data.thumbnails || [];
    avState.seoPacks = data.seo_packs || [];
    avState.videos = data.videos || [];
    avState.agents = data.agents || [];
    avState.settings = data.settings || {};
    avState.brandLogoReady = Boolean(data.brand_logo_ready);
    avState.projects = data.projects || [];
    avState.insights = data.insights || null;
    avState.youtube = data.youtube || {};
    avState.variantUsage = data.variant_usage || {};
    avState.loaded = true;
    if (!avEl.channelName.value.trim() && avState.settings.channel_name) {
      avEl.channelName.value = avState.settings.channel_name;
    }
    renderProjectOptions();

    populateBackends();
    renderPresets();
    renderThumbHistory();
    renderSeoHistory();
    renderVideosList();
    renderYtSyncStatus();

    avEl.brandLogoNote.textContent = avState.settings.brand_name
      ? `Brand text: ${avState.settings.brand_name} (change in API Settings)`
      : avState.brandLogoReady
        ? "Logo file ready (~/.kinetic-studio/brand_logo.png)"
        : "Set brand text in API Settings, or add ~/.kinetic-studio/brand_logo.png";

    if (avState.thumbnails.length && avEl.thumbGrid.querySelector(".av-empty")) {
      renderThumbSet(avState.thumbnails[0]);
    }
    if (!avState.currentSeo && avState.seoPacks.length) {
      avState.currentSeo = avState.seoPacks[0];
      renderSeoPack(avState.currentSeo);
    }
    if (avState.videos.length && !avState.videos.some((v) => v.id === avState.selectedVideoId)) {
      avState.selectedVideoId = avState.videos[0].id;
    }
    renderAnalyticsDetail();
    renderShipCard();
  } catch (err) {
    showStatus(`Could not load After Video data: ${err.message}`, "error");
  }
}

/* ---------- PROJECT LINK (shared across tabs) ---------- */
function renderProjectOptions() {
  const cur = avState.projectId;
  avEl.projectSelect.innerHTML = `<option value="">No project linked</option>` + avState.projects
    .map((p) => `<option value="${esc(p.id)}">${esc(p.name)} · ${esc(p.aspect_ratio)} · ${p.duration_sec ? Math.round(p.duration_sec) + "s" : "no render"}</option>`)
    .join("");
  avEl.projectSelect.value = avState.projects.some((p) => p.id === cur) ? cur : "";
}

function scriptKey(text) {
  // Punctuation-insensitive fingerprint of a script's opening (pasted "…" vs project "..")
  return ((text || "").toLowerCase().match(/[a-z0-9]+/g) || []).slice(0, 14).join(" ");
}

async function selectProject(projectId, { fillScript = true } = {}) {
  avState.projectId = projectId || "";
  avState.projectDetail = null;
  renderShipCard();
  if (!projectId) return;
  try {
    const res = await fetch(`/api/after-video/projects/${encodeURIComponent(projectId)}`);
    const d = await res.json();
    if (!res.ok) throw new Error(d.error || "Project not found");
    avState.projectDetail = d;
    if (fillScript && d.script) {
      avEl.scriptInput.value = d.script;
      updateScriptMeta();
    }
    avEl.formatType.value = d.format_type === "long" ? "long" : "short";
    avEl.thumbRatio.value = d.aspect_ratio === "16:9" ? "16:9" : "9:16";
    // Prefer records linked to this project, else ones generated from the same script, else clear stale results
    const key = scriptKey(d.script);
    const seo = d.latest_seo || avState.seoPacks.find((x) => key && scriptKey(x.script_excerpt) === key) || null;
    if (seo) {
      avState.currentSeo = seo;
      renderSeoPack(seo);
    } else if (avState.currentSeo) {
      avState.currentSeo = null;
      avEl.seoCopyAllBtn.disabled = true;
      avEl.seoExportJsonBtn.disabled = true;
      avEl.seoResult.className = "av-seo-empty av-card";
      avEl.seoResult.innerHTML = `No SEO pack for <strong>${esc(d.name)}</strong> yet. Click <strong>Generate SEO Pack (AI)</strong>.`;
    }
    const thumb = d.latest_thumbnail || avState.thumbnails.find((x) => key && scriptKey(x.script_excerpt) === key) || null;
    if (thumb) renderThumbSet(thumb);
    renderShipCard();
    showStatus(`Linked "${d.name}": script, format${d.chapters?.length ? `, ${d.chapters.length} chapters` : ""} loaded.`, "ok", 3500);
  } catch (err) {
    showStatus(`Project link error: ${err.message}`, "error");
  }
}

/* ---------- TAB 1: THUMBNAILS ---------- */
function renderPresets() {
  const cur = avEl.thumbPreset.value;
  avEl.thumbPreset.innerHTML = "";
  avState.presets.forEach((p) => {
    const opt = document.createElement("option");
    opt.value = p.id;
    opt.textContent = p.name;
    avEl.thumbPreset.appendChild(opt);
  });
  if (cur && avState.presets.some((p) => p.id === cur)) {
    avEl.thumbPreset.value = cur;
  }
}

function currentTitleForThumbs() {
  const seo = avState.currentSeo;
  if (!seo) return "";
  if (avState.projectId && seo.project_id && seo.project_id !== avState.projectId) return "";
  return seo.recommended_title || "";
}

function renderThumbSet(rec) {
  if (!rec || !Array.isArray(rec.files)) return;
  avState.currentThumb = rec;
  avEl.thumbGalleryMeta.textContent = `${rec.aspect_ratio} · ${rec.headline}`;
  const usage = avState.variantUsage || {};
  const minUse = Math.min(...rec.files.map((f) => usage[f.key] ?? 0));
  const anyUsed = Object.values(usage).some((n) => n > 0);
  const warns = [];
  if (rec.title_overlap?.repeats_title) {
    warns.push(`Thumbnail repeats the title ("${esc(rec.title_overlap.title)}"): shared words ${esc(rec.title_overlap.shared.join(", "))}. Make the thumbnail add the stakes or the number instead.`);
  }
  if (rec.ungrounded_numbers?.length) {
    warns.push(`Number not found in the script: ${esc(rec.ungrounded_numbers.join(", "))}. Double-check it before publishing.`);
  }
  avEl.thumbGrid.innerHTML = (warns.length ? `<div class="av-inline-warn" style="grid-column:1 / -1;">${warns.join("<br />")}</div>` : "") + rec.files
    .map(
      (f) => `
      <figure class="av-thumb-item ${rec.aspect_ratio === "9:16" ? "is-vert" : "is-wide"} ${rec.chosen_variant === f.key ? "is-chosen" : ""}">
        <img src="${esc(f.url)}?t=${Date.now()}" alt="${esc(f.label)}" loading="lazy" data-zoom="${esc(f.url)}" />
        <figcaption>
          <span>${esc(f.label)} <small>${f.width}×${f.height}</small>${anyUsed && (usage[f.key] ?? 0) === minUse ? '<span class="av-fresh-pill" title="Least-used layout on your channel">Fresh</span>' : ""}</span>
          <div class="av-variant-actions">
            <button type="button" class="btn-secondary av-mini-copy" data-choose-variant="${esc(f.key)}">${rec.chosen_variant === f.key ? "✓ Using" : "Use this"}</button>
            <a class="btn-secondary av-dl-btn" href="${esc(f.url)}" download="${esc(f.filename)}">Download PNG</a>
          </div>
        </figcaption>
      </figure>`
    )
    .join("");
  avEl.thumbGrid.querySelectorAll("[data-choose-variant]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await postJson("/api/after-video/thumbnail-choose", { thumbnail_id: rec.id, variant: btn.dataset.chooseVariant });
        if (rec.chosen_variant !== btn.dataset.chooseVariant) {
          avState.variantUsage[btn.dataset.chooseVariant] = (avState.variantUsage[btn.dataset.chooseVariant] || 0) + 1;
        }
        rec.chosen_variant = btn.dataset.chooseVariant;
        renderThumbSet(rec);
        renderShipCard();
        showStatus("Layout marked as the one you're shipping (used for A/B pack, upload, and channel learnings).", "ok", 4000);
      } catch (err) {
        showStatus(`Could not save choice: ${err.message}`, "error");
      }
    });
  });
  avEl.thumbGrid.querySelectorAll("img[data-zoom]").forEach((img) => {
    img.addEventListener("click", () => {
      avEl.lightboxImg.src = img.dataset.zoom;
      avEl.lightbox.hidden = false;
    });
  });
}

function renderThumbHistory() {
  if (!avState.thumbnails.length) {
    avEl.thumbHistoryWrap.hidden = true;
    return;
  }
  avEl.thumbHistoryWrap.hidden = false;
  avEl.thumbHistoryList.innerHTML = avState.thumbnails
    .slice(0, 6)
    .map(
      (t) => `
      <button type="button" class="av-history-chip" data-thumb-id="${t.id}">
        <strong>${esc(t.headline)}</strong>
        <span>${esc(t.aspect_ratio)} · ${esc(fmtRelDate(t.created_at))}</span>
      </button>`
    )
    .join("");
  avEl.thumbHistoryList.querySelectorAll("[data-thumb-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const rec = avState.thumbnails.find((x) => x.id === Number(btn.dataset.thumbId));
      if (rec) {
        renderThumbSet(rec);
        avEl.thumbHeadline.value = rec.headline || "";
        if (avEl.thumbPunchline) avEl.thumbPunchline.value = rec.punchline || "";
        avEl.thumbSubline.value = rec.subline || "";
        avEl.thumbBadge.value = rec.badge || "";
        avEl.thumbAccentWord.value = rec.accent_word || "";
        avEl.thumbStat.value = rec.stat_callout || "";
        avEl.thumbRatio.value = rec.aspect_ratio || "9:16";
        if (rec.preset_id) avEl.thumbPreset.value = rec.preset_id;
        if (rec.image_prompt) {
          avState.currentImagePrompt = rec.image_prompt;
          avEl.thumbPromptText.value = rec.image_prompt;
          avEl.thumbPromptWrap.hidden = false;
        }
      }
    });
  });
}

async function generateThumbConcept() {
  const script = avEl.scriptInput.value.trim();
  if (script.split(/\s+/).length < 5) {
    showStatus("Paste your video script first (at least 5 words).", "warn", 4000);
    return;
  }
  avEl.thumbAiBtn.disabled = true;
  avEl.thumbAiBtn.textContent = "Thinking…";
  showStatus("Asking AI for a high-CTR thumbnail concept…", "info");
  try {
    const res = await fetch("/api/after-video/thumbnail-concept", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        script,
        channel_name: avEl.channelName.value.trim(),
        aspect_ratio: avEl.thumbRatio.value,
        preset_id: avEl.thumbPreset.value,
        backend: avState.backend,
        project_id: avState.projectId,
        seo_title: currentTitleForThumbs(),
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Failed to generate concept");
    avEl.thumbHeadline.value = data.headline || "";
    if (avEl.thumbPunchline) avEl.thumbPunchline.value = data.punchline || "";
    avEl.thumbSubline.value = data.subline || "";
    avEl.thumbBadge.value = data.badge || "";
    avEl.thumbAccentWord.value = data.accent_word || "";
    avEl.thumbStat.value = data.stat_callout || "";
    avState.currentImagePrompt = data.image_prompt || "";
    if (data.image_prompt || data.visual_direction) {
      avEl.thumbPromptText.value = data.image_prompt || "";
      avEl.thumbVisualDir.textContent = data.visual_direction || "";
      avEl.thumbPromptWrap.hidden = false;
    }

    const qPrimary = data.photo_query || (Array.isArray(data.photo_queries) ? data.photo_queries[0] : "") || "";
    const qList = Array.isArray(data.photo_queries) ? data.photo_queries : [];
    if (qPrimary || qList.length) {
      if (avEl.photoQuery) avEl.photoQuery.value = qPrimary;
      await searchArchivalPhotos(qPrimary, qList, { autoPickFirst: !avState.bgFilename });
    }
    // Automatically render all 3 thumbnails in the same click so user sees finished art immediately!
    if (avEl.thumbHeadline.value.trim()) {
      await renderThumbnails();
      showStatus(`Concept + 3 thumbnails ready via ${data.model || data.backend}! Click any photo tile to swap backdrops.`, "ok", 6000);
    } else {
      showStatus(`Concept ready via ${data.model || data.backend}.`, "ok", 5000);
    }
  } catch (err) {
    showStatus(`Thumbnail concept error: ${err.message}`, "error");
  } finally {
    avEl.thumbAiBtn.disabled = false;
    avEl.thumbAiBtn.textContent = "✨ Generate Concept (AI)";
  }
}

async function renderThumbnails() {
  const headline = avEl.thumbHeadline.value.trim();
  if (!headline) {
    showStatus("Enter a headline (or click Generate Concept (AI) first).", "warn", 4000);
    return;
  }
  avEl.thumbRenderBtn.disabled = true;
  avEl.thumbRenderBtn.textContent = "Rendering…";
  showStatus("Rendering 3 crisp PNG thumbnail variations locally…", "info");
  try {
    const res = await fetch("/api/after-video/thumbnail-generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        headline,
        punchline: avEl.thumbPunchline?.value.trim() || "",
        subline: avEl.thumbSubline.value.trim(),
        badge: avEl.thumbBadge.value.trim(),
        accent_word: avEl.thumbAccentWord.value.trim(),
        stat_callout: avEl.thumbStat.value.trim(),
        preset_id: avEl.thumbPreset.value,
        aspect_ratio: avEl.thumbRatio.value,
        bg_filename: avState.bgFilename,
        include_logo: avEl.thumbIncludeLogo.checked,
        photo_grade: avEl.thumbGrade?.value || "color",
        scrim_strength: Number(avEl.thumbScrim?.value || 0.42),
        image_prompt: avState.currentImagePrompt,
        script: avEl.scriptInput.value.trim(),
        project_id: avState.projectId,
        seo_title: currentTitleForThumbs(),
      }),
    });
    const rec = await res.json();
    if (!res.ok) throw new Error(rec.error || "Render failed");
    avState.thumbnails.unshift(rec);
    renderThumbSet(rec);
    renderThumbHistory();
    showStatus("Rendered 3 thumbnail PNGs. Click any image to zoom or Download PNG.", "ok", 5000);
  } catch (err) {
    showStatus(`Thumbnail render error: ${err.message}`, "error");
  } finally {
    avEl.thumbRenderBtn.disabled = false;
    avEl.thumbRenderBtn.textContent = "Render 3 Thumbnails";
  }
}

async function searchArchivalPhotos(customQuery = "", extraQueries = [], opts = {}) {
  const query = (customQuery || avEl.photoQuery?.value || "").trim();
  const qList = Array.isArray(extraQueries) ? extraQueries : [];
  if (!query && !qList.length) {
    showStatus("Enter a search term like 'Samsung headquarters' or 'Amul'.", "warn", 3500);
    return;
  }
  avEl.photoSearchBtn.disabled = true;
  avEl.photoSearchBtn.textContent = "Searching…";
  try {
    const res = await fetch("/api/after-video/photo-search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, queries: qList }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Search failed");
    const photos = data.photos || [];
    avEl.photoResults.hidden = false;
    if (!photos.length) {
      avEl.photoResults.innerHTML = `<div class="av-empty" style="padding:8px;">No Wikimedia photos found for "${esc(query)}". Try a simpler noun.</div>`;
      return;
    }
    avEl.photoResults.innerHTML = photos
      .map(
        (ph) => `
        <button type="button" class="av-photo-tile" data-photo-url="${esc(ph.image_url)}" data-photo-title="${esc(ph.title)}" title="${esc(ph.title)} — ${esc(ph.license)}">
          <img src="${esc(ph.thumb_url)}" alt="" loading="lazy" />
          <span>${esc(ph.title)}</span>
        </button>`
      )
      .join("");
    const tiles = [...avEl.photoResults.querySelectorAll("[data-photo-url]")];
    tiles.forEach((btn) => {
      btn.addEventListener("click", () => selectArchivalPhoto(btn.dataset.photoUrl, btn.dataset.photoTitle, btn, true));
    });
    if (opts.autoPickFirst && tiles.length) {
      await selectArchivalPhoto(tiles[0].dataset.photoUrl, tiles[0].dataset.photoTitle, tiles[0], false);
    }
  } catch (err) {
    showStatus(`Photo search error: ${err.message}`, "error");
  } finally {
    avEl.photoSearchBtn.disabled = false;
    avEl.photoSearchBtn.textContent = "Find Photos";
  }
}

async function selectArchivalPhoto(url, title, btnEl, reRender = false) {
  showStatus(`Downloading "${title}" from Wikimedia…`, "info");
  try {
    const res = await fetch("/api/after-video/photo-download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Download failed");
    avState.bgFilename = data.filename;
    avEl.thumbBgLabel.textContent = `Wikimedia: ${title}`;
    avEl.thumbBgClearBtn.hidden = false;
    avEl.photoResults.querySelectorAll(".av-photo-tile").forEach((b) => b.classList.remove("selected"));
    btnEl?.classList.add("selected");
    if (reRender && avEl.thumbHeadline.value.trim()) {
      await renderThumbnails();
    } else {
      showStatus(`Selected "${title}"!`, "ok", 3500);
    }
  } catch (err) {
    showStatus(`Photo download error: ${err.message}`, "error");
  }
}

async function generateAiScene() {
  const prompt = (avEl.thumbPromptText?.value || avState.currentImagePrompt || "").trim();
  if (!prompt) {
    showStatus("Click 'Generate Concept (AI)' first to create a scene prompt.", "warn", 4000);
    return;
  }
  avEl.thumbAiSceneBtn.disabled = true;
  avEl.thumbAiSceneBtn.textContent = "Generating scene…";
  showStatus("Generating photorealistic scene via Google AI Studio (Gemini/Imagen)…", "info");
  try {
    const res = await fetch("/api/after-video/thumbnail-ai-scene", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt, aspect_ratio: avEl.thumbRatio.value }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Scene generation failed");
    avState.bgFilename = data.filename;
    avEl.thumbBgLabel.textContent = `AI Scene (${data.model || "Gemini"})`;
    avEl.thumbBgClearBtn.hidden = false;
    await renderThumbnails();
    showStatus(`AI scene generated (${data.model}) and composited into all 3 layouts!`, "ok", 5500);
  } catch (err) {
    showStatus(err.message, "warn", 8000);
  } finally {
    avEl.thumbAiSceneBtn.disabled = false;
    avEl.thumbAiSceneBtn.textContent = "✨ Generate AI Scene";
  }
}

async function uploadThumbBg(file) {
  if (!file) return;
  showStatus("Uploading backdrop photo…", "info");
  try {
    const res = await fetch("/api/after-video/thumbnail-bg", {
      method: "POST",
      headers: { "X-Filename": encodeURIComponent(file.name) },
      body: file,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Upload failed");
    avState.bgFilename = data.filename;
    avEl.thumbBgLabel.textContent = file.name;
    avEl.thumbBgClearBtn.hidden = false;
    showStatus("Backdrop uploaded — click Render 3 Thumbnails to composite it.", "ok", 4000);
  } catch (err) {
    showStatus(`Backdrop error: ${err.message}`, "error");
  }
}

/* ---------- TAB 2: SEO PACK ---------- */
function buildFullSeoText(rec) {
  const p = rec.pack || {};
  const lines = [
    `RECOMMENDED TITLE:\n${rec.recommended_title || p.recommended_title || ""}`,
    "",
    `ALTERNATE TITLES:\n${(p.titles || []).map((t, i) => `${i + 1}. ${t}`).join("\n")}`,
    "",
    `DESCRIPTION:\n${p.description || ""}`,
    "",
    `HASHTAGS:\n${(p.hashtags || []).join(" ")}`,
    "",
    `TAGS (${p.tags_char_count || 0}/500):\n${p.tags_csv || (p.tags || []).join(", ")}`,
    "",
    `PINNED COMMENT:\n${p.pinned_comment || ""}`,
    "",
    `YOUTUBE STUDIO SETTINGS:`,
    `- Category: ${p.category || ""}`,
    `- Language: ${p.language || rec.language || ""}`,
    `- Playlist: ${p.playlist_suggestion || ""}`,
    `- Made for Kids: ${p.made_for_kids ? "Yes" : "No"}`,
    `- Altered Content: ${p.altered_content_note || ""}`,
    `- Best Upload Window (IST): ${p.best_upload_time_ist || ""}`,
    `- Thumbnail / Cover Hook: ${p.cover_text || ""}`,
  ];
  return lines.join("\n");
}

function renderSeoPack(rec) {
  if (!rec || !rec.pack) return;
  const p = rec.pack;
  const titleOpts = Array.isArray(p.title_ranking) && p.title_ranking.length
    ? p.title_ranking
    : Array.isArray(p.title_options) && p.title_options.length
      ? p.title_options
      : (Array.isArray(p.titles) ? p.titles.map((t) => ({ title: t, angle: "" })) : []);
  const hashtags = Array.isArray(p.hashtags) ? p.hashtags : [];
  const tagsCsv = p.tags_csv || (Array.isArray(p.tags) ? p.tags.join(", ") : "");
  const tagsLen = tagsCsv.length;
  const audit = p.seo_audit || null;

  avEl.seoCopyAllBtn.disabled = false;
  avEl.seoExportJsonBtn.disabled = false;
  avEl.seoResult.className = "av-seo-grid";
  avEl.seoResult.innerHTML = `
    ${
      audit
        ? `
      <div class="av-card av-seo-audit-bar" style="grid-column:1 / -1;">
        <div class="av-audit-score">
          <span class="av-badge">${audit.score}/100</span>
          <strong>Upload Quality Audit</strong>
          <span class="av-muted">weighted, checked against your script &amp; past titles</span>
          ${p.primary_keyword ? `<span class="av-muted">Primary keyword: <b>${esc(p.primary_keyword)}</b></span>` : ""}
        </div>
        <div class="av-audit-checks">
          ${(audit.checks || [])
            .map(
              (c) => `<span class="av-audit-pill ${c.ok ? "ok" : "warn"}" title="${esc(c.detail)}">${c.ok ? "✓" : "!"} ${esc(c.label)} <small>(${esc(c.detail)})</small></span>`
            )
            .join("")}
        </div>
      </div>`
        : ""
    }

    <div class="av-card av-seo-card">
      <div class="av-card-head">
        <h3>Title Options <small class="av-muted">(${esc(rec.model || rec.backend)})</small></h3>
        <button type="button" class="link-btn" data-copy-val="${esc(rec.recommended_title)}">Copy Recommended</button>
      </div>
      <div class="av-title-list">
        ${titleOpts
          .map((opt) => {
            const t = typeof opt === "string" ? opt : (opt.title || "");
            const angle = typeof opt === "string" ? "" : (opt.angle || "");
            const isRec = t.trim().toLowerCase() === String(rec.recommended_title || "").trim().toLowerCase();
            const sc = typeof opt === "object" && opt.score != null ? opt.score : null;
            const visible = rec.format_type === "long" ? 60 : 40;
            return `
              <div class="av-title-row ${isRec ? "is-rec" : ""}">
                <div>
                  ${sc != null ? `<span class="av-rank-score ${sc >= 80 ? "hi" : sc < 55 ? "lo" : ""}" title="Rule score (length, keyword position, hook match, grounded numbers, curiosity, not a repeat)">${sc}</span>` : ""}
                  ${isRec ? '<span class="av-badge">BEST PICK</span>' : ""}
                  ${angle ? `<span class="av-tag-chip" style="margin-right:6px;padding:1px 6px;font-size:10px;">${esc(angle)}</span>` : ""}
                  <strong>${esc(t)}</strong>
                  <span class="av-char">${t.length}/100</span>
                  <div class="field-caption" style="margin-top:2px;">${rec.format_type === "long" ? "Search" : "Shorts feed"} preview: <code>${esc(t.slice(0, visible))}${t.length > visible ? "…" : ""}</code></div>
                  ${typeof opt === "object" && opt.notes?.length ? `<div class="av-rank-notes">${esc(opt.notes.join(" · "))}</div>` : ""}
                </div>
                <button type="button" class="btn-secondary av-mini-copy" data-copy-val="${esc(t)}">Copy</button>
              </div>`;
          })
          .join("")}
      </div>
      ${p.recommended_reason ? `<p class="field-caption" style="margin-top:8px;"><strong>Why:</strong> ${esc(p.recommended_reason)}</p>` : ""}
      ${p.pick_conflict ? `<p class="av-inline-warn">${esc(p.pick_conflict)}</p>` : ""}
    </div>

    <div class="av-card av-seo-card">
      <div class="av-card-head">
        <h3>Description <small class="av-muted">${(p.description || "").length}/5000 chars</small></h3>
        <button type="button" class="btn-secondary av-mini-copy" data-copy-val="${esc(p.description || "")}">Copy Description</button>
      </div>
      <textarea class="text-input av-seo-textarea" rows="8" readonly>${esc(p.description || "")}</textarea>
    </div>

    <div class="av-card av-seo-card">
      <div class="av-card-head">
        <h3>Hashtags &amp; Tags <small class="av-muted">${tagsLen}/500 tag chars</small></h3>
        <div style="display:flex;gap:8px;">
          <button type="button" class="link-btn" data-copy-val="${esc(hashtags.join(" "))}">Copy Hashtags</button>
          <button type="button" class="btn-secondary av-mini-copy" data-copy-val="${esc(tagsCsv)}">Copy Tags</button>
        </div>
      </div>
      <div class="av-chip-row">${hashtags.map((h) => `<span class="av-tag-chip">${esc(h)}</span>`).join("")}</div>
      <textarea class="text-input av-mono-box" rows="3" readonly style="margin-top:10px;">${esc(tagsCsv)}</textarea>
      ${p.removed_tags?.length ? `<p class="field-caption" style="margin-top:6px;">Dropped junk tags nobody searches: ${esc(p.removed_tags.join(", "))}</p>` : ""}
    </div>

    <div class="av-card av-seo-card">
      <div class="av-card-head">
        <h3>Pinned Comment</h3>
        <button type="button" class="btn-secondary av-mini-copy" data-copy-val="${esc(p.pinned_comment || "")}">Copy</button>
      </div>
      <p class="av-comment-box">${esc(p.pinned_comment || "")}</p>

      <h3 style="margin-top:14px;">YouTube Studio Upload Checklist</h3>
      <dl class="av-meta-grid">
        <dt>Category</dt><dd>${esc(p.category || "Education")}</dd>
        <dt>Language</dt><dd>${esc(p.language || rec.language || "Hindi")}</dd>
        <dt>Playlist</dt><dd>${esc(p.playlist_suggestion || "—")}</dd>
        <dt>Made for Kids</dt><dd>${p.made_for_kids ? "Yes" : "No"}</dd>
        <dt>Altered Content</dt><dd>${esc(p.altered_content_note || "Review before publishing")}</dd>
        <dt>Best Upload Window</dt><dd>${esc(p.best_upload_time_ist || "6–9 PM IST")}</dd>
        <dt>Cover Hook Text</dt>
        <dd class="av-dd-action">
          <strong>${esc(p.cover_text || "—")}</strong>
          ${p.cover_text ? `<button type="button" class="link-btn" id="avSendHookToThumbBtn">Send to Thumbnails →</button>` : ""}
        </dd>
      </dl>
    </div>
  `;

  avEl.seoResult.querySelectorAll("[data-copy-val]").forEach((btn) => {
    btn.addEventListener("click", () => copyText(btn.dataset.copyVal, btn));
  });
  const sendBtn = document.getElementById("avSendHookToThumbBtn");
  if (sendBtn && p.cover_text) {
    sendBtn.addEventListener("click", () => {
      avEl.thumbHeadline.value = p.cover_text.toUpperCase();
      setAvTab("thumbnails");
      showStatus("Cover hook sent to Thumbnails — click Render 3 Thumbnails!", "ok", 4000);
    });
  }
}

function renderSeoHistory() {
  if (!avState.seoPacks.length) {
    avEl.seoHistoryWrap.hidden = true;
    return;
  }
  avEl.seoHistoryWrap.hidden = false;
  avEl.seoHistoryList.innerHTML = avState.seoPacks
    .slice(0, 6)
    .map(
      (s) => `
      <button type="button" class="av-history-chip" data-seo-id="${s.id}">
        <strong>${esc(s.recommended_title)}</strong>
        <span>${esc(s.format_type)} · ${esc(s.language)} · ${esc(fmtRelDate(s.created_at))}</span>
      </button>`
    )
    .join("");
  avEl.seoHistoryList.querySelectorAll("[data-seo-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const rec = avState.seoPacks.find((x) => x.id === Number(btn.dataset.seoId));
      if (rec) {
        avState.currentSeo = rec;
        renderSeoPack(rec);
      }
    });
  });
}

async function generateSeoPack(opts = {}) {
  const script = avEl.scriptInput.value.trim();
  if (script.split(/\s+/).length < 5) {
    showStatus("Paste your video script first (at least 5 words).", "warn", 4000);
    return;
  }
  avEl.seoGenerateBtn.disabled = true;
  avEl.seoGenerateBtn.textContent = "Generating…";
  showStatus("Generating complete YouTube SEO & upload pack via AI…", "info");
  try {
    const res = await fetch("/api/after-video/seo-generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        script,
        channel_name: avEl.channelName.value.trim(),
        language: opts.language || avEl.language.value,
        format_type: avEl.formatType.value,
        backend: avState.backend,
        project_id: avState.projectId,
      }),
    });
    const rec = await res.json();
    if (!res.ok) throw new Error(rec.error || "SEO generation failed");
    avState.seoPacks.unshift(rec);
    avState.currentSeo = rec;
    renderSeoPack(rec);
    renderSeoHistory();
    renderShipCard();
    showStatus(`SEO pack ready via ${rec.model || rec.backend} (audit ${rec.pack?.seo_audit?.score ?? "?"}/100).`, "ok", 5000);
  } catch (err) {
    showStatus(`SEO error: ${err.message}`, "error");
  } finally {
    avEl.seoGenerateBtn.disabled = false;
    avEl.seoGenerateBtn.textContent = "Generate SEO Pack (AI)";
  }
}

/* ---------- TAB 3: ANALYTICS ---------- */
function renderYtSyncStatus() {
  avEl.ytSyncStatus.textContent = avState.settings?.youtube_configured
    ? "YouTube Data API connected — 1-click live stats sync ready."
    : "Manual snapshot mode (add a free YouTube Data API v3 key in API Settings for 1-click sync).";
}

function renderVideosList() {
  if (!avState.videos.length) {
    avEl.videoList.innerHTML = `<div class="av-empty">No videos tracked yet. Click <strong>+ Add</strong> after publishing a video to track real views, velocity, and reach plateau.</div>`;
    return;
  }
  avEl.videoList.innerHTML = avState.videos
    .map((v) => {
      const m = v.metrics || {};
      const sel = v.id === avState.selectedVideoId;
      return `
        <button type="button" class="av-video-item ${sel ? "active" : ""}" data-vid-id="${v.id}">
          <div class="av-video-item-top">
            <strong>${esc(v.title)}</strong>
            <span class="av-phase-dot phase-${esc(m.phase || "awaiting_data")}" title="${esc(m.phase_label || "")}"></span>
          </div>
          <div class="av-video-item-meta">
            <span>${fmtNum(m.latest_views)} views</span>
            <span>${esc(m.phase_label || "No data")}</span>
          </div>
        </button>`;
    })
    .join("");
  avEl.videoList.querySelectorAll("[data-vid-id]").forEach((btn) => {
    btn.addEventListener("click", () => {
      avState.selectedVideoId = Number(btn.dataset.vidId);
      renderVideosList();
      renderAnalyticsDetail();
    });
  });
}

function buildVelocitySvg(series) {
  if (!series || series.length === 0) {
    return `<div class="av-chart-empty">Log your first snapshot below to plot real view growth &amp; hourly velocity.</div>`;
  }
  const W = 720, H = 210, P = 36;
  const maxH = Math.max(1, ...series.map((s) => s.hours_from_pub));
  const maxV = Math.max(10, ...series.map((s) => s.views));
  const maxVph = Math.max(10, ...series.map((s) => s.vph));

  const x = (hrs) => P + (hrs / maxH) * (W - P * 2);
  const yV = (views) => H - P - (views / maxV) * (H - P * 1.6);
  const yR = (vph) => H - P - (vph / maxVph) * (H - P * 1.6);

  const viewPts = series.map((s) => `${x(s.hours_from_pub).toFixed(1)},${yV(s.views).toFixed(1)}`).join(" ");
  const areaPts = `${x(series[0].hours_from_pub).toFixed(1)},${H - P} ${viewPts} ${x(series[series.length - 1].hours_from_pub).toFixed(1)},${H - P}`;
  const vphPts = series.map((s) => `${x(s.hours_from_pub).toFixed(1)},${yR(s.vph).toFixed(1)}`).join(" ");

  const dots = series
    .map(
      (s) =>
        `<circle cx="${x(s.hours_from_pub).toFixed(1)}" cy="${yV(s.views).toFixed(1)}" r="4" fill="#0f62fe"><title>+${s.hours_from_pub}h: ${fmtNum(s.views)} views (${s.vph} views/hr)</title></circle>`
    )
    .join("");

  return `
    <svg viewBox="0 0 ${W} ${H}" class="av-chart-svg" role="img" aria-label="Views and hourly velocity chart">
      <line x1="${P}" y1="${H - P}" x2="${W - P}" y2="${H - P}" stroke="#dde2ea" stroke-width="1"/>
      <line x1="${P}" y1="${P * 0.6}" x2="${W - P}" y2="${P * 0.6}" stroke="#eef1f6" stroke-width="1"/>
      <polygon points="${areaPts}" fill="rgba(15,98,254,0.09)" />
      <polyline points="${viewPts}" fill="none" stroke="#0f62fe" stroke-width="2.4" stroke-linejoin="round"/>
      <polyline points="${vphPts}" fill="none" stroke="#c5a059" stroke-width="2" stroke-dasharray="5 4" stroke-linejoin="round"/>
      ${dots}
      <text x="${P}" y="${H - 12}" fill="#7b8394" font-size="11" font-family="JetBrains Mono, monospace">0h</text>
      <text x="${W - P}" y="${H - 12}" text-anchor="end" fill="#7b8394" font-size="11" font-family="JetBrains Mono, monospace">+${maxH.toFixed(1)}h</text>
      <text x="${P}" y="16" fill="#0f62fe" font-size="11" font-family="JetBrains Mono, monospace">— Views (max ${fmtNum(maxV)})</text>
      <text x="${W - P}" y="16" text-anchor="end" fill="#9a752e" font-size="11" font-family="JetBrains Mono, monospace">-- Velocity (peak ${maxVph.toFixed(0)}/hr)</text>
    </svg>`;
}

function renderAnalyticsDetail() {
  const video = avState.videos.find((v) => v.id === avState.selectedVideoId);
  if (!video) {
    avEl.analyticsDetail.innerHTML = `
      <div class="av-card av-empty-lg">
        <h3>Real Video Analytics &amp; Next-Upload Advisor</h3>
        <p>Track actual video stats over time (manually from YouTube Studio or via a free YouTube Data API v3 key). Once you log snapshots, the velocity analyzer detects when reach slows or stops and asks AI exactly when to upload your next video.</p>
      </div>`;
    return;
  }

  const m = video.metrics || {};
  const rep = video.latest_report;
  const rData = rep?.report || null;
  const verdict = rep?.verdict || m.baseline_verdict || "WAIT";
  const nextWindow = rep?.next_upload_window || m.baseline_next_upload || "Log snapshots to calculate";
  const series = m.series || [];
  const ins = avState.insights;
  const ytConnected = Boolean(avState.youtube?.connected);
  const ret = video.retention_report;
  const linkedSeo = avState.seoPacks.find((x) => x.id === video.seo_id);
  const linkedThumb = avState.thumbnails.find((x) => x.id === video.thumbnail_id);

  avEl.analyticsDetail.innerHTML = `
    <div class="av-card av-verdict-card verdict-${esc(verdict)}">
      <div class="av-verdict-left">
        <div class="av-verdict-badges">
          <span class="av-verdict-pill">${esc(verdict.replace("_", " "))}</span>
          <span class="av-phase-pill phase-${esc(m.phase || "awaiting_data")}">${esc(m.phase_label || "No snapshots")}</span>
          ${video.youtube_url ? `<a href="${esc(video.youtube_url)}" target="_blank" rel="noopener" class="link-btn">Open Video ↗</a>` : ""}
        </div>
        <h2>${esc(video.title)}</h2>
        <div class="av-next-window">Next upload: <strong>${esc(nextWindow)}</strong></div>
      </div>
      <div class="av-verdict-actions">
        ${video.youtube_id ? `<button type="button" class="btn-secondary av-compact-btn" id="avSyncYtBtn" ${avState.settings?.youtube_configured ? "" : 'title="Add YouTube Data API v3 key in API Settings"'}>Sync YouTube</button>` : ""}
        ${video.youtube_id && ytConnected ? `<button type="button" class="btn-secondary av-compact-btn" id="avSyncStudioBtn" title="YouTube Analytics API: avg view duration, avg view %, engaged views (lags 1-2 days)">Sync Studio Metrics</button>` : ""}
        <button type="button" class="btn-primary av-compact-btn" id="avRunAiBtn">Analyze with AI</button>
        <button type="button" class="btn-secondary av-compact-btn av-danger-btn" id="avDeleteVidBtn">Delete</button>
      </div>
    </div>

    <div class="av-kpi-row">
      <div class="av-kpi"><span>Views</span><strong>${fmtNum(m.latest_views)}</strong><small>${m.snapshot_count || 0} snapshot${m.snapshot_count === 1 ? "" : "s"}</small></div>
      <div class="av-kpi"><span>Current Velocity</span><strong>${m.latest_vph ?? 0}/hr</strong><small>Peak ${m.peak_vph ?? 0}/hr · decay ${m.velocity_decay_pct ?? 0}%</small></div>
      <div class="av-kpi"><span>Engagement</span><strong>${m.engagement_rate_pct ?? 0}%</strong><small>${fmtNum(m.latest_likes)} likes · ${fmtNum(m.latest_comments)} comments</small></div>
      <div class="av-kpi"><span>Age</span><strong>${m.hours_since_publish ?? 0}h</strong><small>${esc(video.format_type)} · pub ${esc(fmtRelDate(video.published_at))}</small></div>
    </div>

    <div class="av-card">
      <div class="av-card-head">
        <h3>Link What Shipped</h3>
        <span class="field-meta">Feeds channel learnings: which angle, layout &amp; template win</span>
      </div>
      <div class="av-link-grid">
        <label>Project
          <select id="avLinkProject"><option value="">—</option>${avState.projects.map((p) => `<option value="${esc(p.id)}" ${p.id === video.project_id ? "selected" : ""}>${esc(p.name)}</option>`).join("")}</select>
        </label>
        <label>SEO pack
          <select id="avLinkSeo"><option value="">—</option>${avState.seoPacks.map((x) => `<option value="${x.id}" ${x.id === video.seo_id ? "selected" : ""}>${esc(x.recommended_title)}</option>`).join("")}</select>
        </label>
        <label>Title that won
          <select id="avLinkTitle"></select>
        </label>
        <label>Thumbnail set
          <select id="avLinkThumb"><option value="">—</option>${avState.thumbnails.map((x) => `<option value="${x.id}" ${x.id === video.thumbnail_id ? "selected" : ""}>${esc(x.headline)} · ${esc(x.aspect_ratio)}</option>`).join("")}</select>
        </label>
        <label>Layout used
          <select id="avLinkVariant"><option value="">—</option>${["viral", "dossier", "impact"].map((k) => `<option value="${k}" ${k === video.thumbnail_variant ? "selected" : ""}>${k}</option>`).join("")}</select>
        </label>
        <button type="button" class="btn-primary av-compact-btn" id="avLinkSaveBtn">Save Links</button>
      </div>
      <p class="field-caption" style="margin-top:6px;">${video.title_angle ? `Angle: <strong>${esc(video.title_angle)}</strong> · ` : ""}${video.template_id ? `Template: <strong>${esc(video.template_id)}</strong> · ` : ""}${linkedSeo ? "SEO linked" : "No SEO pack linked"} · ${linkedThumb ? "thumbnail linked" : "no thumbnail linked"}</p>
    </div>

    <div class="av-card">
      <div class="av-card-head">
        <h3>Retention Drops → Beats</h3>
        <span class="field-meta">${ret ? `${ret.points.length} points · ${esc(ret.source)}${ret.mapped ? "" : " · link a project to map beats"}` : "Paste from YouTube Studio → Analytics → Audience retention"}</span>
      </div>
      ${
        ret && ret.drops.length
          ? `<div class="av-drop-list">${ret.drops
              .map(
                (d) => `<div class="av-drop"><span>${esc(d.at_label)}</span><strong>-${d.drop_pts} pts</strong><span>${d.beat_id ? `<b>${esc(d.beat_id)}</b> · ${esc(d.style || "")} · "${esc(d.headline || "")}" · <em>${esc((d.narration || "").slice(0, 90))}</em>` : "No beat mapped"}</span></div>`
              )
              .join("")}</div>`
          : ret
            ? `<p class="field-caption">No sharp drops (3+ points within 3s) in this curve.</p>`
            : ""
      }
      <textarea id="avRetText" class="text-input av-mono-box" rows="3" placeholder="One point per line: time retention%&#10;0:00 100&#10;0:05 82&#10;0:12 71   (m:ss, seconds, or 25% of video)" style="margin-top:10px;"></textarea>
      <div class="av-cta-strip" style="gap:8px;margin-top:8px;">
        <button type="button" class="btn-secondary av-compact-btn" id="avRetSaveBtn">Map Pasted Curve</button>
        ${video.youtube_id && ytConnected ? `<button type="button" class="btn-secondary av-compact-btn" id="avRetFetchBtn">Fetch Curve from YouTube</button>` : ""}
      </div>
    </div>

    ${
      ins
        ? `
    <div class="av-card">
      <div class="av-card-head">
        <h3>Channel Learnings</h3>
        <span class="field-meta">${ins.measured_24h}/${ins.video_count} videos with 24h data</span>
      </div>
      ${ins.prompt_lines?.length ? `<ul class="av-learn-list">${ins.prompt_lines.map((l) => `<li>${esc(l.replace(/^- /, ""))}</li>`).join("")}</ul>` : `<p class="field-caption">${esc(ins.needs || "Not enough linked data yet.")}</p>`}
      <p class="field-caption" style="margin-top:6px;">These lines are fed into SEO, thumbnail, analytics, and idea prompts automatically.</p>
    </div>`
        : ""
    }

    <div class="av-card">
      <div class="av-card-head">
        <h3>Views &amp; Reach Velocity Curve</h3>
        <span class="field-meta">Solid = total views · Dashed = views/hour</span>
      </div>
      ${buildVelocitySvg(series)}
    </div>

    ${
      rData
        ? `
      <div class="av-card av-ai-report">
        <div class="av-card-head">
          <h3>AI Growth &amp; Timing Diagnosis</h3>
          <span class="field-meta">${esc(rep.model || rep.backend)} · confidence: ${esc(rData.confidence || "medium")} · ${esc(fmtRelDate(rep.created_at))}</span>
        </div>
        <p class="av-report-lead"><strong>Reach status:</strong> ${esc(rData.reach_status || "")}</p>
        <p>${esc(rData.summary || "")}</p>
        <div class="av-report-cols">
          <div>
            <h4>What's Working</h4>
            <ul>${(rData.strengths || []).map((x) => `<li>${esc(x)}</li>`).join("") || "<li>Log more metrics (CTR, AVD) for deeper signals.</li>"}</ul>
          </div>
          <div>
            <h4>Improve Next Video</h4>
            <ul>${(rData.improvements || []).map((x) => `<li>${esc(x)}</li>`).join("") || "<li>Keep logging snapshots over 24–48 hours.</li>"}</ul>
          </div>
        </div>
        ${rData.retention_fixes?.length ? `<h4>Retention Fixes</h4><ul>${rData.retention_fixes.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>` : ""}
        ${rData.next_video_angle ? `<p class="av-next-angle"><strong>Next video angle:</strong> ${esc(rData.next_video_angle)}</p>` : ""}
      </div>`
        : ""
    }

    <div class="av-card">
      <div class="av-card-head">
        <h3>Log Real Snapshot</h3>
        <span class="field-meta">${
          ytConnected && video.youtube_id
            ? "Copy current numbers from YouTube Studio, or click Sync Studio Metrics above for CTR / Stayed % / AVD (1-2 day lag)"
            : "Copy current numbers from YouTube Studio"
        }</span>
      </div>
      <form id="avSnapshotForm" class="av-snap-form">
        <label><span>Views *</span><input type="number" min="0" id="avSnapViews" class="text-input" required value="${m.latest_views || 0}" /></label>
        <label><span>Likes</span><input type="number" min="0" id="avSnapLikes" class="text-input" value="${m.latest_likes || 0}" /></label>
        <label><span>Comments</span><input type="number" min="0" id="avSnapComments" class="text-input" value="${m.latest_comments || 0}" /></label>
        <label><span>CTR %</span><input type="number" step="0.1" min="0" max="100" id="avSnapCtr" class="text-input" placeholder="e.g. 6.4" value="${m.latest_ctr_pct ?? ""}" /></label>
        <label><span>Stayed % (Shorts)</span><input type="number" step="0.1" min="0" max="100" id="avSnapStayed" class="text-input" placeholder="e.g. 72" value="${m.latest_stayed_to_watch_pct ?? ""}" /></label>
        <label><span>Avg View Dur (s)</span><input type="number" step="0.1" min="0" id="avSnapAvd" class="text-input" placeholder="e.g. 31.5" value="${m.latest_avg_view_duration_sec ?? ""}" /></label>
        <div class="av-snap-submit">
          <button type="submit" class="btn-primary">Save Snapshot</button>
        </div>
      </form>
    </div>

    ${
      series.length
        ? `
      <div class="av-card">
        <h3>Snapshot History</h3>
        <div class="av-table-wrap">
          <table class="av-table">
            <thead><tr><th>Time</th><th>Age</th><th>Views</th><th>Δ Views</th><th>Views/hr</th><th>Likes</th><th>CTR / Stayed / AVD</th><th>Source</th></tr></thead>
            <tbody>
              ${[...series]
                .reverse()
                .map(
                  (s) => `
                  <tr>
                    <td>${esc(fmtRelDate(s.recorded_at))}</td>
                    <td>+${s.hours_from_pub}h</td>
                    <td><strong>${fmtNum(s.views)}</strong></td>
                    <td>+${fmtNum(s.delta_views)}</td>
                    <td>${s.vph}/hr</td>
                    <td>${fmtNum(s.likes)}</td>
                    <td>${s.ctr_pct != null ? s.ctr_pct + "%" : "—"} / ${s.stayed_to_watch_pct != null ? s.stayed_to_watch_pct + "%" : "—"} / ${s.avg_view_duration_sec != null ? s.avg_view_duration_sec + "s" : "—"}</td>
                    <td><span class="av-src-pill">${esc(s.source)}</span></td>
                  </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>`
        : ""
    }
  `;

  document.getElementById("avSnapshotForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const payload = {
        views: Number(document.getElementById("avSnapViews").value || 0),
        likes: Number(document.getElementById("avSnapLikes").value || 0),
        comments: Number(document.getElementById("avSnapComments").value || 0),
        ctr_pct: document.getElementById("avSnapCtr").value,
        stayed_to_watch_pct: document.getElementById("avSnapStayed").value,
        avg_view_duration_sec: document.getElementById("avSnapAvd").value,
      };
      const res = await fetch(`/api/after-video/videos/${video.id}/snapshot`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const updated = await res.json();
      if (!res.ok) throw new Error(updated.error || "Snapshot failed");
      replaceVideo(updated);
      showStatus("Snapshot logged! Velocity curve updated.", "ok", 3500);
    } catch (err) {
      showStatus(`Snapshot error: ${err.message}`, "error");
    }
  });

  document.getElementById("avSyncYtBtn")?.addEventListener("click", async () => {
    const btn = document.getElementById("avSyncYtBtn");
    btn.disabled = true;
    btn.textContent = "Syncing…";
    try {
      const res = await fetch(`/api/after-video/videos/${video.id}/sync-youtube`, { method: "POST" });
      const updated = await res.json();
      if (!res.ok) throw new Error(updated.error || "YouTube sync failed");
      replaceVideo(updated);
      showStatus("Synced live views, likes & comments from YouTube!", "ok", 4000);
    } catch (err) {
      showStatus(`YouTube sync: ${err.message}`, "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Sync YouTube";
    }
  });

  const linkSeoSel = document.getElementById("avLinkSeo");
  const linkTitleSel = document.getElementById("avLinkTitle");
  const fillTitles = () => {
    const pack = avState.seoPacks.find((x) => x.id === Number(linkSeoSel.value));
    const titles = pack ? (pack.pack.title_options || []).map((o) => o.title) : [];
    linkTitleSel.innerHTML = `<option value="">(keep: ${esc(video.title)})</option>` + titles.map((t) => `<option value="${esc(t)}" ${t === video.title ? "selected" : ""}>${esc(t)}</option>`).join("");
  };
  fillTitles();
  linkSeoSel?.addEventListener("change", fillTitles);
  document.getElementById("avLinkThumb")?.addEventListener("change", (e) => {
    const th = avState.thumbnails.find((x) => x.id === Number(e.target.value));
    if (th?.chosen_variant) document.getElementById("avLinkVariant").value = th.chosen_variant;
  });
  document.getElementById("avLinkSaveBtn")?.addEventListener("click", async () => {
    try {
      const body = {
        project_id: document.getElementById("avLinkProject").value,
        seo_id: linkSeoSel.value || null,
        thumbnail_id: document.getElementById("avLinkThumb").value || null,
        thumbnail_variant: document.getElementById("avLinkVariant").value,
      };
      if (linkTitleSel.value) body.title = linkTitleSel.value;
      const updated = await postJson(`/api/after-video/videos/${video.id}/link`, body);
      replaceVideo(updated);
      await refreshInsights();
      showStatus("Linked. Channel learnings will use this video once it has 24h of data.", "ok", 4000);
    } catch (err) {
      showStatus(`Link error: ${err.message}`, "error");
    }
  });
  document.getElementById("avRetSaveBtn")?.addEventListener("click", async () => {
    try {
      const updated = await postJson(`/api/after-video/videos/${video.id}/retention`, { text: document.getElementById("avRetText").value });
      replaceVideo(updated);
      showStatus(`Mapped ${updated.retention_report?.drops?.length || 0} retention drop(s) to beats.`, "ok", 4000);
    } catch (err) {
      showStatus(`Retention: ${err.message}`, "error");
    }
  });
  document.getElementById("avRetFetchBtn")?.addEventListener("click", async (e) => {
    e.target.disabled = true;
    try {
      const updated = await postJson(`/api/after-video/videos/${video.id}/retention`, { source: "youtube" });
      replaceVideo(updated);
      showStatus("Fetched the retention curve from YouTube Analytics.", "ok", 4000);
    } catch (err) {
      showStatus(`Retention: ${err.message}`, "error");
      e.target.disabled = false;
    }
  });
  document.getElementById("avSyncStudioBtn")?.addEventListener("click", async (e) => {
    const btn = e.target;
    btn.disabled = true;
    btn.textContent = "Syncing…";
    try {
      const updated = await postJson(`/api/after-video/videos/${video.id}/sync-analytics`, {});
      replaceVideo(updated);
      const got = [
        updated.metrics?.latest_ctr_pct != null && `CTR ${updated.metrics.latest_ctr_pct}%`,
        updated.metrics?.latest_stayed_to_watch_pct != null && `stayed ${updated.metrics.latest_stayed_to_watch_pct}%`,
        updated.metrics?.latest_avg_view_duration_sec != null && `AVD ${updated.metrics.latest_avg_view_duration_sec}s`,
      ].filter(Boolean).join(" · ");
      showStatus(`Synced Studio metrics${got ? `: ${got}` : ""}. ${(updated.analytics_notes || []).join(" ")}`, "ok", 7000);
    } catch (err) {
      showStatus(`Studio sync: ${err.message}`, "error");
      btn.disabled = false;
      btn.textContent = "Sync Studio Metrics";
    }
  });

  document.getElementById("avRunAiBtn")?.addEventListener("click", async () => {
    const btn = document.getElementById("avRunAiBtn");
    btn.disabled = true;
    btn.textContent = "Analyzing…";
    showStatus("Analyzing real reach velocity & next-upload window via AI…", "info");
    try {
      const res = await fetch(`/api/after-video/videos/${video.id}/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ backend: avState.backend }),
      });
      const updated = await res.json();
      if (!res.ok) throw new Error(updated.error || "AI analysis failed");
      replaceVideo(updated);
      showStatus(`AI timing verdict ready: ${updated.latest_report?.verdict} — ${updated.latest_report?.next_upload_window}`, "ok", 6000);
    } catch (err) {
      showStatus(`Analysis error: ${err.message}`, "error");
    } finally {
      btn.disabled = false;
      btn.textContent = "Analyze with AI";
    }
  });

  document.getElementById("avDeleteVidBtn")?.addEventListener("click", async () => {
    if (!window.confirm(`Remove "${video.title}" and its snapshots?`)) return;
    const res = await fetch(`/api/after-video/videos/${video.id}`, { method: "DELETE" });
    if (res.ok) {
      avState.videos = avState.videos.filter((x) => x.id !== video.id);
      avState.selectedVideoId = avState.videos[0]?.id || null;
      renderVideosList();
      renderAnalyticsDetail();
    }
  });
}

async function refreshInsights() {
  try {
    const res = await fetch("/api/after-video/insights");
    if (res.ok) avState.insights = await res.json();
  } catch {
    /* keep last insights */
  }
}

/* ---------- SHIP: A/B PACK, UPLOAD, PLATFORM CUTS ---------- */
function renderShipCard() {
  const d = avState.projectDetail;
  const th = avState.currentThumb;
  avEl.shipCard.hidden = false;
  avEl.shipMeta.textContent = d
    ? `Linked project: ${d.name}${d.video_rel ? "" : " (not rendered yet)"}`
    : "Link a project in the script bar to enable upload and platform cuts";
  avEl.upThumb.innerHTML = `<option value="">No custom thumbnail</option>` + (th?.files || [])
    .map((f) => `<option value="${esc(f.key)}" ${th.chosen_variant === f.key ? "selected" : ""}>${esc(f.label)}</option>`)
    .join("");
  const yt = avState.youtube || {};
  avEl.uploadBtn.disabled = !(d?.video_rel && avState.currentSeo && yt.connected);
  avEl.uploadBtn.title = !yt.connected ? "Connect YouTube in API Settings first" : !d?.video_rel ? "Link a rendered project" : !avState.currentSeo ? "Generate an SEO pack first" : "";
  if (!avEl.uploadStatus.dataset.busy) {
    avEl.uploadStatus.textContent = yt.connected ? `Connected: ${yt.channel?.title || "YouTube"}. Uploads default to Private.` : "Connect YouTube in API Settings (OAuth) to upload directly.";
  }
  avEl.platformBtn.disabled = !d?.has_timeline;
  avEl.abPackBtn.disabled = !(th || avState.currentSeo);
}

async function downloadAbPack() {
  try {
    const res = await fetch("/api/after-video/ab-pack", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ thumbnail_id: avState.currentThumb?.id, seo_id: avState.currentSeo?.id }),
    });
    if (!res.ok) throw new Error((await res.json()).error || "A/B pack failed");
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `ab-test-pack-${avState.currentThumb?.id || avState.currentSeo?.id}.zip`;
    a.click();
    URL.revokeObjectURL(a.href);
    showStatus("A/B pack downloaded. Upload it in YouTube Studio → Test & Compare, then record the winner in Analytics → Link What Shipped.", "ok", 7000);
  } catch (err) {
    showStatus(`A/B pack: ${err.message}`, "error");
  }
}

async function uploadToYouTube() {
  const d = avState.projectDetail;
  const seo = avState.currentSeo;
  if (!d || !seo) return;
  const privacy = avEl.upPrivacy.value;
  const when = avEl.upPublishAt.value ? new Date(avEl.upPublishAt.value).toISOString() : "";
  const confirmMsg = `Upload "${seo.recommended_title}" to ${avState.youtube?.channel?.title || "YouTube"} as ${when ? `scheduled (${fmtDateTime(when)})` : privacy.toUpperCase()}?`;
  if (!window.confirm(confirmMsg)) return;
  avEl.uploadBtn.disabled = true;
  avEl.uploadStatus.dataset.busy = "1";
  try {
    const { task_id } = await postJson("/api/after-video/upload", {
      project_id: d.id,
      seo_id: seo.id,
      thumbnail_id: avEl.upThumb.value ? avState.currentThumb?.id : null,
      thumbnail_variant: avEl.upThumb.value,
      privacy,
      publish_at: when,
      synthetic_media: avEl.upSynthetic.checked,
    });
    const t = await pollTask(task_id, (tk) => {
      avEl.uploadStatus.innerHTML = `<div class="av-progress"><span style="width:${tk.pct}%"></span></div>${esc(tk.message)}`;
    });
    if (t.status !== "done") throw new Error(t.error || "Upload failed");
    const r = t.result;
    avEl.uploadStatus.innerHTML = `Uploaded: <a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.url)}</a> (${esc(r.privacy)})${r.warnings?.length ? `<br />${esc(r.warnings.join(" "))}` : ""}`;
    await loadAfterVideoState();
    showStatus("Uploaded and added to Analytics tracking with all links set.", "ok", 6000);
  } catch (err) {
    avEl.uploadStatus.textContent = `Upload error: ${err.message}`;
  } finally {
    delete avEl.uploadStatus.dataset.busy;
    renderShipCard();
  }
}

async function exportPlatforms() {
  const d = avState.projectDetail;
  if (!d) return;
  const platforms = [avEl.platReels.checked && "reels", avEl.platTiktok.checked && "tiktok"].filter(Boolean);
  if (!platforms.length) {
    showStatus("Pick Reels and/or TikTok.", "warn", 3000);
    return;
  }
  avEl.platformBtn.disabled = true;
  try {
    const { task_id, warnings } = await postJson("/api/after-video/platform-export", { project_id: d.id, platforms, seo_id: avState.currentSeo?.project_id === d.id ? avState.currentSeo.id : null });
    const warnTxt = Object.values(warnings || {}).flat().join(" ");
    const t = await pollTask(task_id, (tk) => {
      avEl.platformOut.innerHTML = `<div class="av-progress"><span style="width:${tk.pct}%"></span></div><p class="field-caption">${esc(tk.message)} (re-render takes a few minutes)</p>${warnTxt ? `<p class="av-inline-warn">${esc(warnTxt)}</p>` : ""}`;
    });
    if (t.status !== "done") throw new Error(t.error || "Export failed");
    avEl.platformOut.innerHTML = (t.result.outputs || [])
      .map(
        (o) => `<div class="av-platform-item"><strong>${esc(o.name)}</strong> · <a href="${esc(o.video_url)}" download>Download MP4</a>
          ${o.warnings?.length ? `<div class="av-inline-warn">${esc(o.warnings.join(" "))}</div>` : ""}
          <textarea class="text-input av-mono-box" rows="4" readonly>${esc(o.caption)}</textarea>
          <button type="button" class="link-btn" data-copy-val="${esc(o.caption)}">Copy caption</button></div>`
      )
      .join("");
    avEl.platformOut.querySelectorAll("[data-copy-val]").forEach((b) => b.addEventListener("click", () => copyText(b.dataset.copyVal, b)));
  } catch (err) {
    avEl.platformOut.innerHTML = `<p class="av-inline-warn">${esc(err.message)}</p>`;
  } finally {
    avEl.platformBtn.disabled = false;
  }
}

/* ---------- TAB 4: PLANNER ---------- */
const IDEA_STATUSES = ["idea", "scripted", "produced", "published", "dropped"];

async function loadPlanner() {
  try {
    const res = await fetch("/api/after-video/ideas");
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Could not load ideas");
    avState.ideas = data.ideas || [];
    avState.nextSlot = data.next_slot || null;
    renderPlanner();
  } catch (err) {
    showStatus(`Planner: ${err.message}`, "error");
  }
}

function renderPlanner() {
  const slot = avState.nextSlot;
  avEl.nextSlot.innerHTML = slot?.at ? `<strong>${esc(fmtDateTime(slot.at))}</strong>${esc(slot.reason)}` : esc(slot?.reason || "Track a published video to get a schedule suggestion.");
  if (!avState.ideas.length) {
    avEl.ideaList.innerHTML = `<div class="av-empty">No ideas queued yet. Add one, or let AI suggest topics you haven't covered.</div>`;
    return;
  }
  avEl.ideaList.innerHTML = avState.ideas
    .map(
      (i) => `
      <div class="av-idea-row ${i.status === "dropped" ? "is-dropped" : ""}">
        <div><strong>${esc(i.title)}</strong><small>${i.planned_at ? `Planned ${esc(fmtDateTime(i.planned_at))} · ` : ""}${esc(i.source)}${i.notes ? ` · ${esc(i.notes)}` : ""}</small></div>
        <select data-idea-status="${i.id}">${IDEA_STATUSES.map((st) => `<option value="${st}" ${st === i.status ? "selected" : ""}>${st}</option>`).join("")}</select>
        <button type="button" class="link-btn" data-idea-del="${i.id}" title="Delete idea">✕</button>
      </div>`
    )
    .join("");
  avEl.ideaList.querySelectorAll("[data-idea-status]").forEach((sel) => {
    sel.addEventListener("change", async () => {
      try {
        await postJson(`/api/after-video/ideas/${sel.dataset.ideaStatus}`, { status: sel.value });
        await loadPlanner();
      } catch (err) {
        showStatus(`Idea update: ${err.message}`, "error");
      }
    });
  });
  avEl.ideaList.querySelectorAll("[data-idea-del]").forEach((b) => {
    b.addEventListener("click", async () => {
      await fetch(`/api/after-video/ideas/${b.dataset.ideaDel}`, { method: "DELETE" });
      await loadPlanner();
    });
  });
}

async function addIdea(title, notes = "", plannedAt = "") {
  const rec = await postJson("/api/after-video/ideas", { title, notes, planned_at: plannedAt });
  avEl.ideaDupNote.textContent = rec.similar_to?.length ? `Heads up: close to "${rec.similar_to.join('", "')}".` : "";
  await loadPlanner();
  return rec;
}

async function suggestIdeas() {
  avEl.ideaSuggestBtn.disabled = true;
  avEl.ideaSuggestBtn.textContent = "Thinking…";
  try {
    const data = await postJson("/api/after-video/ideas/suggest", { backend: avState.backend, channel_name: avEl.channelName.value.trim() });
    const ideas = data.ideas || [];
    avEl.ideaSuggestions.innerHTML = ideas.length
      ? ideas
          .map(
            (i, idx) => `
        <div class="av-idea-row">
          <div><strong>${esc(i.title)}</strong><small>Hook: ${esc(i.hook)}</small><small>${esc(i.why)}</small>
            ${i.similar_to?.length ? `<small style="color:var(--warn);">Similar to: ${esc(i.similar_to.join(", "))}</small>` : ""}</div>
          <span></span>
          <button type="button" class="btn-secondary av-mini-copy" data-suggest-add="${idx}">Add</button>
        </div>`
          )
          .join("")
      : `<p class="field-caption">No suggestions returned.</p>`;
    avEl.ideaSuggestions.querySelectorAll("[data-suggest-add]").forEach((b) => {
      b.addEventListener("click", async () => {
        const i = ideas[Number(b.dataset.suggestAdd)];
        await addIdea(i.title, `Hook: ${i.hook}`);
        b.disabled = true;
        b.textContent = "Added";
      });
    });
  } catch (err) {
    showStatus(`Idea suggestions: ${err.message}`, "error");
  } finally {
    avEl.ideaSuggestBtn.disabled = false;
    avEl.ideaSuggestBtn.textContent = "✨ Suggest Ideas (AI)";
  }
}

function replaceVideo(updated) {
  const idx = avState.videos.findIndex((x) => x.id === updated.id);
  if (idx >= 0) avState.videos[idx] = updated;
  else avState.videos.unshift(updated);
  renderVideosList();
  renderAnalyticsDetail();
}

function bindAfterVideo() {
  avEl.appModeSeg?.querySelectorAll(".seg-btn").forEach((b) => {
    b.addEventListener("click", () => setAppMode(b.dataset.appMode));
  });
  avEl.backBtn?.addEventListener("click", () => setAppMode("studio"));
  avEl.openSettingsBtn?.addEventListener("click", () => document.getElementById("openSettingsBtn")?.click());
  avEl.tabSeg?.querySelectorAll(".seg-btn").forEach((b) => {
    b.addEventListener("click", () => setAvTab(b.dataset.avTab));
  });
  avEl.backendSelect?.addEventListener("change", () => {
    avState.backend = avEl.backendSelect.value;
  });

  avEl.scriptInput?.addEventListener("input", updateScriptMeta);
  avEl.pullScriptBtn?.addEventListener("click", () => {
    const s = document.getElementById("scriptInput")?.value?.trim() || "";
    if (!s) {
      showStatus("No script found in Studio yet.", "warn", 3000);
      return;
    }
    avEl.scriptInput.value = s;
    updateScriptMeta();
    showStatus("Pulled script from Studio.", "ok", 2500);
  });

  avEl.projectSelect?.addEventListener("change", () => selectProject(avEl.projectSelect.value));
  avEl.seoEnglishBtn?.addEventListener("click", () => generateSeoPack({ language: "English" }));
  avEl.abPackBtn?.addEventListener("click", downloadAbPack);
  avEl.uploadBtn?.addEventListener("click", uploadToYouTube);
  avEl.platformBtn?.addEventListener("click", exportPlatforms);
  avEl.ideaSuggestBtn?.addEventListener("click", suggestIdeas);
  avEl.ideaForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const planned = avEl.ideaPlanned.value ? new Date(avEl.ideaPlanned.value).toISOString() : "";
      await addIdea(avEl.ideaTitle.value.trim(), "", planned);
      avEl.ideaForm.reset();
    } catch (err) {
      showStatus(`Add idea: ${err.message}`, "error");
    }
  });

  avEl.thumbAiBtn?.addEventListener("click", generateThumbConcept);
  avEl.thumbAiSceneBtn?.addEventListener("click", generateAiScene);
  avEl.thumbRenderBtn?.addEventListener("click", renderThumbnails);
  avEl.photoSearchBtn?.addEventListener("click", () => searchArchivalPhotos());
  avEl.photoQuery?.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      searchArchivalPhotos();
    }
  });
  avEl.thumbScrim?.addEventListener("input", () => {
    if (avEl.thumbScrimVal) avEl.thumbScrimVal.textContent = `${Math.round(Number(avEl.thumbScrim.value) * 100)}%`;
  });
  avEl.safeZoneChk?.addEventListener("change", () => {
    avEl.thumbGrid.classList.toggle("show-safe-zone", avEl.safeZoneChk.checked);
  });
  avEl.mobilePreviewChk?.addEventListener("change", () => {
    avEl.thumbGrid.classList.toggle("is-mobile-preview", avEl.mobilePreviewChk.checked);
  });
  avEl.thumbBgBtn?.addEventListener("click", () => avEl.thumbBgInput.click());
  avEl.thumbBgInput?.addEventListener("change", (e) => uploadThumbBg(e.target.files?.[0]));
  avEl.thumbBgClearBtn?.addEventListener("click", () => {
    avState.bgFilename = "";
    avEl.thumbBgInput.value = "";
    avEl.thumbBgLabel.textContent = "Editorial dark gradient";
    avEl.thumbBgClearBtn.hidden = true;
  });

  document.querySelectorAll("[data-copy-target]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.copyTarget);
      if (target) copyText(target.value || target.textContent || "", btn);
    });
  });

  avEl.seoGenerateBtn?.addEventListener("click", () => generateSeoPack());
  avEl.seoCopyAllBtn?.addEventListener("click", () => {
    if (avState.currentSeo) copyText(buildFullSeoText(avState.currentSeo), avEl.seoCopyAllBtn);
  });
  avEl.seoExportJsonBtn?.addEventListener("click", () => {
    if (!avState.currentSeo) return;
    const blob = new Blob([JSON.stringify(avState.currentSeo, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `seo-pack-${avState.currentSeo.id || "draft"}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  });

  avEl.toggleAddVideoBtn?.addEventListener("click", () => {
    avEl.addVideoForm.hidden = !avEl.addVideoForm.hidden;
    if (!avEl.vidPublished.value) {
      const now = new Date();
      now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
      avEl.vidPublished.value = now.toISOString().slice(0, 16);
    }
  });
  avEl.cancelAddVideoBtn?.addEventListener("click", () => {
    avEl.addVideoForm.hidden = true;
  });
  avEl.addVideoForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const pubVal = avEl.vidPublished.value ? new Date(avEl.vidPublished.value).toISOString() : "";
      const res = await fetch("/api/after-video/videos", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: avEl.vidTitle.value.trim(),
          youtube_url: avEl.vidUrl.value.trim(),
          format_type: avEl.vidFormat.value,
          published_at: pubVal,
          ...(avState.projectId
            ? {
                project_id: avState.projectId,
                seo_id: avState.currentSeo?.project_id === avState.projectId ? avState.currentSeo.id : undefined,
                thumbnail_id: avState.currentThumb?.project_id === avState.projectId ? avState.currentThumb.id : undefined,
              }
            : {}),
        }),
      });
      const vid = await res.json();
      if (!res.ok) throw new Error(vid.error || "Failed to add video");
      avState.videos.unshift(vid);
      avState.selectedVideoId = vid.id;
      avEl.addVideoForm.reset();
      avEl.addVideoForm.hidden = true;
      renderVideosList();
      renderAnalyticsDetail();
      showStatus("Video added! Log your first snapshot or click Sync YouTube.", "ok", 4000);
    } catch (err) {
      showStatus(`Add video error: ${err.message}`, "error");
    }
  });
  document.addEventListener("studio-settings-saved", () => {
    if (!avEl.afterVideoShell.hidden) loadAfterVideoState();
  });
}

bindAfterVideo();
