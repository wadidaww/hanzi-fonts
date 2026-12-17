# HanziPinyinID Sans

A Simplified Chinese sans-serif font family (**Regular** & **Bold**) derived from Noto Sans CJK SC that renders:
- **Pinyin with tone marks** centered above each Chinese character
- **Indonesian translations** centered below each Chinese character or multi-character word

![HanziPinyinID Sans Specimen](specimen_check.png)

> Open `preview.html` in any browser for an interactive live type tester, Word vs. Character-by-Character OpenType toggle, and searchable dictionary explorer.

## Included Font Files (`dist/`)

| File | Weight | Format | Size |
|------|--------|--------|------|
| `dist/HanziPinyinIDSans-Regular.ttf` | Regular (400) | TrueType / OpenType | ~1.63 MB |
| `dist/HanziPinyinIDSans-Bold.ttf` | Bold (700) | TrueType / OpenType | ~1.62 MB |
| `dist/HanziPinyinIDSans-Regular.woff2` | Regular (400) | Web Font (WOFF2) | ~0.58 MB |
| `dist/HanziPinyinIDSans-Bold.woff2` | Bold (700) | Web Font (WOFF2) | ~0.60 MB |

## Coverage

- **3,318** Simplified Chinese characters with Pinyin above
- **1,460** single-character Indonesian glosses (including **100% of HSK 1–3** characters and **71.6% of HSK 4**)
- **2,794** multi-character Chinese words (2–5 characters) via OpenType `liga` + `calt` ligatures, with:
  - Context-aware per-character Pinyin (including heteronyms such as `银行` *yín háng* vs `行` *xíng*, and `音乐` *yīn yuè* vs `乐` *lè*)
  - A subtle word-grouping hairline bar
  - Unified Indonesian word translation centered underneath

## Installation

### Desktop (Windows / macOS / Linux)
1. Install `dist/HanziPinyinIDSans-Regular.ttf` and `dist/HanziPinyinIDSans-Bold.ttf`:
   - **Windows**: Right-click both `.ttf` files → **Install** (or **Install for all users**).
   - **macOS**: Double-click both `.ttf` files → **Install Font** in Font Book.
   - **Linux**: Copy both `.ttf` files to `~/.local/share/fonts/` and run `fc-cache -fv`.
2. Select **HanziPinyinID Sans** in your app.
   - **Microsoft Word**: To enable multi-character word translations (`你好 → halo`, `电脑 → komputer`), open **Font → Advanced → Ligatures → Standard Only**.
   - **macOS apps, LibreOffice, Figma, Chrome, Firefox, Safari**: Word translations (`liga` + `calt`) are enabled automatically by default!

### Web / CSS
```css
@font-face {
  font-family: "HanziPinyinID Sans";
  src: url("./dist/HanziPinyinIDSans-Regular.woff2") format("woff2"),
       url("./dist/HanziPinyinIDSans-Regular.ttf") format("truetype");
  font-weight: 400;
  font-style: normal;
}

@font-face {
  font-family: "HanziPinyinID Sans";
  src: url("./dist/HanziPinyinIDSans-Bold.woff2") format("woff2"),
       url("./dist/HanziPinyinIDSans-Bold.ttf") format("truetype");
  font-weight: 700;
  font-style: normal;
}

/* Word translation mode (default) */
.hanzi-word-mode {
  font-family: "HanziPinyinID Sans", sans-serif;
  font-feature-settings: "liga" 1, "calt" 1;
  line-height: 2.1;
}

/* Character-by-character literal mode */
.hanzi-char-mode {
  font-family: "HanziPinyinID Sans", sans-serif;
  font-feature-settings: "liga" 0, "calt" 0;
  line-height: 2.1;
}
```

## Customizing the Dictionary & Rebuilding

You can add or edit any character or word translation in `dictionary.json` (or `scripts/build_dictionary.py`), then regenerate all TTF and WOFF2 fonts in ~40 seconds:

```bash
python3 scripts/build_fonts.py
```

## Licenses & Attribution

- Base glyph outlines: **Noto Sans CJK SC** (SIL Open Font License 1.1)
- Pinyin & Indonesian dictionary sources: curated entries + HSK 3.0 Indonesian datasets (`Hawreirei/LearnChinese`, `leiinc/ayoMandarin`, CC-CEDICT adaptations under CC BY-SA 4.0) + `pypinyin`.
