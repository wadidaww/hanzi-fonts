/**
 * Shared font catalog and default settings for Hanzi & Custom Font Replacer.
 * Loaded in popup, content script, and background service worker.
 */
(function (root) {
  const BUNDLED_FONTS = [
    {
      id: "hanzipinyin-id-regular",
      name: "HanziPinyinID Sans (Regular)",
      shortName: "Pinyin + Indonesian (Regular)",
      family: "HFR_HanziPinyinID_Regular",
      category: "bundled",
      file: "fonts/HanziPinyinIDSans-Regular.woff2",
      format: "woff2",
      weight: 400,
      isAnnotatedHanzi: true,
      supportsLigatures: true,
      description: "Pinyin on top + Indonesian below (all 20,992 CJK chars, Simpl. & Trad., 6,826 words)",
    },
    {
      id: "hanzipinyin-id-bold",
      name: "HanziPinyinID Sans (Bold)",
      shortName: "Pinyin + Indonesian (Bold)",
      family: "HFR_HanziPinyinID_Bold",
      category: "bundled",
      file: "fonts/HanziPinyinIDSans-Bold.woff2",
      format: "woff2",
      weight: 700,
      isAnnotatedHanzi: true,
      supportsLigatures: true,
      description: "Bold weight — Pinyin on top + Indonesian below (all 20,992 CJK chars, Simpl. & Trad.)",
    },
    {
      id: "hanzipinyin-en-regular",
      name: "HanziPinyinEN Sans (Regular)",
      shortName: "Pinyin + English (Regular)",
      family: "HFR_HanziPinyinEN_Regular",
      category: "bundled",
      file: "fonts/HanziPinyinENSans-Regular.woff2",
      format: "woff2",
      weight: 400,
      isAnnotatedHanzi: true,
      supportsLigatures: true,
      description: "Pinyin on top + English below (all 20,992 CJK chars, Simpl. & Trad., 6,796 words)",
    },
    {
      id: "hanzipinyin-en-bold",
      name: "HanziPinyinEN Sans (Bold)",
      shortName: "Pinyin + English (Bold)",
      family: "HFR_HanziPinyinEN_Bold",
      category: "bundled",
      file: "fonts/HanziPinyinENSans-Bold.woff2",
      format: "woff2",
      weight: 700,
      isAnnotatedHanzi: true,
      supportsLigatures: true,
      description: "Bold weight — Pinyin on top + English below (all 20,992 CJK chars, Simpl. & Trad.)",
    },
    {
      id: "hanziindo-regular",
      name: "HanziIndo Sans (Regular)",
      shortName: "Indonesian on Top (Regular)",
      family: "HFR_HanziIndo_Regular",
      category: "bundled",
      file: "fonts/HanziIndoSans-Regular.woff2",
      format: "woff2",
      weight: 400,
      isAnnotatedHanzi: true,
      supportsLigatures: true,
      description: "Indonesian translation above each Hanzi/word (all 20,992 CJK chars, 14,132 glosses, 15,748 words)",
    },
  ];

  const SYSTEM_FONTS = [
    { id: "sys-inter", name: "System Sans (Inter / Segoe UI / SF Pro)", family: "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif", category: "system" },
    { id: "sys-georgia", name: "Georgia (Editorial Serif)", family: "Georgia, 'Times New Roman', serif", category: "system" },
    { id: "sys-arial", name: "Arial", family: "Arial, Helvetica, sans-serif", category: "system" },
    { id: "sys-verdana", name: "Verdana (Wide Legibility)", family: "Verdana, Geneva, sans-serif", category: "system" },
    { id: "sys-trebuchet", name: "Trebuchet MS", family: "'Trebuchet MS', Helvetica, sans-serif", category: "system" },
    { id: "sys-mono", name: "Monospace (JetBrains / Consolas / Menlo)", family: "'JetBrains Mono', Consolas, Menlo, Monaco, monospace", category: "system" },
    { id: "sys-comic", name: "Comic Sans MS", family: "'Comic Sans MS', 'Chalkboard SE', cursive", category: "system" },
    { id: "sys-noto-sc", name: "Noto Sans SC / PingFang / Microsoft YaHei", family: "'Noto Sans CJK SC', 'PingFang SC', 'Microsoft YaHei', sans-serif", category: "system" },
  ];

  const DEFAULT_PROFILE = {
    enabled: true,
    fontId: "hanzipinyin-id-regular",
    customFontName: "",
    targetMode: "all", // "all" | "cjk"
    wordLigatures: true,
    preserveIcons: true,
    lineHeight: 2.1, // 0 means auto (inherit site default)
    sizeScale: 100, // percentage: 100..180
  };

  const DEFAULT_STORAGE = {
    global: Object.assign({}, DEFAULT_PROFILE),
    siteOverrides: {}, // hostname -> partial/full profile override
    uploadedFonts: [], // [{ id, name, family, dataUrl, format }]
  };

  function getEffectiveConfig(storage, hostname) {
    const base = Object.assign({}, DEFAULT_PROFILE, storage.global || {});
    if (hostname && storage.siteOverrides && storage.siteOverrides[hostname]) {
      return Object.assign({}, base, storage.siteOverrides[hostname], {
        _hasSiteOverride: true,
      });
    }
    return Object.assign({}, base, { _hasSiteOverride: false });
  }

  function resolveFontMeta(fontId, customFontName, uploadedFonts) {
    const bundled = BUNDLED_FONTS.find((f) => f.id === fontId);
    if (bundled) return bundled;

    const sys = SYSTEM_FONTS.find((f) => f.id === fontId);
    if (sys) return Object.assign({ isAnnotatedHanzi: false, supportsLigatures: false }, sys);

    if (Array.isArray(uploadedFonts)) {
      const uploaded = uploadedFonts.find((f) => f.id === fontId);
      if (uploaded) {
        return Object.assign({ category: "uploaded", isAnnotatedHanzi: false, supportsLigatures: true }, uploaded);
      }
    }

    if (fontId === "custom-system" && customFontName && customFontName.trim()) {
      const cleaned = customFontName.trim().replace(/["';{}]/g, "");
      return {
        id: "custom-system",
        name: cleaned,
        family: `"${cleaned}", sans-serif`,
        category: "custom-system",
        isAnnotatedHanzi: false,
        supportsLigatures: true,
      };
    }

    return BUNDLED_FONTS[0];
  }

  root.HFRCatalog = {
    BUNDLED_FONTS,
    SYSTEM_FONTS,
    DEFAULT_PROFILE,
    DEFAULT_STORAGE,
    getEffectiveConfig,
    resolveFontMeta,
  };
})(typeof globalThis !== "undefined" ? globalThis : self);
