# Hanzi & Custom Font Replacer — Chrome Extension (Manifest V3)

Replace fonts on any website instantly with your chosen font — including our bundled **HanziPinyinID Sans**, **HanziPinyinEN Sans**, and **HanziIndo Sans** learning fonts, any system font, or your own uploaded `.ttf` / `.otf` / `.woff2` font files.

## Features

- **5 Bundled Hanzi Fonts (Zero OS Setup)**:
  - `HanziPinyinID Sans` (Regular & Bold) — Pinyin on top, Indonesian word/character translations below
  - `HanziPinyinEN Sans` (Regular & Bold) — Pinyin on top, English word/character translations below
  - `HanziIndo Sans` (Regular) — Indonesian translations directly on top
- **Any System or Custom Font**: Pick common system fonts, type any font installed on your computer, or **upload local `.ttf` / `.otf` / `.woff` / `.woff2` files** directly inside the popup.
- **Global & Per-Site Rules**: Toggle font replacement across all websites, or set a custom font / pause replacement for a specific domain.
- **All Text vs. Chinese Only (`CJK`) Mode**: Replace every font on the website, or restrict replacement via `unicode-range` so only Chinese characters change while Latin/UI menus stay untouched.
- **Word Translations (`liga` + `calt`) Toggle**: Flip between multi-character word translations (`电脑 → computer/komputer`, `银行 → bank`) and literal character-by-character glosses live without reloading.
- **Preserve Icon Fonts**: Keeps Material Icons, FontAwesome, Octicons, KaTeX math, and SVGs intact.
- **Live Typography Sliders**: Adjust Line Height (prevents stacked Pinyin/translations from clipping) and Font Size Boost (`100%–180%`) with instant live updates across all open tabs and Shadow DOMs.

## Installation in Google Chrome (or Edge / Brave / Arc)

1. Open `chrome://extensions` in your browser.
2. Enable **Developer mode** (toggle in the top-right corner).
3. Click **Load unpacked**.
4. Select the `chrome-extension/` folder.
5. Pin **Hanzi & Custom Font Replacer** to your toolbar and click it on any webpage!
