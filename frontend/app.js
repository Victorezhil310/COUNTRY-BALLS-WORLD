// Country World AI Shorts Studio Frontend (Vanilla ESM — Hybrid Backend + Live Browser Studio)
import { idbDeleteProject, idbListProjects, runBrowserProduction } from "./studio_engine.js?v=1.3.0";

const state = {
  browserMode: false,
  settings: {
    resolution: "1080p",
    fps: 60,
    duration_target: 30,
    codec: "h264",
    auto_download: true,
    infinite_loop: false,
    auto_upload: false,
    youtube_visibility: "private",
    dub_languages: [],
    tts_preference: "auto",
    music_preference: "auto",
    enable_ai_backdrops: true,
  },
  capabilities: null,
  projects: [],
  activeJobId: null,
  activePollTimer: null,
};

const qs = (sel) => document.querySelector(sel);

function notify(msg, isError = false) {
  const region = qs("#toast-region");
  const live = qs("#sr-live");
  if (live) live.textContent = msg;

  const toast = document.createElement("div");
  toast.setAttribute("popover", "manual");
  toast.className = `toast ${isError ? "toast-error" : ""}`;

  const span = document.createElement("span");
  span.textContent = msg;
  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "btn-icon";
  closeBtn.textContent = "✕";
  closeBtn.setAttribute("aria-label", "Dismiss notification");
  closeBtn.addEventListener("click", () => {
    try { toast.hidePopover?.(); } catch {}
    toast.remove();
  });

  toast.append(span, closeBtn);
  region.appendChild(toast);
  try { toast.showPopover?.(); } catch {}
  setTimeout(() => {
    if (!toast.matches(":focus-within")) {
      try { toast.hidePopover?.(); } catch {}
      toast.remove();
    }
  }, 5500);
}

async function api(url, opts = {}) {
  const res = await fetch(url, opts);
  const isJson = (res.headers.get("content-type") || "").includes("application/json");
  const body = isJson ? await res.json() : await res.text();
  if (!res.ok) {
    throw new Error(body?.detail || body || `HTTP ${res.status}`);
  }
  return body;
}

function formatDuration(sec) {
  const s = Number(sec) || 30;
  if (s < 60) return `${s}s`;
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return rem === 0 ? `${m}m` : `${m}m ${rem}s`;
}

function syncControlsUI() {
  for (const group of document.querySelectorAll(".segmented[data-setting]")) {
    const key = group.dataset.setting;
    const curVal = String(state.settings[key]);
    for (const btn of group.querySelectorAll("button")) {
      const active = btn.dataset.value === curVal;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-checked", active ? "true" : "false");
    }
  }
  const durVal = Number(state.settings.duration_target || 30);
  qs("#dur-slider").value = String(durVal);
  qs("#dur-readout").textContent = formatDuration(durVal);
  qs("#auto-download-toggle").checked = state.settings.auto_download !== false;
  qs("#infinite-loop-toggle").checked = Boolean(state.settings.infinite_loop);
  qs("#auto-upload-toggle").checked = Boolean(state.settings.auto_upload);
  qs("#vis-indicator").textContent = String(state.settings.youtube_visibility || "private").toUpperCase();
  qs("#loop-banner").hidden = !Boolean(state.settings.infinite_loop);
}

