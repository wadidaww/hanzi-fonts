/**
 * Content script injected at document_start on all pages.
 * Dynamically loads bundled WOFF2 fonts or user-uploaded fonts via FontFace API
 * and applies clean, live-updatable CSS overrides across the document and open Shadow DOMs.
 */
(function () {
  const api = globalThis.browser ?? globalThis.chrome;
  const STYLE_ID = "__hfr-font-override-style__";
  const CJK_UNICODE_RANGE =
    "U+4E00-9FFF, U+3400-4DBF, U+F900-FAFF, U+3000-303F, U+FF00-FFEF";

  // Selectors excluded when "Preserve Icon Fonts" is enabled so site UI icons stay intact
  const ICON_EXCLUSIONS = [
    "[class*='icon' i]",
    "[class*='fa-' i]",
    ".fa",
    ".fas",
    ".far",
    ".fab",
    ".fal",
    ".fad",
    ".material-icons",
    ".material-icons-outlined",
    ".material-icons-round",
    ".material-symbols-outlined",
    ".material-symbols-rounded",
    ".material-symbols-sharp",
    ".glyphicon",
    ".codicon",
    ".octicon",
    ".bi",
    ".ri-",
    ".katex",
    ".katex *",
    "svg",
    "svg *",
    "math",
    "math *",
  ]
    .map((sel) => `:not(${sel})`)
    .join("");

  const loadedUploadedFonts = new Map(); // family -> dataUrl
  const observedShadowRoots = new Set();
  let lastAppliedCss = "";

  function getHostname() {
    try {
      return window.location.hostname || "";
    } catch (_) {
      return "";
    }
  }

  function dataUrlToArrayBuffer(dataUrl) {
    const idx = dataUrl.indexOf(",");
    const base64 = idx >= 0 ? dataUrl.slice(idx + 1) : dataUrl;
    const binary = atob(base64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i);
    }
    return bytes.buffer;
  }

  async function ensureUploadedFontLoaded(fontMeta, targetMode) {
    if (!fontMeta || fontMeta.category !== "uploaded" || !fontMeta.dataUrl) return;
    const key = `${fontMeta.family}::${targetMode}`;
    if (loadedUploadedFonts.get(key) === fontMeta.dataUrl) return;

    try {
      const buf = dataUrlToArrayBuffer(fontMeta.dataUrl);
      const descriptors = targetMode === "cjk" ? { unicodeRange: CJK_UNICODE_RANGE } : {};
      const face = new FontFace(fontMeta.family, buf, descriptors);
      await face.load();
      document.fonts.add(face);
      loadedUploadedFonts.set(key, fontMeta.dataUrl);
    } catch (err) {
      // Fallback: CSS @font-face data URL will still be emitted below
      console.warn("[Hanzi Font Replacer] FontFace load fallback:", err);
    }
  }

  function buildCss(cfg, fontMeta) {
    if (!cfg.enabled || !fontMeta) return "";

    const chunks = [];
    let fontStack = fontMeta.family;

    if (fontMeta.category === "bundled") {
      const fontUrl = api.runtime.getURL(fontMeta.file);
      const unicodeRule = cfg.targetMode === "cjk" ? `unicode-range: ${CJK_UNICODE_RANGE};` : "";
      chunks.push(`
@font-face {
  font-family: "${fontMeta.family}";
  src: url("${fontUrl}") format("${fontMeta.format || "woff2"}");
  font-weight: 100 900;
  font-style: normal;
  font-display: swap;
  ${unicodeRule}
}`);
      fontStack =
        cfg.targetMode === "cjk"
          ? `"${fontMeta.family}", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`
          : `"${fontMeta.family}", sans-serif`;
    } else if (fontMeta.category === "uploaded") {
      const unicodeRule = cfg.targetMode === "cjk" ? `unicode-range: ${CJK_UNICODE_RANGE};` : "";
      chunks.push(`
@font-face {
  font-family: "${fontMeta.family}";
  src: url("${fontMeta.dataUrl}");
  font-weight: 100 900;
  font-style: normal;
  font-display: swap;
  ${unicodeRule}
}`);
      fontStack =
        cfg.targetMode === "cjk"
          ? `"${fontMeta.family}", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`
          : `"${fontMeta.family}", sans-serif`;
    }

    const baseSelector = cfg.preserveIcons
      ? `html, body, body *${ICON_EXCLUSIONS}, body *${ICON_EXCLUSIONS}::before, body *${ICON_EXCLUSIONS}::after`
      : `html, body, *, *::before, *::after`;

    const rules = [`font-family: ${fontStack} !important;`];

    if (fontMeta.supportsLigatures) {
      if (cfg.wordLigatures) {
        rules.push(`font-feature-settings: "liga" 1, "calt" 1, "ccmp" 1 !important;`);
        rules.push(`font-variant-ligatures: common-ligatures contextual !important;`);
      } else {
        rules.push(`font-feature-settings: "liga" 0, "calt" 0, "ccmp" 0 !important;`);
        rules.push(`font-variant-ligatures: none !important;`);
      }
      rules.push(`text-rendering: optimizeLegibility !important;`);
    }

    chunks.push(`${baseSelector} {\n  ${rules.join("\n  ")}\n}`);

    // Optional line-height boost so stacked Pinyin + Translation never clips
    const lh = Number(cfg.lineHeight || 0);
    if (lh >= 1.2) {
      chunks.push(`
p, li, td, th, dd, dt, blockquote, figcaption, article, section, main,
h1, h2, h3, h4, h5, h6, span, a, div, label, textarea, input {
  line-height: ${lh} !important;
}`);
    }

    // Optional font-size scaling for readability
    const scale = Number(cfg.sizeScale || 100);
    if (scale > 100) {
      chunks.push(`
html {
  font-size: ${scale}% !important;
}`);
    }

    return chunks.join("\n");
  }

  function applyStyleToRoot(rootNode, cssText) {
    if (!rootNode) return;
    let styleEl = rootNode.querySelector ? rootNode.querySelector(`#${STYLE_ID}`) : null;
    if (!cssText) {
      if (styleEl) styleEl.remove();
      return;
    }
    if (!styleEl) {
      styleEl = document.createElement("style");
      styleEl.id = STYLE_ID;
      if (rootNode === document) {
        (document.head || document.documentElement).appendChild(styleEl);
      } else {
        rootNode.appendChild(styleEl);
      }
    }
    if (styleEl.textContent !== cssText) {
      styleEl.textContent = cssText;
    }
  }

  function scanShadowRoots(node) {
    if (!node || node.nodeType !== 1) return;
    if (node.shadowRoot) {
      observedShadowRoots.add(node.shadowRoot);
      applyStyleToRoot(node.shadowRoot, lastAppliedCss);
    }
    const children = node.children;
    if (!children) return;
    for (let i = 0; i < children.length; i++) {
      scanShadowRoots(children[i]);
    }
  }

  async function refreshFromStorage() {
    try {
      const storage = await api.storage.local.get(["global", "siteOverrides", "uploadedFonts"]);
      const cfg = HFRCatalog.getEffectiveConfig(storage, getHostname());
      const fontMeta = HFRCatalog.resolveFontMeta(
        cfg.fontId,
        cfg.customFontName,
        storage.uploadedFonts || []
      );

      if (cfg.enabled && fontMeta && fontMeta.category === "uploaded") {
        await ensureUploadedFontLoaded(fontMeta, cfg.targetMode);
      }

      lastAppliedCss = buildCss(cfg, fontMeta);
      applyStyleToRoot(document, lastAppliedCss);

      // Update any discovered open Shadow DOM roots
      for (const sr of observedShadowRoots) {
        if (sr.isConnected) {
          applyStyleToRoot(sr, lastAppliedCss);
        } else {
          observedShadowRoots.delete(sr);
        }
      }
    } catch (_) {}
  }

  // Apply immediately at document_start
  refreshFromStorage();

  // Re-ensure style stays attached once <head> exists and scan initial Shadow DOMs
  document.addEventListener("DOMContentLoaded", () => {
    applyStyleToRoot(document, lastAppliedCss);
    if (document.body) scanShadowRoots(document.body);
  });

  // Live react to popup changes across all open tabs with zero reload
  api.storage.onChanged.addListener(() => {
    refreshFromStorage();
  });

  // Lightweight observer for dynamically mounted Shadow DOM hosts on SPAs
  const observer = new MutationObserver((mutations) => {
    if (!lastAppliedCss) return;
    for (const m of mutations) {
      for (const n of m.addedNodes) {
        if (n.nodeType === 1) {
          if (n.shadowRoot) {
            observedShadowRoots.add(n.shadowRoot);
            applyStyleToRoot(n.shadowRoot, lastAppliedCss);
          }
        }
      }
    }
  });

  if (document.documentElement) {
    observer.observe(document.documentElement, { childList: true, subtree: true });
  }
})();
