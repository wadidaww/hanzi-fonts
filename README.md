# Hanzi Fonts (`hanzi-fonts`)

Open-source Simplified & Traditional Chinese (`简体中文` & `繁體中文` — **100% of Unicode Basic CJK Unified Ideographs `U+4E00–U+9FFF`** + `〇`) sans-serif OpenType/TrueType fonts with built-in Indonesian & English translations (and Pinyin), derived from **Noto Sans CJK / Source Han Sans SC**.

---

## 1. HanziIndo Sans (Indonesian Translation on Top)

Displays **Indonesian translations directly above** each Chinese character and multi-character word via OpenType `ccmp` + `liga` word-level ligatures, with a subtle underline bar grouping multi-character words.

![HanziIndo Sans Close-Up](hanzi-indo/previews/closeup.png)

> Open `hanzi-indo/preview.html` in a browser for an interactive live type tester and ligature toggle.

### Included Font Files (`dist/`)
| File | Weight | Format | Size |
|------|--------|--------|------|
| `dist/HanziIndoSans-Regular.ttf` | Regular (400) | TrueType / OpenType | ~10.48 MB |
| `dist/HanziIndoSans-Regular.woff2` | Regular (400) | Web Font (WOFF2) | ~3.42 MB |

### Coverage & Build (`hanzi-indo/`)
- **20,992 / 20,992** Basic CJK Unified Ideographs (`U+4E00–U+9FFF`, Simplified & Traditional Chinese) + `〇` (`U+3007`)
- **14,132** single Chinese characters with concise Indonesian glosses (**100% of HSK 1–7**)
- **15,748** multi-character Chinese words (2–5 characters, Simplified & Traditional: HSK 2.0 & 3.0 Levels 1–9 + modern/Indonesian terms) using OpenType `ccmp` + `liga` across `DFLT`, `hani` (`dflt`/`ZHS `/`ZHT `/`ZHH `), and `latn`
- Glosses derived from **CC-CIDICT v1.29** (CC BY-SA 4.0), **ayoMandarin** (CC BY-SA 4.0), **complete-hsk-vocabulary** (MIT), **Unicode Unihan**, and curated overrides
- Rebuild after editing `hanzi-indo/data/vocab.json`:
  ```bash
  python3 hanzi-indo/build_font.py
  python3 hanzi-indo/verify_font.py
  ```

![HanziIndo Sans Specimen Sheet](hanzi-indo/previews/specimen_sheet.png)

---

## 2. HanziPinyinID Sans (Pinyin Above + Indonesian Below)

A Simplified & Traditional Chinese sans-serif font family (**Regular** & **Bold**) derived from Noto Sans CJK / Source Han Sans SC that renders:
- **Pinyin with tone marks** centered above each Chinese character
- **Indonesian translations** centered below each Chinese character or multi-character word

![HanziPinyinID Sans Specimen](specimen_check.png)

> Open `preview.html` in any browser for an interactive live type tester, Word vs. Character-by-Character OpenType toggle, and searchable dictionary explorer.

### Included Font Files (`dist/`)

| File | Weight | Format | Size |
|------|--------|--------|------|
| `dist/HanziPinyinIDSans-Regular.ttf` | Regular (400) | TrueType / OpenType | ~9.57 MB |
| `dist/HanziPinyinIDSans-Bold.ttf` | Bold (700) | TrueType / OpenType | ~9.52 MB |
| `dist/HanziPinyinIDSans-Regular.woff2` | Regular (400) | Web Font (WOFF2) | ~3.08 MB |
| `dist/HanziPinyinIDSans-Bold.woff2` | Bold (700) | Web Font (WOFF2) | ~3.16 MB |

### Coverage

- **20,992 / 20,992** Basic CJK Unified Ideographs (`U+4E00–U+9FFF`, Simplified & Traditional) + `〇` (`U+3007`), including **20,925** tone-marked Mandarin Pinyin readings
- **13,501** single-character Indonesian glosses (**100% of HSK 1–7** characters)
- **6,826** multi-character Chinese words (2–5 characters, Simplified & Traditional) via OpenType `liga` + `calt` ligatures, with:
  - Context-aware per-character Pinyin (including heteronyms such as `银行` *yín háng* vs `行` *xíng*, and `音乐` *yīn yuè* vs `乐` *lè*)
  - A subtle word-grouping hairline bar
  - Unified Indonesian word translation centered underneath

---

## 3. HanziPinyinEN Sans (Pinyin Above + English Below)

A Simplified & Traditional Chinese sans-serif font family (**Regular** & **Bold**) derived from Noto Sans CJK / Source Han Sans SC that renders:
- **Pinyin with tone marks** centered above each Chinese character
- **English word & character translations** centered below each Chinese character or multi-character word

![HanziPinyinEN Sans Specimen](specimen_en.png)

> Open `preview_en.html` in any browser for an interactive live type tester, Word vs. Character-by-Character OpenType toggle, and searchable English dictionary explorer.

### Included Font Files (`dist/`)