function triggerFileDownload(url, filename = "") {
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

function renderCapabilities() {
  const caps = state.capabilities;
  if (!caps) return;

  const gemPill = qs("#gemini-pill");
  const generateBtn = qs("#generate-btn");
  if (caps.generation_available === false) {
    gemPill.textContent = "Vercel UI Preview — Rendering Unavailable";
    gemPill.className = "status-pill status-warn";
    qs("#brand-sub").textContent = "Studio UI Preview";
    qs("#deployment-eyebrow").textContent = "STUDIO UI PREVIEW • RENDERER DISABLED";
    qs("#hero-heading").textContent = "Studio Preview — Rendering Disabled";
    qs("#hero-description").textContent =
      "This Vercel deployment provides the studio interface only. Video generation and persistent project storage require a dedicated backend.";
    qs("#deployment-notice").textContent =
      `${caps.generation_message} Studio settings and secrets use temporary storage and may not persist.`;
    qs("#deployment-notice").hidden = false;
    qs("#gemini-key-status").textContent = "AI generation is unavailable on this Vercel UI deployment.";
    qs("#auto-badges").hidden = true;
    qs("#auto-toggles").hidden = true;
    qs("#library-heading").textContent = "Project Library — Preview";
    qs("#library-description").textContent =
      "Video projects are generated and stored by a persistent backend, which is not connected to this preview.";
    qs("#library-empty-message").textContent =
      "No generated videos are available in this Vercel UI preview.";
    generateBtn.disabled = true;
    generateBtn.title = caps.generation_message;
    generateBtn.querySelector(".btn-generate-label").textContent = "RENDERING UNAVAILABLE";
    generateBtn.querySelector(".btn-generate-sub").textContent = "Use a persistent render backend to generate videos.";
  } else if (caps.public_mode) {
    const limits = caps.public_generation_limits;
    gemPill.textContent = "Public Studio — Rate Limited";
    gemPill.className = "status-pill status-warn";
    qs("#deployment-notice").textContent =
      `Public limits: ${limits.jobs_per_ip_per_24h} videos per network per 24 hours, ${limits.jobs_total_per_24h} total per 24 hours, and ${limits.max_queued_or_running} queued or running. Maximum ${limits.max_duration_sec}s, ${limits.resolutions.join("/")} and ${limits.fps.join("/")} FPS. Projects are visible to all visitors; account integrations and paid AI are disabled.`;
    qs("#deployment-notice").hidden = false;
    qs("#auto-badges").hidden = true;
    qs("#auto-toggles").hidden = true;
    qs("#account-integrations").hidden = true;
    qs("#youtube-integrations").hidden = true;
    qs("#advanced-generation-settings").hidden = true;
    qs("#dubbing-settings").hidden = true;
    qs("#library-heading").textContent = "Public Project Library";
    qs("#library-description").textContent = "Generated projects and media are visible to all site visitors.";
    qs("#library-empty-message").textContent = "No public videos have been generated yet.";

    for (const [setting, allowed] of [
      ["resolution", limits.resolutions],
      ["fps", limits.fps],
    ]) {
      const allowedValues = new Set(allowed.map(String));
      for (const button of document.querySelectorAll(`.segmented[data-setting="${setting}"] button`)) {
        button.disabled = !allowedValues.has(button.dataset.value);
      }
    }
    const durationSlider = qs("#dur-slider");
    durationSlider.max = String(limits.max_duration_sec);
    for (const button of document.querySelectorAll('.segmented[data-setting="duration_target"] button')) {
      button.disabled = Number(button.dataset.value) > limits.max_duration_sec;
    }
  } else if (caps.gemini_configured) {
    gemPill.textContent = `Gemini + Built-in Ready (${caps.gemini_key_masked})`;
    gemPill.className = "status-pill status-ok";
    qs("#gemini-key-status").textContent = `Configured on backend (${caps.gemini_key_masked}).`;
  } else {
    gemPill.textContent = "Built-in AI Ready (No Key Needed)";
    gemPill.className = "status-pill status-ok";
    qs("#gemini-key-status").textContent = "No API key needed — Built-in AI Story, Maps, Neural Voice & Procedural Audio are ready! (Optional: add GEMINI_API_KEY for Gemini LLM/Lyria upgrades.)";
  }

  const yt = caps.youtube_live || {};
  const ytPill = qs("#youtube-pill");
  const ytDetail = qs("#yt-conn-detail");
  const ytDisconnect = qs("#yt-disconnect-btn");
  if (yt.connected) {
    const cname = yt.channel?.title || "Connected Channel";
    ytPill.textContent = `YouTube: ${cname}`;
    ytPill.className = "status-pill status-ok";
    ytDetail.textContent = `Connected to channel: ${cname}`;
    ytDisconnect.hidden = false;
  } else if (yt.client_secrets_configured) {
    ytPill.textContent = "YouTube OAuth Ready";
    ytPill.className = "status-pill status-warn";
    ytDetail.textContent = "client_secrets.json found. Click Connect YouTube to authorize.";
    ytDisconnect.hidden = true;
  } else {
    ytPill.textContent = "YouTube Not Connected";
    ytPill.className = "status-pill status-muted";
    ytDetail.textContent = "Upload Google OAuth 2.0 client_secrets.json to enable YouTube uploads.";
    ytDisconnect.hidden = true;
  }
  if (yt.redirect_uri) {
    qs("#yt-redirect-uri").textContent = yt.redirect_uri;
  }

  // Dubbing checkboxes
  const dubGrid = qs("#dub-lang-grid");
  const langs = caps.supported_dub_languages || {};
  dubGrid.innerHTML = "";
  for (const [code, name] of Object.entries(langs)) {
    if (code === "en") continue;
    const lbl = document.createElement("label");
    lbl.className = "dub-item";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = code;
    cb.checked = (state.settings.dub_languages || []).includes(code);
    lbl.append(cb, document.createTextNode(` ${name} (${code})`));
    dubGrid.appendChild(lbl);
  }

  qs("#capabilities-pre").textContent = JSON.stringify(caps, null, 2);
}

function updateLivePipeline(proj) {
  const panel = qs("#live-pipeline");
  if (!proj) {
    panel.hidden = true;
    return;
  }
  panel.hidden = false;
  qs("#live-status-badge").textContent = proj.status.toUpperCase();
  qs("#live-title").textContent = proj.topic_title || `Production #${proj.id} (${proj.resolution} • ${proj.fps} FPS)`;
  qs("#live-pct").textContent = `${proj.progress || 0}%`;
  qs("#pipeline-progress").value = proj.progress || 0;
  qs("#live-stage-msg").textContent = proj.stage_message || "";

  const stageOrder = [
    "researching", "scripting", "fact_checking", "voiceover", "captions",
    "audio_mix", "rendering_scenes", "encoding", "qa_check", "metadata_thumbnail", "uploading",
  ];
  const curIdx = stageOrder.indexOf(proj.stage);
  for (const li of document.querySelectorAll("#stage-steps li")) {
    const idx = stageOrder.indexOf(li.dataset.stage);
    li.classList.remove("active", "done");
    if (proj.status === "completed") {
      li.classList.add("done");
    } else if (idx !== -1 && curIdx !== -1) {
      if (idx < curIdx) li.classList.add("done");
      else if (idx === curIdx) li.classList.add("active");
    }
  }

  const completeBox = qs("#live-complete-actions");
  if (proj.status === "completed" && proj.video_url) {
    completeBox.hidden = false;
    const dlLink = qs("#live-dl-mp4");
    dlLink.href = proj.browser_mode ? proj.video_url : `${proj.video_url}?download=1`;
    dlLink.download = proj.filename || "";
    const srtBtn = qs("#live-dl-srt");
    if (proj.srt_url) {
      srtBtn.hidden = false;
      srtBtn.href = proj.srt_url;
      srtBtn.download = proj.filename ? proj.filename.replace(/\.(mp4|webm)$/i, ".srt") : "";
    } else {
      srtBtn.hidden = true;
    }
    qs("#live-preview-btn").onclick = () => openPreview(proj);
  } else {
    completeBox.hidden = true;
  }
}

let lastAutoDownloadedId = null;
let loopTimerId = null;

async function saveSettingPatch(patch) {
  Object.assign(state.settings, patch);
  if (state.browserMode) {
    try { localStorage.setItem("cw_settings", JSON.stringify(state.settings)); } catch {}
    return state.settings;
  }
  return await api("/api/settings", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
}

function hydrateBrowserProject(p) {
  const video_url = p.video_blob ? URL.createObjectURL(p.video_blob) : p.video_url;
  const srt_url = p.srt_blob ? URL.createObjectURL(p.srt_blob) : p.srt_url;
  return {
    ...p,
    video_url,
    srt_url,
    thumbnail_url: p.thumbnail_data_url || p.thumbnail_url,
  };
}

async function startGenerationJob() {
  if (state.browserMode) {
    const genBtn = qs("#generate-btn");
    const canvasEl = qs("#live-canvas");
    genBtn.disabled = true;
    canvasEl.hidden = false;
    updateLivePipeline({
      id: "live",
      status: "running",
      stage: "researching",
      progress: 4,
      stage_message: "Starting real-time browser studio...",
      resolution: state.settings.resolution,
      fps: state.settings.fps,
    });

    try {
      const saved = await runBrowserProduction({
        resolution: state.settings.resolution,
        fps: state.settings.fps,
        durationTarget: Number(state.settings.duration_target),
        canvasEl,
        onProgress: (pct, msg) => {
          updateLivePipeline({
            id: "live",
            status: "running",
            stage: pct < 18 ? "researching" : pct < 92 ? "rendering_scenes" : "encoding",
            progress: pct,
            stage_message: msg,
            resolution: state.settings.resolution,
            fps: state.settings.fps,
          });
        },
      });
      const proj = hydrateBrowserProject(saved);
      updateLivePipeline(proj);
      await loadLibrary();
      notify(`Finished: ${proj.topic_title}`);
      if (state.settings.auto_download !== false && proj.video_url && lastAutoDownloadedId !== proj.id) {
        lastAutoDownloadedId = proj.id;
        triggerFileDownload(proj.video_url, proj.filename);
      }
      if (state.settings.infinite_loop) {
        qs("#loop-banner").hidden = false;
        qs("#loop-banner-text").textContent = "Infinite Auto-Loop: Starting next unique video in 2s...";
        clearTimeout(loopTimerId);
        loopTimerId = setTimeout(async () => {
          if (!state.settings.infinite_loop) return;
          try { await startGenerationJob(); } catch (err) { notify(`Loop paused: ${err.message}`, true); }
        }, 2000);
      }
      return proj;
    } finally {
      genBtn.disabled = false;
    }
  }

  const proj = await api("/api/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      resolution: state.settings.resolution,
      fps: state.settings.fps,
      duration_target: Number(state.settings.duration_target),
      auto_upload: state.settings.auto_upload,
      dub_languages: state.settings.dub_languages || [],
      codec: state.settings.codec || "h264",
      youtube_visibility: state.settings.youtube_visibility || "private",
    }),
  });
  updateLivePipeline(proj);
  watchProject(proj.id);
  await loadLibrary();
  return proj;
}

