# Hanzi Fonts — Chrome extension and Pinyin fonts with English meanings

Read Simplified and Traditional Chinese with **Mandarin Pinyin above the Hanzi and English meanings below**. The **Hanzi & Custom Font Replacer** Chrome extension includes the **HanziPinyinEN Sans** font. You can also use it in documents or embed it on a website.

**[Download the Chrome extension (ZIP)][extension]** · **[Download the English font (TTF)][en-reg]** · [See full sentences](specimen_en.png)

![HanziPinyinEN Sans shows 电脑 as diàn nǎo (computer) and 银行 as yín háng (bank) alongside their individual character readings.](docs/pinyin-english.png)

With word translations on, **电脑** (*diàn nǎo*) means “computer.” Turn them off to see **电** (“electric”) and **脑** (“brain”) separately. Word mode also changes the pronunciation of **行** from *xíng* on its own to *háng* in **银行** (*yín háng*, “bank”).

## Chrome extension for Pinyin and English

The extension bundles all five font files, so you can start reading Chinese web pages without installing a system font.

1. [Download the extension ZIP][extension] and extract it to a folder you can keep.
2. Open `chrome://extensions`, enable **Developer mode**, click **Load unpacked** and select the extracted folder containing `manifest.json`.
3. Open a page with Chinese text and click **Hanzi & Custom Font Replacer** in Chrome’s Extensions menu.
4. Under **Selected Font**, switch from the Indonesian default to **HanziPinyinEN Sans (Regular)** or **HanziPinyinEN Sans (Bold)**.
5. Choose **Chinese Only (CJK)** and leave **Word Translations (Ligatures)** on to see meanings for whole words.

The extension starts on **All Sites**. [See the popup, set up just one site or troubleshoot the extension](chrome-extension/README.md).

## HanziPinyinEN Sans font downloads

Use **TTF** for desktop apps and **WOFF2** for websites. Both weights include tone marks and the same English dictionary.

| Weight | Desktop font | Web font |
| --- | --- | --- |
| Regular (400) | [Regular TTF][en-reg] | [Regular WOFF2][en-reg-web] |
| Bold (700) | [Bold TTF][en-bold] | [Bold WOFF2][en-bold-web] |

**Try your own text.** Right-click the [interactive English preview][preview], choose **Save link as…** and open the saved `preview_en.html` in a browser. Paste `你好，我是学生。` or `你好，我是學生。` to compare word and character mode. You can also search the dictionary for “student.”

### Install the font on Windows, macOS or Linux

- **Windows** — Right-click the downloaded TTF and choose **Install**.
- **macOS** — Double-click the TTF and click **Install Font** in Font Book.
- **Linux** — Copy the TTF to `~/.local/share/fonts/` and run `fc-cache -fv`.

Select **HanziPinyinEN Sans** in your app and type `电脑`. If you see two separate meanings, enable standard ligatures. In Microsoft Word, open **Font → Advanced → Ligatures → Standard Only**. Increase line spacing if the Pinyin or English is cut off.

### How much Chinese does the font cover?

All three font families contain every character in the Basic CJK Unified Ideographs block (`U+4E00–U+9FFF`, 20,992 characters) plus 〇 (`U+3007`). The [English dictionary](dictionary_en.json) includes **20,925 character readings**, **14,078 single-character meanings** and **6,796 words** of two to five characters.

The font uses OpenType ligatures to group words it recognizes. Other characters can appear with just Pinyin or with no annotation. The meanings are short dictionary entries, so they won’t translate a whole sentence. Copying the text preserves the original Chinese.

## Indonesian fonts for learning Chinese

| Font | What you see | TTF | WOFF2 |
| --- | --- | --- | --- |
| [HanziPinyinID Sans](specimen_check.png) | Pinyin above, Indonesian below | [Regular][id-reg] · [Bold][id-bold] | [Regular][id-reg-web] · [Bold][id-bold-web] |
| [HanziIndo Sans](hanzi-indo/previews/closeup.png) | Indonesian above the Hanzi | [Regular][indo-reg] | [Regular][indo-reg-web] |