| File | Weight | Format | Size |
|------|--------|--------|------|
| `dist/HanziPinyinENSans-Regular.ttf` | Regular (400) | TrueType / OpenType | ~9.46 MB |
| `dist/HanziPinyinENSans-Bold.ttf` | Bold (700) | TrueType / OpenType | ~9.41 MB |
| `dist/HanziPinyinENSans-Regular.woff2` | Regular (400) | Web Font (WOFF2) | ~3.13 MB |
| `dist/HanziPinyinENSans-Bold.woff2` | Bold (700) | Web Font (WOFF2) | ~3.17 MB |

### Coverage

- **20,992 / 20,992** Basic CJK Unified Ideographs (`U+4E00–U+9FFF`, Simplified & Traditional) + `〇` (`U+3007`), including **20,925** tone-marked Mandarin Pinyin readings
- **14,078** single-character English glosses (**100% of HSK 1–7** characters)
- **6,796** multi-character Chinese words (2–5 characters, Simplified & Traditional) via OpenType `liga` + `calt` ligatures, with context-aware heteronym Pinyin and a subtle word-grouping hairline bar

---

## 4. Google Chrome Extension (`chrome-extension/`)

Replace fonts on any website live with any of the 5 bundled Hanzi fonts (no OS install required), any installed system font, or your own uploaded `.ttf` / `.otf` / `.woff` / `.woff2` files.

- **Features**: Global or per-site overrides, **All Website Text** vs. **Chinese Only (`CJK` `unicode-range`)** mode, live Word Ligatures (`liga`/`calt`) toggle, icon-font preservation (Material Icons, FontAwesome, SVG, KaTeX), Line Height & Font Size Boost sliders, Shadow DOM support, and a live preview inside the popup.
- **Quick Install (Chrome / Edge / Brave / Arc)**:
  1. Open `chrome://extensions` and enable **Developer mode**.
  2. Click **Load unpacked** and select the `chrome-extension/` folder (or download and extract `dist/hanzi-font-replacer-chrome-extension.zip`).
  3. See [`chrome-extension/README.md`](chrome-extension/README.md) for full details.

---

## Installation

### Desktop (Windows / macOS / Linux)
1. Install any `.ttf` files from `dist/`:
   - **Windows**: Right-click `.ttf` files → **Install** (or **Install for all users**).
   - **macOS**: Double-click `.ttf` files → **Install Font** in Font Book.
   - **Linux**: Copy `.ttf` files to `~/.local/share/fonts/` and run `fc-cache -fv`.
2. Select **HanziIndo Sans**, **HanziPinyinID Sans**, or **HanziPinyinEN Sans** in your app.
   - **Microsoft Word**: To enable multi-character word translations (`你好`, `电脑`, `图书馆`), open **Font → Advanced → Ligatures → Standard Only**.
   - **macOS apps, LibreOffice, Figma, Chrome, Firefox, Safari**: Word translations (`liga` + `calt`) are enabled automatically by default!

### Web / CSS
```css
@font-face {
  font-family: "HanziPinyinEN Sans";
  src: url("./dist/HanziPinyinENSans-Regular.woff2") format("woff2"),
       url("./dist/HanziPinyinENSans-Regular.ttf") format("truetype");
  font-weight: 400;
  font-style: normal;
}

@font-face {
  font-family: "HanziPinyinEN Sans";
  src: url("./dist/HanziPinyinENSans-Bold.woff2") format("woff2"),
       url("./dist/HanziPinyinENSans-Bold.ttf") format("truetype");
  font-weight: 700;
  font-style: normal;
}

/* Word translation mode (default) */
.hanzi-word-mode {
  font-family: "HanziPinyinEN Sans", sans-serif;
  font-feature-settings: "liga" 1, "calt" 1;
  line-height: 2.1;
}

/* Character-by-character literal mode */
.hanzi-char-mode {
  font-family: "HanziPinyinEN Sans", sans-serif;
  font-feature-settings: "liga" 0, "calt" 0;
  line-height: 2.1;
}
```

## Customizing Dictionaries & Rebuilding (`HanziPinyinID` / `HanziPinyinEN`)

Edit `dictionary.json` (Indonesian) or `dictionary_en.json` (English), then regenerate the TTF and WOFF2 fonts and self-contained HTML previews:

```bash
python3 scripts/build_fonts.py --lang id   # Indonesian edition
python3 scripts/build_fonts.py --lang en   # English edition
python3 scripts/build_fonts.py --lang all  # Both editions
python3 scripts/update_previews.py         # Sync preview.html & preview_en.html
python3 scripts/verify_coverage.py         # Verify 20,992/20,992 Basic CJK coverage & specimens
```

## Licenses & Attribution

- Base glyph outlines: **Noto Sans CJK / Source Han Sans SC v2.005** (SIL Open Font License 1.1)
- Pinyin, Indonesian & English dictionary sources: curated entries + **CC-CEDICT** (CC BY-SA 4.0) + **CC-CIDICT v1.29** (CC BY-SA 4.0) + **Unicode Unihan Database** (Unicode License) + HSK 3.0 vocabulary datasets (`Hawreirei/LearnChinese`, `leiinc/ayoMandarin`, `drkameleon/complete-hsk-vocabulary`) + `pypinyin`.