function watchProject(projectId) {
  clearTimeout(state.activePollTimer);
  state.activeJobId = projectId;
  qs("#generate-btn").disabled = true;

  let failures = 0;
  const poll = async () => {
    if (state.activeJobId !== projectId) return;
    try {
      const proj = await api(`/api/projects/${projectId}`);
      failures = 0;
      updateLivePipeline(proj);
      if (proj.status !== "completed" && proj.status !== "failed") {
        state.activePollTimer = setTimeout(poll, 2500);
        return;
      }

      state.activeJobId = null;
      qs("#generate-btn").disabled = false;
      try {
        await loadLibrary();
      } catch (err) {
        notify(`Video finished, but the library could not refresh: ${err.message}`, true);
      }
      if (proj.status === "completed") {
        notify(`Finished: ${proj.topic_title || proj.id}`);
        if (state.settings.auto_download !== false && proj.video_url && lastAutoDownloadedId !== proj.id) {
          lastAutoDownloadedId = proj.id;
          triggerFileDownload(`${proj.video_url}?download=1`);
        }
      } else {
        notify(`Generation failed: ${proj.error_message || "Unknown error"}`, true);
      }

      if (state.settings.infinite_loop) {
        qs("#loop-banner").hidden = false;
        qs("#loop-banner-text").textContent = "Infinite Auto-Loop: Starting next unique video in 2s...";
        clearTimeout(loopTimerId);
        loopTimerId = setTimeout(async () => {
          if (!state.settings.infinite_loop) return;
          try {
            await startGenerationJob();
          } catch (err) {
            notify(`Loop paused: ${err.message}`, true);
          }
        }, 2000);
      }
    } catch (err) {
      failures += 1;
      if (failures === 5) {
        notify(`Could not reconnect to render status: ${err.message}`, true);
      }
      state.activePollTimer = setTimeout(poll, Math.min(15000, failures * 3000));
    }
  };
  poll();
}

