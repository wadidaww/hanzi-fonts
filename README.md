# Hanzi Fonts — Chrome and Firefox extensions for Pinyin and English

Use **Hanzi & Custom Font Replacer** to read Simplified and Traditional Chinese on the web. The extension shows **Mandarin Pinyin above the Hanzi and English meanings below** using the bundled **HanziPinyinEN Sans** font. No system font installation is needed.

**[Chrome, Edge, Brave, Opera and Vivaldi (ZIP)][extension]** · **[Firefox (temporary ZIP)][firefox]** · [English font (TTF)][en-reg]

## Install the browser extension

### Chrome, Edge, Brave, Opera and Vivaldi

1. Extract the [Chromium extension ZIP][extension] to a folder you can keep.
2. Open your browser’s extensions manager (`chrome://extensions` in Chrome) and enable **Developer mode**. [Find your browser’s extensions page](chrome-extension/README.md#chromium-browsers).
3. Click **Load unpacked** and select the extracted folder containing `manifest.json`.
4. Pin **Hanzi & Custom Font Replacer** from the extensions menu and refresh a page with Chinese text.

### Firefox desktop (140 or newer)

1. Download the [Firefox ZIP][firefox] and leave it zipped.
2. Open `about:debugging#/runtime/this-firefox` and click **Load Temporary Add-on**.
3. Select the Firefox ZIP, then refresh a page with Chinese text.

**Firefox removes temporary add-ons on restart.** Repeat steps 2 and 3 to load it again. A permanent install in standard Firefox requires a Mozilla-signed build.

### Switch to Pinyin and English

The extension starts with Indonesian meanings on **All Sites**. Open the popup and change **Selected Font** to **HanziPinyinEN Sans (Regular)** or **HanziPinyinEN Sans (Bold)**. Choose **Chinese Only (CJK)** and keep **Word Translations (Ligatures)** on.

<p align="center">
  <img src="docs/chrome-extension.png" width="340" alt="Hanzi &amp; Custom Font Replacer in Chrome with Pinyin and English selected. The live preview shows nǐ hǎo above 你好 and hello below.">
</p>

To use the extension on just one website, turn off **All Sites**, select the site’s hostname and turn the switch back on. [Learn about site rules, custom fonts and troubleshooting](chrome-extension/README.md).

### Try the extension on this page

Refresh this README in your browser after installation. With **HanziPinyinEN Sans** and **Word Translations (Ligatures)** enabled, check the first two columns against the last two.

| Simplified Chinese | Traditional Chinese | Pinyin above | English below |
| --- | --- | --- | --- |
| 电脑 | 電腦 | diàn nǎo | computer |
| 银行 | 銀行 | yín háng | bank |
| 音乐 | 音樂 | yīn yuè | music |

If you see plain characters, check that the extension is enabled for this site. If you see Indonesian, select **HanziPinyinEN Sans** under the site’s hostname. [Troubleshoot the extension](chrome-extension/README.md#troubleshooting).

### Compare word and character translations

![HanziPinyinEN Sans shows 电脑 as diàn nǎo (computer) and 银行 as yín háng (bank) alongside their individual character readings.](docs/pinyin-english.png)

With word translations on, **电脑** (*diàn nǎo*) means “computer.” Turn them off to see **电** (“electric”) and **脑** (“brain”) separately. Word mode also changes the pronunciation of **行** from *xíng* on its own to *háng* in **银行** (*yín háng*, “bank”).

[See full sentences in Simplified and Traditional Chinese](specimen_en.png)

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

To test a rebuilt font in your browser, copy its WOFF2 file from `dist/` to `chrome-extension/fonts/`, then [rebuild and reload the extension](chrome-extension/README.md#build-and-test-both-packages).

## Licenses and attribution

- Glyph outlines come from Noto Sans CJK and Source Han Sans SC v2.005 (SIL Open Font License 1.1).
- Readings and meanings draw on curated entries, CC-CEDICT and CC-CIDICT v1.29 (CC BY-SA 4.0), the Unicode Unihan Database (Unicode License) and `pypinyin`.
- HSK vocabulary sources include [Hawreirei/LearnChinese](https://github.com/Hawreirei/LearnChinese), [leiinc/ayoMandarin](https://github.com/leiinc/ayoMandarin) (CC BY-SA 4.0) and [drkameleon/complete-hsk-vocabulary](https://github.com/drkameleon/complete-hsk-vocabulary) (MIT).

[firefox]: https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/hanzi-font-replacer-firefox-extension.zip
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