- **HanziPinyinID Sans** includes 13,501 character meanings and 6,826 words. Save the [Indonesian Pinyin preview][id-preview] as `preview.html` and open it locally to explore the dictionary.
- **HanziIndo Sans** includes 14,132 character meanings and 15,748 words. [View the specimen sheet](hanzi-indo/previews/specimen_sheet.png) or open [hanzi-indo/preview.html](hanzi-indo/preview.html) locally with the repository’s `dist/` folder in place.

## Use the English web font in CSS

Save the [Regular][en-reg-web] and [Bold][en-bold-web] WOFF2 files in a `dist/` folder next to your stylesheet. The example uses the same Chinese text twice so you can compare the two readings.

```css
@font-face {
  font-family: "HanziPinyinEN Sans";
  src: url("./dist/HanziPinyinENSans-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: swap;
}

@font-face {
  font-family: "HanziPinyinEN Sans";
  src: url("./dist/HanziPinyinENSans-Bold.woff2") format("woff2");
  font-weight: 700;
  font-display: swap;
}

.hanzi {
  font-family: "HanziPinyinEN Sans", sans-serif;
  font-feature-settings: "liga" 1, "calt" 1;
  line-height: 2.1;
}

.hanzi.characters {
  font-feature-settings: "liga" 0, "calt" 0;
}
```

```html
<p lang="zh-Hans" class="hanzi">电脑 银行</p>
<p lang="zh-Hans" class="hanzi characters">电脑 银行</p>
```

## Customize the dictionaries and rebuild the fonts

The [prebuilt fonts](dist/) are ready to use. To change a reading or meaning, edit [dictionary_en.json](dictionary_en.json) for English, [dictionary.json](dictionary.json) for Indonesian with Pinyin, or [vocab.json](hanzi-indo/data/vocab.json) for HanziIndo Sans.

The builders use Python 3, FontTools with WOFF2 support and source fonts. Check the paths for Source Han Sans SC or Noto Sans CJK in [build_fonts.py](scripts/build_fonts.py) and [build_font.py](hanzi-indo/build_font.py). The verification scripts use HarfBuzz (`hb-shape` and `hb-view`) and Pillow.

From the repository root, run the build for the family you changed.

```bash
python3 scripts/build_fonts.py --lang en  # Use id for Indonesian or all for both
python3 scripts/update_previews.py        # Refresh both Pinyin previews
python3 scripts/verify_coverage.py        # Check all fonts and render specimens
```

For HanziIndo Sans, run these commands instead.

```bash
python3 hanzi-indo/build_font.py
python3 hanzi-indo/verify_font.py
```

To test a rebuilt font in Chrome, copy its WOFF2 file from `dist/` to `chrome-extension/fonts/`, reload the unpacked extension and refresh the page.

## Licenses and attribution

- Glyph outlines come from Noto Sans CJK and Source Han Sans SC v2.005 (SIL Open Font License 1.1).
- Readings and meanings draw on curated entries, CC-CEDICT and CC-CIDICT v1.29 (CC BY-SA 4.0), the Unicode Unihan Database (Unicode License) and `pypinyin`.
- HSK vocabulary sources include [Hawreirei/LearnChinese](https://github.com/Hawreirei/LearnChinese), [leiinc/ayoMandarin](https://github.com/leiinc/ayoMandarin) (CC BY-SA 4.0) and [drkameleon/complete-hsk-vocabulary](https://github.com/drkameleon/complete-hsk-vocabulary) (MIT).

[extension]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/hanzi-font-replacer-chrome-extension.zip
[en-reg]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/HanziPinyinENSans-Regular.ttf
[en-bold]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/HanziPinyinENSans-Bold.ttf
[en-reg-web]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/HanziPinyinENSans-Regular.woff2
[en-bold-web]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/HanziPinyinENSans-Bold.woff2
[id-reg]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/HanziPinyinIDSans-Regular.ttf
[id-bold]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/HanziPinyinIDSans-Bold.ttf
[id-reg-web]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/HanziPinyinIDSans-Regular.woff2
[id-bold-web]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/HanziPinyinIDSans-Bold.woff2
[indo-reg]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/HanziIndoSans-Regular.ttf
[indo-reg-web]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/HanziIndoSans-Regular.woff2
[preview]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/preview_en.html
[id-preview]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/preview.html