function renderLibrary() {
  const grid = qs("#library-grid");
  const empty = qs("#library-empty");
  grid.innerHTML = "";
  if (!state.projects.length) {
    empty.hidden = false;
    return;
  }
  empty.hidden = true;

  for (const p of state.projects) {
    const card = document.createElement("article");
    card.className = "project-card";

    const thumbWrap = document.createElement("div");
    thumbWrap.className = "card-thumb-wrap";
    if (p.thumbnail_url) {
      const img = document.createElement("img");
      img.src = p.thumbnail_url;
      img.alt = p.topic_title || "Generated Short Thumbnail";
      img.loading = "lazy";
      thumbWrap.appendChild(img);
    } else {
      const fb = document.createElement("div");
      fb.className = "card-thumb-fallback";
      fb.textContent = p.topic_title || `Job ${p.id}`;
      thumbWrap.appendChild(fb);
    }

    const stTag = document.createElement("span");
    stTag.className = `card-status-tag card-status-${p.status}`;
    stTag.textContent = p.status.toUpperCase();
    thumbWrap.appendChild(stTag);

    const body = document.createElement("div");
    body.className = "card-body";

    const h3 = document.createElement("h3");
    h3.className = "card-title";
    h3.textContent = p.metadata?.title || p.topic_title || `Production #${p.id}`;

    const meta = document.createElement("div");
    meta.className = "card-meta";
    const ytText = p.youtube_url ? ` • Uploaded (${p.youtube_visibility})` : "";
    meta.textContent = `${p.resolution} • ${p.fps} FPS • ${formatDuration(p.duration_target)}${ytText}`;

    body.append(h3, meta);

    if (p.error_message) {
      const err = document.createElement("div");
      err.className = "card-error";
      err.textContent = p.error_message;
      body.appendChild(err);
    } else if (p.upload_error) {
      const uerr = document.createElement("div");
      uerr.className = "card-meta";
      uerr.textContent = `YouTube note: ${p.upload_error}`;
      body.appendChild(uerr);
    }

    const actions = document.createElement("div");
    actions.className = "card-actions";

    if (p.video_url) {
      const prevBtn = document.createElement("button");
      prevBtn.type = "button";
      prevBtn.className = "btn-primary";
      prevBtn.textContent = "Preview";
      prevBtn.addEventListener("click", () => openPreview(p));
      actions.appendChild(prevBtn);

      const dlMp4 = document.createElement("a");
      dlMp4.className = "btn-secondary";
      dlMp4.href = p.browser_mode ? p.video_url : `${p.video_url}?download=1`;
      dlMp4.download = p.filename || "";
      dlMp4.textContent = p.ext === "webm" ? "Download WebM" : "Download MP4";
      actions.appendChild(dlMp4);
    }
    if (p.srt_url) {
      const dlSrt = document.createElement("a");
      dlSrt.className = "btn-secondary";
      dlSrt.href = p.srt_url;
      dlSrt.download = p.filename ? p.filename.replace(/\.(mp4|webm)$/i, ".srt") : "";
      dlSrt.textContent = "SRT";
      actions.appendChild(dlSrt);
    }
    if (p.status === "failed") {
      const retryBtn = document.createElement("button");
      retryBtn.type = "button";
      retryBtn.className = "btn-primary";
      retryBtn.textContent = "Retry";
      retryBtn.addEventListener("click", async () => {
        try {
          const updated = await api(`/api/projects/${p.id}/retry`, { method: "POST" });
          watchProject(updated.id);
          await loadLibrary();
        } catch (err) {
          notify(err.message, true);
        }
      });
      actions.appendChild(retryBtn);
    }
    if (p.status !== "running" && !state.capabilities?.public_mode) {
      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn-danger-outline";
      delBtn.textContent = "Delete";
      delBtn.addEventListener("click", () => confirmDelete(p.id));
      actions.appendChild(delBtn);
    }

    body.appendChild(actions);
    card.append(thumbWrap, body);
    grid.appendChild(card);
  }
}

