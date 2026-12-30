(function () {
  const api = globalThis.browser ?? globalThis.chrome;
  const MAX_UPLOAD_BYTES = 5 * 1024 * 1024; // Per-file limit for local storage

  const el = {
    toggleEnabled: document.getElementById("toggle-enabled"),
    statusSubtitle: document.getElementById("status-subtitle"),
    scopeGlobal: document.getElementById("scope-global"),
    scopeSite: document.getElementById("scope-site"),
    siteHostnameLabel: document.getElementById("site-hostname-label"),
    siteOverrideDot: document.getElementById("site-override-dot"),
    siteBanner: document.getElementById("site-banner"),
    siteBannerText: document.getElementById("site-banner-text"),
    btnResetSite: document.getElementById("btn-reset-site"),
    previewFontTag: document.getElementById("preview-font-tag"),
    previewBox: document.getElementById("preview-box"),
    previewLatin: document.getElementById("preview-latin"),
    controlsPanel: document.getElementById("controls-panel"),
    fontSelect: document.getElementById("font-select"),
    fontDesc: document.getElementById("font-desc"),
    fontUpload: document.getElementById("font-upload"),
    customSystemWrap: document.getElementById("custom-system-wrap"),
    customFontInput: document.getElementById("custom-font-input"),
    uploadedListWrap: document.getElementById("uploaded-list-wrap"),
    uploadedList: document.getElementById("uploaded-list"),
    uploadFeedback: document.getElementById("upload-feedback"),
    targetAll: document.getElementById("target-all"),
    targetCjk: document.getElementById("target-cjk"),
    rowLigatures: document.getElementById("row-ligatures"),
    toggleLigatures: document.getElementById("toggle-ligatures"),
    toggleIcons: document.getElementById("toggle-icons"),
    lhSlider: document.getElementById("lh-slider"),
    lhVal: document.getElementById("lh-val"),
    btnLhAuto: document.getElementById("btn-lh-auto"),
    sizeSlider: document.getElementById("size-slider"),
    sizeVal: document.getElementById("size-val"),
    btnSizeReset: document.getElementById("btn-size-reset"),
    overridesDetails: document.getElementById("overrides-details"),
    overridesCount: document.getElementById("overrides-count"),
    overridesList: document.getElementById("overrides-list"),
  };

  let state = {
    global: Object.assign({}, HFRCatalog.DEFAULT_PROFILE),
    siteOverrides: {},
    uploadedFonts: [],
  };
  let activeScope = "global"; // "global" | "site"
  let currentHostname = "";
  const injectedPreviewFaces = new Set();

  function getActiveProfile() {
    if (activeScope === "site" && currentHostname) {
      return HFRCatalog.getEffectiveConfig(state, currentHostname);
    }
    return Object.assign({}, HFRCatalog.DEFAULT_PROFILE, state.global || {});
  }

  async function savePatch(patch) {
    if (activeScope === "site" && currentHostname) {
      const current = HFRCatalog.getEffectiveConfig(state, currentHostname);
      delete current._hasSiteOverride;
      const updated = Object.assign({}, current, patch);
      state.siteOverrides[currentHostname] = updated;
      await api.storage.local.set({ siteOverrides: state.siteOverrides });
    } else {
      state.global = Object.assign({}, HFRCatalog.DEFAULT_PROFILE, state.global || {}, patch);
      await api.storage.local.set({ global: state.global });
    }
    render();
  }

  function showFeedback(msg, isError) {
    el.uploadFeedback.textContent = msg;
    el.uploadFeedback.className = `feedback ${isError ? "err" : "ok"}`;
    el.uploadFeedback.classList.remove("hidden");
    setTimeout(() => {
      el.uploadFeedback.classList.add("hidden");
    }, 3500);
  }

  function ensurePopupPreviewFont(fontMeta) {
    if (!fontMeta) return;
    if (fontMeta.category === "bundled" && !injectedPreviewFaces.has(fontMeta.id)) {
      const style = document.createElement("style");
      const url = api.runtime.getURL(fontMeta.file);
      style.textContent = `@font-face { font-family: "${fontMeta.family}"; src: url("${url}") format("woff2"); font-weight: 100 900; font-style: normal; }`;
      document.head.appendChild(style);
      injectedPreviewFaces.add(fontMeta.id);
    } else if (fontMeta.category === "uploaded" && !injectedPreviewFaces.has(fontMeta.id)) {
      const style = document.createElement("style");
      style.textContent = `@font-face { font-family: "${fontMeta.family}"; src: url("${fontMeta.dataUrl}"); font-weight: 100 900; font-style: normal; }`;
      document.head.appendChild(style);
      injectedPreviewFaces.add(fontMeta.id);
    }
  }

  function populateFontSelect(selectedId) {
    el.fontSelect.innerHTML = "";

    const grpBundled = document.createElement("optgroup");
    grpBundled.label = "Bundled Hanzi Fonts (Instant)";
    for (const f of HFRCatalog.BUNDLED_FONTS) {
      const opt = document.createElement("option");
      opt.value = f.id;
      opt.textContent = f.name;
      grpBundled.appendChild(opt);
    }
    el.fontSelect.appendChild(grpBundled);

    if (state.uploadedFonts.length > 0) {
      const grpUp = document.createElement("optgroup");
      grpUp.label = "Your Uploaded Fonts";
      for (const f of state.uploadedFonts) {
        const opt = document.createElement("option");
        opt.value = f.id;
        opt.textContent = `${f.name} (Uploaded)`;
        grpUp.appendChild(opt);
      }
      el.fontSelect.appendChild(grpUp);
    }

    const grpSys = document.createElement("optgroup");
    grpSys.label = "System Fonts";
    for (const f of HFRCatalog.SYSTEM_FONTS) {
      const opt = document.createElement("option");
      opt.value = f.id;
      opt.textContent = f.name;
      grpSys.appendChild(opt);
    }
    const optCustom = document.createElement("option");
    optCustom.value = "custom-system";
    optCustom.textContent = "Custom installed font name…";
    grpSys.appendChild(optCustom);
    el.fontSelect.appendChild(grpSys);

    el.fontSelect.value = selectedId || HFRCatalog.DEFAULT_PROFILE.fontId;
  }

  function renderUploadedList() {
    if (state.uploadedFonts.length === 0) {
      el.uploadedListWrap.classList.add("hidden");
      return;
    }
    el.uploadedListWrap.classList.remove("hidden");
    el.uploadedList.innerHTML = "";

    for (const f of state.uploadedFonts) {
      const row = document.createElement("div");
      row.className = "uploaded-item";
      const label = document.createElement("span");
      label.textContent = f.name;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "del-btn";
      btn.textContent = "Remove";
      btn.addEventListener("click", async () => {
        state.uploadedFonts = state.uploadedFonts.filter((x) => x.id !== f.id);
        const updates = { uploadedFonts: state.uploadedFonts };
        if (state.global.fontId === f.id) {
          state.global.fontId = HFRCatalog.DEFAULT_PROFILE.fontId;
          updates.global = state.global;
        }
        for (const host of Object.keys(state.siteOverrides)) {
          if (state.siteOverrides[host].fontId === f.id) {
            state.siteOverrides[host].fontId = HFRCatalog.DEFAULT_PROFILE.fontId;
            updates.siteOverrides = state.siteOverrides;
          }
        }
        await api.storage.local.set(updates);
        render();
      });
      row.appendChild(label);
      row.appendChild(btn);
      el.uploadedList.appendChild(row);
    }
  }

  function renderOverridesList() {
    const hosts = Object.keys(state.siteOverrides || {});
    el.overridesCount.textContent = String(hosts.length);
    if (hosts.length === 0) {
      el.overridesDetails.classList.add("hidden");
      return;
    }
    el.overridesDetails.classList.remove("hidden");
    el.overridesList.innerHTML = "";

    for (const host of hosts.sort()) {
      const cfg = state.siteOverrides[host];
      const fontMeta = HFRCatalog.resolveFontMeta(cfg.fontId, cfg.customFontName, state.uploadedFonts);
      const row = document.createElement("div");
      row.className = "override-item";

      const info = document.createElement("span");
      info.textContent = `${host} · ${cfg.enabled ? fontMeta.shortName || fontMeta.name : "OFF"}`;

      const del = document.createElement("button");
      del.type = "button";
      del.className = "del-btn";
      del.textContent = "Delete";
      del.addEventListener("click", async () => {
        delete state.siteOverrides[host];
        await api.storage.local.set({ siteOverrides: state.siteOverrides });
        render();
      });

      row.appendChild(info);
      row.appendChild(del);
      el.overridesList.appendChild(row);
    }
  }

  function render() {
    const cfg = getActiveProfile();
    const fontMeta = HFRCatalog.resolveFontMeta(cfg.fontId, cfg.customFontName, state.uploadedFonts);

    // Scope UI
    el.scopeGlobal.classList.toggle("active", activeScope === "global");
    el.scopeSite.classList.toggle("active", activeScope === "site");
    el.scopeSite.disabled = !currentHostname;
    el.siteHostnameLabel.textContent = currentHostname || "This Site";

    const hasSiteRule = Boolean(currentHostname && state.siteOverrides[currentHostname]);
    el.siteOverrideDot.classList.toggle("hidden", !hasSiteRule);

    if (activeScope === "site" && currentHostname) {
      el.siteBanner.classList.remove("hidden");
      if (hasSiteRule) {
        el.siteBannerText.textContent = `Custom rule active for ${currentHostname}`;
        el.btnResetSite.classList.remove("hidden");
      } else {
        el.siteBannerText.textContent = `Inheriting Global settings on ${currentHostname}`;
        el.btnResetSite.classList.add("hidden");
      }
    } else {
      el.siteBanner.classList.add("hidden");
    }

    // Master switch + subtitle
    el.toggleEnabled.checked = Boolean(cfg.enabled);
    el.controlsPanel.classList.toggle("disabled", !cfg.enabled);

    if (activeScope === "site" && currentHostname) {
      el.statusSubtitle.textContent = cfg.enabled
        ? `Active on ${currentHostname}`
        : `Paused on ${currentHostname}`;
    } else {
      el.statusSubtitle.textContent = cfg.enabled
        ? "Active on all websites"
        : "Paused globally";
    }

    // Font dropdown & custom input
    populateFontSelect(cfg.fontId);
    el.fontDesc.textContent = fontMeta.description || "";
    el.customSystemWrap.classList.toggle("hidden", cfg.fontId !== "custom-system");
    el.customFontInput.value = cfg.customFontName || "";

    // Target mode
    el.targetAll.classList.toggle("active", cfg.targetMode !== "cjk");
    el.targetCjk.classList.toggle("active", cfg.targetMode === "cjk");

    // Feature toggles
    el.toggleLigatures.checked = Boolean(cfg.wordLigatures);
    el.toggleIcons.checked = Boolean(cfg.preserveIcons);
    el.rowLigatures.style.opacity = fontMeta.supportsLigatures ? "1" : "0.5";

    // Sliders
    const lh = Number(cfg.lineHeight || 0);
    if (lh <= 0) {
      el.lhVal.textContent = "Auto";
      el.lhSlider.value = "1.6";
    } else {
      el.lhVal.textContent = lh.toFixed(1);
      el.lhSlider.value = String(lh);
    }

    const scale = Number(cfg.sizeScale || 100);
    el.sizeVal.textContent = `${scale}%`;
    el.sizeSlider.value = String(scale);

    // Live preview box
    ensurePopupPreviewFont(fontMeta);
    el.previewFontTag.textContent = fontMeta.shortName || fontMeta.name;
    const previewFamily =
      fontMeta.category === "bundled" || fontMeta.category === "uploaded"
        ? `"${fontMeta.family}", sans-serif`
        : fontMeta.family;
    el.previewBox.style.fontFamily = previewFamily;
    el.previewBox.style.fontFeatureSettings = cfg.wordLigatures ? '"liga" 1, "calt" 1' : '"liga" 0, "calt" 0';
    el.previewBox.style.lineHeight = fontMeta.isAnnotatedHanzi ? String(lh >= 1.6 ? lh : 2.05) : "1.4";
    el.previewLatin.style.fontFamily = cfg.targetMode === "cjk" ? "inherit" : previewFamily;

    renderUploadedList();
    renderOverridesList();
  }

  // Event Listeners
  el.scopeGlobal.addEventListener("click", () => {
    activeScope = "global";
    render();
  });

  el.scopeSite.addEventListener("click", () => {
    if (!currentHostname) return;
    activeScope = "site";
    render();
  });

  el.btnResetSite.addEventListener("click", async () => {
    if (!currentHostname) return;
    delete state.siteOverrides[currentHostname];
    await api.storage.local.set({ siteOverrides: state.siteOverrides });
    render();
  });

  el.toggleEnabled.addEventListener("change", () => {
    savePatch({ enabled: el.toggleEnabled.checked });
  });

  el.fontSelect.addEventListener("change", () => {
    const newId = el.fontSelect.value;
    const newMeta = HFRCatalog.resolveFontMeta(newId, el.customFontInput.value, state.uploadedFonts);
    const patch = { fontId: newId };
    // Smart line-height ergonomic default when switching between annotated Hanzi & normal fonts
    if (newMeta.isAnnotatedHanzi && Number(getActiveProfile().lineHeight || 0) < 1.8) {
      patch.lineHeight = 2.1;
    } else if (!newMeta.isAnnotatedHanzi && Number(getActiveProfile().lineHeight || 0) >= 2.0) {
      patch.lineHeight = 0;
    }
    savePatch(patch);
  });

  let customTimer = null;
  el.customFontInput.addEventListener("input", () => {
    clearTimeout(customTimer);
    customTimer = setTimeout(() => {
      savePatch({ fontId: "custom-system", customFontName: el.customFontInput.value.trim() });
    }, 250);
  });

  el.fontUpload.addEventListener("change", async (evt) => {
    const file = evt.target.files && evt.target.files[0];
    evt.target.value = "";
    if (!file) return;

    if (file.size > MAX_UPLOAD_BYTES) {
      showFeedback("Font file too large (max 5 MB). Try a .woff2 file.", true);
      return;
    }

    const reader = new FileReader();
    reader.onload = async () => {
      try {
        const cleanName = file.name.replace(/\.(ttf|otf|woff2?)$/i, "");
        const id = `uploaded-${Date.now()}`;
        const family = `HFR_User_${Date.now()}`;
        const ext = (file.name.split(".").pop() || "ttf").toLowerCase();
        const entry = { id, name: cleanName, family, dataUrl: reader.result, format: ext };

        state.uploadedFonts.push(entry);
        await api.storage.local.set({ uploadedFonts: state.uploadedFonts });
        await savePatch({ fontId: id });
        showFeedback(`Added "${cleanName}" and applied!`, false);
      } catch (err) {
        showFeedback("Storage quota exceeded. Remove an older uploaded font first.", true);
      }
    };
    reader.readAsDataURL(file);
  });

  el.targetAll.addEventListener("click", () => savePatch({ targetMode: "all" }));
  el.targetCjk.addEventListener("click", () => savePatch({ targetMode: "cjk" }));
  el.toggleLigatures.addEventListener("change", () => savePatch({ wordLigatures: el.toggleLigatures.checked }));
  el.toggleIcons.addEventListener("change", () => savePatch({ preserveIcons: el.toggleIcons.checked }));

  el.lhSlider.addEventListener("input", () => {
    el.lhVal.textContent = Number(el.lhSlider.value).toFixed(1);
  });
  el.lhSlider.addEventListener("change", () => {
    savePatch({ lineHeight: Number(el.lhSlider.value) });
  });
  el.btnLhAuto.addEventListener("click", () => savePatch({ lineHeight: 0 }));

  el.sizeSlider.addEventListener("input", () => {
    el.sizeVal.textContent = `${el.sizeSlider.value}%`;
  });
  el.sizeSlider.addEventListener("change", () => {
    savePatch({ sizeScale: Number(el.sizeSlider.value) });
  });
  el.btnSizeReset.addEventListener("click", () => savePatch({ sizeScale: 100 }));

  // Initialize
  async function init() {
    const stored = await api.storage.local.get(["global", "siteOverrides", "uploadedFonts"]);
    state.global = Object.assign({}, HFRCatalog.DEFAULT_PROFILE, stored.global || {});
    state.siteOverrides = stored.siteOverrides || {};
    state.uploadedFonts = stored.uploadedFonts || [];

    try {
      const [tab] = await api.tabs.query({ active: true, currentWindow: true });
      if (tab && tab.url && /^https?:/.test(tab.url)) {
        currentHostname = new URL(tab.url).hostname;
        if (state.siteOverrides[currentHostname]) {
          activeScope = "site";
        }
      }
    } catch (_) {}

    render();
  }

  init();
})();
