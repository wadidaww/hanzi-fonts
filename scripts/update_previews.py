#!/usr/bin/env python3
"""
Synchronize preview.html (Indonesian) and preview_en.html (English) with the
latest compiled WOFF2 fonts in dist/ and expanded dictionaries (dictionary.json / dictionary_en.json).
"""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = REPO_ROOT / "dist"


def update_preview_file(
    html_path: Path,
    reg_woff2_path: Path,
    bold_woff2_path: Path,
    dict_path: Path,
    gloss_key: str,
    word_count_label: int,
):
    html = html_path.read_text(encoding="utf-8")
    reg_b64 = base64.b64encode(reg_woff2_path.read_bytes()).decode("ascii")
    bold_b64 = base64.b64encode(bold_woff2_path.read_bytes()).decode("ascii")

    # 1. Replace the two @font-face base64 WOFF2 payloads (Regular first, Bold second)
    b64_idx = 0
    replacements = [reg_b64, bold_b64]

    def _repl_b64(match: re.Match) -> str:
        nonlocal b64_idx
        val = replacements[b64_idx]
        b64_idx += 1
        return f"data:font/woff2;base64,{val}"

    html, n_b64 = re.subn(r"data:font/woff2;base64,[A-Za-z0-9+/=]+", _repl_b64, html, count=2)
    assert n_b64 == 2, f"Expected 2 base64 @font-face blocks in {html_path}, replaced {n_b64}"

    # 2. Replace DICT_DATA inline JSON with all 20,993 characters + all word ligatures
    raw_dict = json.loads(dict_path.read_text(encoding="utf-8"))
    compact_dict = json.dumps(
        {"chars": raw_dict["chars"], "words": raw_dict["words"]},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    html, n_dict = re.subn(
        r"const DICT_DATA = \{.*\};",
        lambda _m: f"const DICT_DATA = {compact_dict};",
        html,
        count=1,
    )
    assert n_dict == 1, f"Expected 1 DICT_DATA declaration in {html_path}"

    # 3. Allow searching all 20,993 characters (glossed + pinyin-only) in Dictionary Explorer
    html = html.replace(
        f".filter(([, v]) => v.{gloss_key})",
        f".filter(([, v]) => v.{gloss_key} || v.pinyin)",
    )
    html = html.replace(
        "matching ${dictTab === \"words\" ? \"multi-character words\" : \"characters with Indonesian gloss\"}",
        "matching ${dictTab === \"words\" ? \"multi-character words\" : \"Chinese characters\"}",
    )
    html = html.replace(
        "matching ${dictTab === \"words\" ? \"multi-character words\" : \"characters with English gloss\"}",
        "matching ${dictTab === \"words\" ? \"multi-character words\" : \"Chinese characters\"}",
    )

    # 4. Update header coverage badges & stats
    html = html.replace(
        ">Simplified Chinese</span>",
        ">Simplified &amp; Traditional Chinese</span>",
    )
    html = re.sub(
        r'<strong class="text-\[var\(--foreground\)\]">[0-9,]+</strong> Hanzi chars',
        '<strong class="text-[var(--foreground)]">20,992</strong> Basic CJK chars (+ 〇)',
        html,
    )
    html = re.sub(
        r'<strong class="text-\[var\(--foreground\)\]">[0-9,]+</strong> word ligatures',
        f'<strong class="text-[var(--foreground)]">{word_count_label:,}</strong> word ligatures',
        html,
    )
    html = html.replace(
        '<strong class="text-[var(--foreground)]">100%</strong> HSK 1–3 Indonesian',
        '<strong class="text-[var(--foreground)]">100%</strong> HSK 1–7 Indonesian',
    )
    html = html.replace(
        '<strong class="text-[var(--foreground)]">98.2%</strong> HSK 1–6 (100% HSK 1–3)',
        '<strong class="text-[var(--foreground)]">100%</strong> HSK 1–7 English',
    )

    html_path.write_text(html, encoding="utf-8")
    size_mb = html_path.stat().st_size / (1024 * 1024)
    print(f"Updated {html_path.name} ({size_mb:.2f} MB)")


def main():
    d_id = json.loads((REPO_ROOT / "dictionary.json").read_text(encoding="utf-8"))
    d_en = json.loads((REPO_ROOT / "dictionary_en.json").read_text(encoding="utf-8"))

    update_preview_file(
        REPO_ROOT / "preview.html",
        DIST_DIR / "HanziPinyinIDSans-Regular.woff2",
        DIST_DIR / "HanziPinyinIDSans-Bold.woff2",
        REPO_ROOT / "dictionary.json",
        "id",
        d_id["meta"]["total_words"],
    )
    update_preview_file(
        REPO_ROOT / "preview_en.html",
        DIST_DIR / "HanziPinyinENSans-Regular.woff2",
        DIST_DIR / "HanziPinyinENSans-Bold.woff2",
        REPO_ROOT / "dictionary_en.json",
        "gloss",
        d_en["meta"]["total_words"],
    )


if __name__ == "__main__":
    main()