function openPreview(p) {
  const dlg = qs("#preview-dialog");
  const body = qs("#preview-body");
  qs("#preview-title").textContent = p.metadata?.title || p.topic_title || "Preview";

  const dubLinks = Object.entries(p.dubbed_outputs || {})
    .map(([code, d]) => `<li><strong>${d.language}</strong>: <a href="${d.video_url}" download>MP4</a> • <a href="${d.srt_url}" download>SRT</a></li>`)
    .join("");

  const sourcesHtml = (p.story?.sources || [])
    .map((s) => `<li><a href="${s.url}" target="_blank" rel="noopener">${s.title || s.url}</a></li>`)
    .join("");

  const ytSection = p.browser_mode
    ? `<p>Saved locally in your browser library (IndexedDB). Download to upload to YouTube Studio.</p>`
    : state.capabilities?.public_mode
    ? `<p>YouTube uploads are disabled on this public studio.</p>`
    : p.youtube_url
    ? `<p><strong>YouTube Link:</strong> <a href="${p.youtube_url}" target="_blank" rel="noopener">${p.youtube_url}</a> (${p.youtube_visibility})</p>`
    : `<button type="button" id="manual-yt-upload-btn" class="btn-primary">Upload to YouTube (${(p.youtube_visibility || "private").toUpperCase()})</button>`;

  const mimeType = p.ext === "webm" ? "video/webm" : "video/mp4";
  body.innerHTML = `
    <div>
      <video class="preview-video" controls playsinline preload="auto" poster="${p.thumbnail_url || ""}" src="${p.video_url}">
        ${!p.browser_mode && p.srt_url ? `<track src="/api/projects/${p.id}/vtt" kind="captions" srclang="en" label="English" default>` : ""}
      </video>
    </div>
    <div class="preview-meta">
      <div><strong>Category:</strong> ${p.topic_category || "History"} • <strong>Era:</strong> ${p.era_label || "N/A"}</div>
      <div><strong>QA Report:</strong> ${p.qa_report ? `${p.qa_report.width}x${p.qa_report.height} @ ${p.qa_report.fps} FPS • ${p.qa_report.duration_sec}s • ${p.qa_report.file_size_mb} MB` : "N/A"}</div>
      <div><strong>Description:</strong><pre class="diag-pre">${(p.metadata?.description || "").replace(/</g, "&lt;")}</pre></div>
      ${sourcesHtml ? `<div><strong>Fact-Check Sources:</strong><ul>${sourcesHtml}</ul></div>` : ""}
      ${dubLinks ? `<div><strong>Dubbed Language Versions:</strong><ul>${dubLinks}</ul></div>` : ""}
      <div>${ytSection}</div>
    </div>
  `;

  const upBtn = body.querySelector("#manual-yt-upload-btn");
  if (upBtn) {
    upBtn.addEventListener("click", async () => {
      upBtn.disabled = true;
      upBtn.textContent = "Uploading to YouTube...";
      try {
        const res = await api(`/api/projects/${p.id}/upload`, { method: "POST" });
        notify("Uploaded to YouTube successfully!");
        await loadLibrary();
        openPreview(res);
      } catch (err) {
        notify(err.message, true);
        upBtn.disabled = false;
        upBtn.textContent = "Retry YouTube Upload";
      }
    });
  }

  dlg.showModal();
}

