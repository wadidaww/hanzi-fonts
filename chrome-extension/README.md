# Hanzi & Custom Font Replacer — Pinyin and English for Chrome and Firefox

Read Chinese web pages with tone-marked Mandarin Pinyin above the characters and English meanings below. The extension includes [HanziPinyinEN Sans](../README.md#hanzipinyinen-sans-font-downloads) and two Indonesian font families. You don’t need to install fonts on your computer.

[Download for Chromium browsers](https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/hanzi-font-replacer-chrome-extension.zip) · [Download for Firefox](https://github.com/wadidaww/hanzi-fonts/raw/refs/heads/main/dist/hanzi-font-replacer-firefox-extension.zip) · [Desktop and web fonts](../README.md)

## Chromium browsers

Use the same Chromium ZIP for the following desktop browsers. Extract it to a permanent folder. From a repository checkout, you can use the `chrome-extension/` folder directly.

| Browser | Extensions page |
| --- | --- |
| Google Chrome | `chrome://extensions` |
| Microsoft Edge | `edge://extensions` |
| Brave | `brave://extensions` |
| Opera | `opera://extensions` |
| Vivaldi | `vivaldi://extensions` |
| Arc | Open **Manage Extensions** from the Extensions menu. |

Turn on **Developer mode**, click **Load unpacked** and select the folder that directly contains `manifest.json`. Pin **Hanzi & Custom Font Replacer** in the extensions menu, then open or refresh a web page containing Chinese text.

## Firefox desktop

Use the Firefox ZIP on Firefox 140 or newer. It contains Firefox background scripts in place of the Chromium service worker.

1. Open `about:debugging` and select **This Firefox**.
2. Click **Load Temporary Add-on** and choose `hanzi-font-replacer-firefox-extension.zip`. You can also extract the Firefox ZIP and select its `manifest.json`.
3. Open a normal web page and choose **Hanzi & Custom Font Replacer** from the extensions menu. Allow site access if prompted, then refresh the page.

The ZIP is unsigned. Firefox removes it when you restart the browser. Load the ZIP again for another session. Standard Firefox requires [Mozilla signing](https://extensionworkshop.com/documentation/publish/signing-and-distribution-overview/) for permanent installation.

## Show Pinyin and English on web pages

The initial setting is **HanziPinyinID Sans (Regular)** with Indonesian meanings on **All Sites**. To switch to English, open the extension and use these settings.

| Control | Setting | What it does |
| --- | --- | --- |
| **Selected Font** | **HanziPinyinEN Sans (Regular)** or **(Bold)** | Shows Pinyin above Hanzi and English below. |
| **Apply To** | **Chinese Only (CJK)** | Limits the bundled font to CJK characters and punctuation. |
| **Word Translations (Ligatures)** | On | Groups supported words under a single meaning. |
| **Line Height** | Start at **2.1** | Leaves room for both lines of annotations. |

<img src="../docs/chrome-extension.png" width="388" alt="Font Replacer popup with HanziPinyinEN Sans Regular, Chinese Only and Word Translations selected. The preview shows 你好 with nǐ hǎo above and hello below.">

[Test the extension on Simplified and Traditional Chinese text](../README.md#try-the-extension-on-this-page) and compare the Pinyin and English meanings with the examples.

Try switching **Word Translations (Ligatures)** off and on. In **Live Preview**, 你好 changes between “you” and “good” as separate characters and “hello” as a word. In both modes, copying the text gives you 你好.

## Use the extension on just one site

1. Open the site where you want to read Chinese.
2. In the popup, select **All Sites** and turn off the switch at the top.
3. Select the tab labeled with the site’s hostname and turn the switch back on. Choose the font and settings for that site.

To pause a single site while keeping the extension on elsewhere, leave **All Sites** enabled and turn off the switch under the hostname. Choose **Reset to Global** to remove the site’s rule. You can review saved rules under **Per-Site Rules**.

## Other fonts and display options

- **Indonesian meanings** — Choose **HanziPinyinID Sans** (Regular or Bold) for Pinyin above and Indonesian below, or **HanziIndo Sans** (Regular) for Indonesian above the characters.
- **System fonts** — Pick a preset or select **Custom installed font name…** and enter the exact font family name.
- **Local font files** — Click **+ Upload Font** to use a TTF, OTF, WOFF or WOFF2 file up to 5 MB. Choose WOFF2 if your TTF is too large.
- **All Website Text** — Apply the font beyond CJK characters. Leave **Preserve Icon Fonts** on to exclude common icon fonts, SVGs and math elements.
- **Font Size Boost** — Increase the page’s base font size from 100% to 180%. Pages with fixed text sizes may respond better to browser zoom.

## Site access and privacy

The [Manifest V3 extension](manifest.json) runs a [content script](content.js) on permitted pages and frames to apply font styles. It uses the active tab’s hostname for site rules and stores your preferences and uploaded fonts in local extension storage (`storage.local`). The bundled fonts contain the readings and meanings. No translation service receives the page text.

## Troubleshooting

| Problem | What to try |
| --- | --- |
| A Chromium browser can’t find the manifest | Extract the ZIP and select the folder containing `manifest.json` alongside `popup/` and `fonts/`. |
| The popup changes but the page doesn’t | Refresh the page and check the browser’s site permissions and the site’s rule. Internal pages, extension stores and other protected sites can block extensions. Text inside images won’t change. |
| Firefox reports a missing background script or a service worker error | Use the Firefox ZIP. The source folder and Chrome ZIP use a Chromium manifest. |
| You see Indonesian instead of English | Select **HanziPinyinEN Sans**. Check the hostname tab for a rule overriding **All Sites**. |
| Pinyin or meanings overlap | Increase **Line Height**. If the site fixes the height of a text box, try a smaller **Font Size Boost**. |
| Some meanings are missing | Enable **Word Translations (Ligatures)** and try 电脑 or 電腦 (“computer”). The font can only group words in its dictionary. Separate HTML elements can also break a word across text runs. |

## Build and test both packages

From the repository root, run the following commands with Python 3.

```sh
python3 scripts/build_extensions.py
python3 tests/test_extensions.py
```

The builder uses the [shared source manifest](manifest.json) and writes both ZIPs to [dist/](../dist/). The tests compare each archive with a fresh build and check the manifest, scripts, icons and bundled fonts. To try a change, reload the unpacked source in Chromium or remove the old temporary add-on and load the rebuilt Firefox ZIP.

For an optional Firefox smoke test, install Selenium 4.55 or newer in a Python environment with Firefox and geckodriver available. Run `python3 tests/firefox_smoke.py`. It temporarily installs the ZIP in a fresh profile, checks the default font on a local page and loads the English web font.
