/* After Video Workspace: 1. Thumbnails -> 2. SEO -> 3. Analytics */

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
  return dt.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

function fmtNum(n) {
  return Number(n || 0).toLocaleString();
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
  avEl.sharedScriptCard.hidden = tab === "analytics";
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
    avState.loaded = true;

    populateBackends();
    renderPresets();
    renderThumbHistory();
    renderSeoHistory();
    renderVideosList();
    renderYtSyncStatus();

    avEl.brandLogoNote.textContent = avState.brandLogoReady
      ? "Logo ready (~/.kinetic-studio/brand_logo.png)"
      : "No logo file yet — skipped automatically";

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
  } catch (err) {
    showStatus(`Could not load After Video data: ${err.message}`, "error");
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

function renderThumbSet(rec) {
  if (!rec || !Array.isArray(rec.files)) return;
  avEl.thumbGalleryMeta.textContent = `${rec.aspect_ratio} · ${rec.headline}`;
  avEl.thumbGrid.innerHTML = rec.files
    .map(
      (f) => `
      <figure class="av-thumb-item ${rec.aspect_ratio === "9:16" ? "is-vert" : "is-wide"}">
        <img src="${esc(f.url)}?t=${Date.now()}" alt="${esc(f.label)}" loading="lazy" data-zoom="${esc(f.url)}" />
        <figcaption>
          <span>${esc(f.label)} <small>${f.width}×${f.height}</small></span>
          <a class="btn-secondary av-dl-btn" href="${esc(f.url)}" download="${esc(f.filename)}">Download PNG</a>
        </figcaption>
      </figure>`
    )
    .join("");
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
  const titleOpts = Array.isArray(p.title_options) && p.title_options.length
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
            return `
              <div class="av-title-row ${isRec ? "is-rec" : ""}">
                <div>
                  ${isRec ? '<span class="av-badge">BEST PICK</span>' : ""}
                  ${angle ? `<span class="av-tag-chip" style="margin-right:6px;padding:1px 6px;font-size:10px;">${esc(angle)}</span>` : ""}
                  <strong>${esc(t)}</strong>
                  <span class="av-char">${t.length}/100</span>
                  <div class="field-caption" style="margin-top:2px;">Mobile preview: <code>${esc(t.slice(0, 38))}${t.length > 38 ? "…" : ""}</code></div>
                </div>
                <button type="button" class="btn-secondary av-mini-copy" data-copy-val="${esc(t)}">Copy</button>
              </div>`;
          })
          .join("")}
      </div>
      ${p.recommended_reason ? `<p class="field-caption" style="margin-top:8px;"><strong>Why:</strong> ${esc(p.recommended_reason)}</p>` : ""}
      ${p.hook_note ? `<p class="field-caption" style="margin-top:4px;"><strong>Opening hook check:</strong> ${esc(p.hook_note)}</p>` : ""}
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

async function generateSeoPack() {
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
        language: avEl.language.value,
        format_type: avEl.formatType.value,
        backend: avState.backend,
      }),
    });
    const rec = await res.json();
    if (!res.ok) throw new Error(rec.error || "SEO generation failed");
    avState.seoPacks.unshift(rec);
    avState.currentSeo = rec;
    renderSeoPack(rec);
    renderSeoHistory();
    showStatus(`SEO pack ready via ${rec.model || rec.backend}! Every field has a 1-click Copy button.`, "ok", 5000);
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
        ${rData.next_video_angle ? `<p class="av-next-angle"><strong>Next video angle:</strong> ${esc(rData.next_video_angle)}</p>` : ""}
      </div>`
        : ""
    }

    <div class="av-card">
      <div class="av-card-head">
        <h3>Log Real Snapshot</h3>
        <span class="field-meta">Copy current numbers from YouTube Studio</span>
      </div>
      <form id="avSnapshotForm" class="av-snap-form">
        <label><span>Views *</span><input type="number" min="0" id="avSnapViews" class="text-input" required value="${m.latest_views || 0}" /></label>
        <label><span>Likes</span><input type="number" min="0" id="avSnapLikes" class="text-input" value="${m.latest_likes || 0}" /></label>
        <label><span>Comments</span><input type="number" min="0" id="avSnapComments" class="text-input" value="${m.latest_comments || 0}" /></label>
        <label><span>CTR %</span><input type="number" step="0.1" min="0" max="100" id="avSnapCtr" class="text-input" placeholder="e.g. 6.4" /></label>
        <label><span>Stayed % (Shorts)</span><input type="number" step="0.1" min="0" max="100" id="avSnapStayed" class="text-input" placeholder="e.g. 72" /></label>
        <label><span>Avg View Dur (s)</span><input type="number" step="0.1" min="0" id="avSnapAvd" class="text-input" placeholder="e.g. 31.5" /></label>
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

  avEl.seoGenerateBtn?.addEventListener("click", generateSeoPack);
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