function confirmDelete(projectId) {
  const dlg = qs("#confirm-delete-dialog");
  dlg.returnValue = "";
  dlg.showModal();
  const handler = async () => {
    const choice = dlg.returnValue;
    dlg.returnValue = "";
    dlg.removeEventListener("close", handler);
    if (choice === "delete") {
      try {
        if (state.browserMode) {
          await idbDeleteProject(projectId);
        } else {
          await api(`/api/projects/${projectId}`, { method: "DELETE" });
        }
        notify("Project deleted.");
        await loadLibrary();
      } catch (err) {
        notify(err.message, true);
      }
    }
  };
  dlg.addEventListener("close", handler);
}

async function loadLibrary() {
  if (state.browserMode) {
    const raw = await idbListProjects();
    state.projects = raw.map(hydrateBrowserProject);
    renderLibrary();
    return;
  }
  state.projects = await api("/api/projects");
  renderLibrary();
  const running = state.projects.find((p) => p.status === "running" || p.status === "queued");
  if (running && state.activeJobId !== running.id) {
    watchProject(running.id);
  }
}

async function loadAll() {
  document.querySelectorAll(
    '.controls-grid button, #dur-slider, #auto-download-toggle, #infinite-loop-toggle, #auto-upload-toggle, #refresh-library-btn'
  ).forEach((control) => { control.disabled = false; });
  const genBtn = qs("#generate-btn");
  if (genBtn) {
    genBtn.disabled = false;
    const label = genBtn.querySelector(".btn-generate-label");
    const sub = genBtn.querySelector(".btn-generate-sub");
    if (label) label.textContent = "GENERATE VIDEO";
    if (sub) sub.textContent = "Creates story, characters, maps, audio, captions & MP4";
  }

  const [settings, caps] = await Promise.all([api("/api/settings"), api("/api/capabilities")]);
  state.settings = settings;
  state.capabilities = caps;
  syncControlsUI();
  renderCapabilities();

  qs("#yt-visibility-select").value = settings.youtube_visibility || "private";
  qs("#codec-select").value = settings.codec || "h264";
  qs("#tts-select").value = settings.tts_preference || "auto";
  qs("#music-select").value = settings.music_preference || "auto";
  qs("#ai-backdrops-toggle").checked = Boolean(settings.enable_ai_backdrops);

  await loadLibrary();
}

function bindEvents() {
  // Segmented controls
  for (const group of document.querySelectorAll(".segmented[data-setting]")) {
    group.addEventListener("click", async (e) => {
      const btn = e.target.closest("button[data-value]");
      if (!btn) return;
      const key = group.dataset.setting;
      const raw = btn.dataset.value;
      const val = key === "resolution" ? raw : Number(raw);
      state.settings[key] = val;
      syncControlsUI();
      await saveSettingPatch({ [key]: val });
    });
  }

  const durSlider = qs("#dur-slider");
  durSlider.addEventListener("input", (e) => {
    const val = Number(e.target.value);
    state.settings.duration_target = val;
    qs("#dur-readout").textContent = formatDuration(val);
    for (const btn of document.querySelectorAll('.segmented[data-setting="duration_target"] button')) {
      const active = Number(btn.dataset.value) === val;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-checked", active ? "true" : "false");
    }
  });
  durSlider.addEventListener("change", async (e) => {
    const val = Number(e.target.value);
    await saveSettingPatch({ duration_target: val });
  });

  qs("#auto-download-toggle").addEventListener("change", async (e) => {
    state.settings.auto_download = e.target.checked;
    await saveSettingPatch({ auto_download: e.target.checked });
  });

  qs("#infinite-loop-toggle").addEventListener("change", async (e) => {
    state.settings.infinite_loop = e.target.checked;
    if (!e.target.checked) clearTimeout(loopTimerId);
    syncControlsUI();
    await saveSettingPatch({ infinite_loop: e.target.checked });
  });

  qs("#stop-loop-btn").addEventListener("click", async () => {
    state.settings.infinite_loop = false;
    clearTimeout(loopTimerId);
    syncControlsUI();
    await saveSettingPatch({ infinite_loop: false });
    notify("Infinite Auto-Loop stopped.");
  });

  qs("#auto-upload-toggle").addEventListener("change", async (e) => {
    state.settings.auto_upload = e.target.checked;
    await saveSettingPatch({ auto_upload: e.target.checked });
  });

  qs("#generate-btn").addEventListener("click", async () => {
    try {
      await startGenerationJob();
    } catch (err) {
      notify(err.message, true);
    }
  });

  qs("#refresh-library-btn").addEventListener("click", loadLibrary);
  qs("#open-settings-btn").addEventListener("click", () => qs("#settings-dialog").showModal());

  qs("#save-gemini-btn").addEventListener("click", async () => {
    const val = qs("#gemini-key-input").value.trim();
    if (!val) return notify("Enter a Gemini API key first.", true);
    try {
      state.capabilities = await api("/api/secrets/gemini", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ api_key: val }),
      });
      qs("#gemini-key-input").value = "";
      renderCapabilities();
      notify("Gemini API key saved securely on server.");
    } catch (err) {
      notify(err.message, true);
    }
  });

  qs("#clear-gemini-btn").addEventListener("click", async () => {
    state.capabilities = await api("/api/secrets/gemini", { method: "DELETE" });
    renderCapabilities();
    notify("Gemini API key removed.");
  });

  qs("#yt-secrets-file").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      await api("/api/youtube/client-secrets", { method: "POST", body: fd });
      state.capabilities = await api("/api/capabilities");
      renderCapabilities();
      notify("YouTube client_secrets.json saved.");
    } catch (err) {
      notify(err.message, true);
    }
  });

  qs("#yt-connect-btn").addEventListener("click", async () => {
    try {
      const res = await api("/api/youtube/oauth/start");
      window.location.href = res.auth_url;
    } catch (err) {
      notify(err.message, true);
    }
  });

  qs("#yt-disconnect-btn").addEventListener("click", async () => {
    await api("/api/youtube/disconnect", { method: "POST" });
    state.capabilities = await api("/api/capabilities");
    renderCapabilities();
    notify("YouTube account disconnected.");
  });

  qs("#save-settings-btn").addEventListener("click", async () => {
    const dubs = Array.from(qs("#dub-lang-grid").querySelectorAll("input:checked")).map((el) => el.value);
    const patch = {
      youtube_visibility: qs("#yt-visibility-select").value,
      codec: qs("#codec-select").value,
      tts_preference: qs("#tts-select").value,
      music_preference: qs("#music-select").value,
      enable_ai_backdrops: qs("#ai-backdrops-toggle").checked,
      dub_languages: dubs,
    };
    state.settings = await api("/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    });
    syncControlsUI();
    qs("#settings-dialog").close();
    notify("Studio preferences saved.");
  });
}

async function enterBrowserMode() {
  state.browserMode = true;
  try {
    const saved = JSON.parse(localStorage.getItem("cw_settings") || "null");
    if (saved) Object.assign(state.settings, saved);
  } catch {}
  syncControlsUI();

  qs("#gemini-pill").textContent = "Live Browser Studio Ready (Zero Key)";
  qs("#gemini-pill").className = "status-pill status-ok";
  qs("#youtube-pill").textContent = "Local Browser Library";
  qs("#youtube-pill").className = "status-pill status-muted";
  qs("#hero-heading").textContent = "Select Quality. Press Generate.";
  qs("#hero-description").textContent =
    "Renders real playable H.264/AAC MP4 videos right in your browser: Google-Maps-style Esri maps, 3D Countryballs with mouths & fights, captions, SRT, music & SFX!";
  qs("#deployment-notice").textContent =
    "Live Browser Mode (WebCodecs MP4 Engine) active — exports deterministic, exact-FPS seekable MP4 videos with music & SFX directly on your device (no API key or server required).";
  qs("#deployment-notice").hidden = false;
  qs("#auto-upload-toggle").disabled = true;

  const genBtn = qs("#generate-btn");
  genBtn.disabled = false;
  genBtn.querySelector(".btn-generate-label").textContent = "GENERATE VIDEO";
  genBtn.querySelector(".btn-generate-sub").textContent = "Exports exact-FPS playable MP4 with maps, balls, music & captions";

  qs("#capabilities-pre").textContent = JSON.stringify({
    mode: "browser_webcodecs_mp4_v1.1",
    encoder: typeof VideoEncoder !== "undefined" ? "WebCodecs H.264/AAC MP4 (mp4-muxer) with VP9/Opus WebM fallback" : "MediaRecorder Fallback",
    maps: "Esri World Topo / Imagery / Physical + Natural Earth 50m & 15 Historical Basemaps GeoJSON",
    flags: "278 authentic ISO SVG flags (cover-cropped circles) + historical empires",
    audio: "OfflineAudioContext stereo music & Foley SFX muxed directly into MP4",
    storage: "IndexedDB persistent browser library",
  }, null, 2);

  await loadLibrary();
}

bindEvents();
if (location.hostname.endsWith(".vercel.app")) {
  enterBrowserMode();
} else {
  loadAll().catch(() => enterBrowserMode());
}
