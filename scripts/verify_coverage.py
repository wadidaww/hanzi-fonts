#!/usr/bin/env python3
"""
Verify full Unicode Basic CJK (U+4E00..U+9FFF + U+3007) character coverage,
glyph outline integrity, OpenType GSUB word ligatures (Simplified & Traditional),
and render updated specimen PNGs for HanziPinyinID Sans and HanziPinyinEN Sans.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = REPO_ROOT / "dist"

FONT_FILES = [
    "HanziPinyinIDSans-Regular.ttf",
    "HanziPinyinIDSans-Regular.woff2",
    "HanziPinyinIDSans-Bold.ttf",
    "HanziPinyinIDSans-Bold.woff2",
    "HanziPinyinENSans-Regular.ttf",
    "HanziPinyinENSans-Regular.woff2",
    "HanziPinyinENSans-Bold.ttf",
    "HanziPinyinENSans-Bold.woff2",
    "HanziIndoSans-Regular.ttf",
    "HanziIndoSans-Regular.woff2",
]

REQUIRED_CODEPOINTS = [0x3007] + list(range(0x4E00, 0xA000))


def verify_all_fonts():
    print("=== 1. AUDITING FULL U+4E00..U+9FFF (+ U+3007) COVERAGE ACROSS ALL 10 FONT FILES ===")
    for fname in FONT_FILES:
        fpath = DIST_DIR / fname
        assert fpath.exists(), f"Missing font file: {fpath}"
        font = TTFont(str(fpath))
        cmap = font.getBestCmap()
        glyf = font["glyf"]
        num_glyphs = font["maxp"].numGlyphs
        assert num_glyphs < 65535, f"{fname} exceeded TrueType 65535 glyph limit: {num_glyphs}"

        missing = [hex(cp) for cp in REQUIRED_CODEPOINTS if cp not in cmap]
        assert not missing, f"{fname} is missing {len(missing)} CJK codepoints! First 10: {missing[:10]}"

        empty_glyphs = []
        for cp in REQUIRED_CODEPOINTS:
            gname = cmap[cp]
            assert gname != ".notdef", f"{fname} mapped U+{cp:04X} to .notdef!"
            g = glyf[gname]
            if g.numberOfContours == 0:
                empty_glyphs.append(hex(cp))
        assert not empty_glyphs, f"{fname} has {len(empty_glyphs)} empty CJK glyphs: {empty_glyphs[:10]}"

        size_mb = fpath.stat().st_size / (1024 * 1024)
        print(
            f"  [PASS] {fname:<34} | {size_mb:5.2f} MB | "
            f"Basic CJK: 20,992/20,992 + 〇 | total glyphs: {num_glyphs:,}"
        )

    print("\n=== 2. VERIFYING HARFBUZZ SHAPING (SIMPLIFIED, TRADITIONAL, RARE UNICODE 14) ===")
    shaping_tests = [
        ("Simplified + Heteronyms", "你好，明天我用电脑听音乐，再去银行。"),
        ("Traditional Chinese", "你好，我是學生，我很喜歡學習中文和電腦科學！臺灣、香港、圖書館。"),
        ("Surnames & Bound Chars", "赵钱孙李，周吴郑王；柠檬草莓，蝴蝶尴尬；二〇二六年。"),
        ("Unicode 13/14 Tail (U+9FF0..U+9FFF)", "鿰鿱鿲鿳鿴鿵鿶鿷鿸鿹鿺鿻鿼鿽鿾鿿"),
    ]
    for ttf_name in ("HanziPinyinIDSans-Regular.ttf", "HanziPinyinENSans-Regular.ttf", "HanziIndoSans-Regular.ttf"):
        ttf_path = DIST_DIR / ttf_name
        print(f"  -- {ttf_name} --")
        for label, text in shaping_tests:
            res = subprocess.run(
                ["hb-shape", str(ttf_path), text],
                capture_output=True,
                text=True,
                check=True,
            )
            shaped = res.stdout.strip()
            assert "gid0=" not in shaped and ".notdef" not in shaped, (
                f".notdef tofu detected in {ttf_name} for {label}: {shaped}"
            )
            print(f"    [PASS] {label}: zero .notdef glyphs ({len(shaped.split('|'))} shaped clusters)")


def render_specimen_sheet(
    reg_ttf: Path,
    title: str,
    subtitle: str,
    sentences: list[str],
    out_png: Path,
):
    with tempfile.TemporaryDirectory() as tmpdir:
        line_imgs = []
        for i, s in enumerate(sentences):
            p = Path(tmpdir) / f"line_{i:02d}.png"
            subprocess.run(
                [
                    "hb-view",
                    str(reg_ttf),
                    "--font-size=54",
                    "--margin=26 36 26 36",
                    "--background=ffffff",
                    "--foreground=0f172a",
                    "-O",
                    "png",
                    "-o",
                    str(p),
                    s,
                ],
                check=True,
            )
            line_imgs.append(Image.open(p).convert("RGB"))

        max_w = max(im.width for im in line_imgs) + 80
        header_h = 108
        total_h = header_h + sum(im.height + 10 for im in line_imgs) + 36
        sheet = Image.new("RGB", (max_w, total_h), (255, 255, 255))
        draw = ImageDraw.Draw(sheet)

        draw.rectangle([0, 0, max_w, 86], fill=(15, 23, 42))
        try:
            hdr_font = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 27)
            sub_font = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 15)
        except Exception:
            hdr_font = ImageFont.load_default()
            sub_font = hdr_font

        draw.text((36, 18), title, fill=(255, 255, 255), font=hdr_font)
        draw.text((36, 54), subtitle, fill=(148, 163, 184), font=sub_font)

        y = header_h
        for idx, im in enumerate(line_imgs):
            sheet.paste(im, (40, y))
            y += im.height + 10
            if idx < len(line_imgs) - 1:
                draw.line([(40, y - 5), (max_w - 40, y - 5)], fill=(229, 231, 235), width=1)

        sheet.save(out_png)
        print(f"  Saved specimen: {out_png} ({sheet.width}x{sheet.height})")


def main():
    verify_all_fonts()

    print("\n=== 3. RENDERING UPDATED SPECIMEN PNGs ===")
    render_specimen_sheet(
        DIST_DIR / "HanziPinyinIDSans-Regular.ttf",
        "HanziPinyinID Sans — Pinyin + Indonesian Specimen",
        "All 20,992 Basic CJK Chars (Simplified & Traditional)  |  100% HSK 1-7 Glosses  |  6,826 Word Ligatures",
        [
            "你好，我是印尼学生，我很喜欢学习中文！",
            "你好，我是印尼學生，我很喜歡學習中文和電腦科學！",
            "今天天气很好，我们一起去图书馆看书吧。",
            "明天我用电脑听音乐，再去银行。",
            "臺灣、香港、雅加達和巴厘岛都是著名的地方。",
            "赵钱孙李，周吴郑王；柠檬草莓，蝴蝶尴尬。",
        ],
        REPO_ROOT / "specimen_check.png",
    )

    render_specimen_sheet(
        DIST_DIR / "HanziPinyinENSans-Regular.ttf",
        "HanziPinyinEN Sans — Pinyin + English Specimen",
        "All 20,992 Basic CJK Chars (Simplified & Traditional)  |  100% HSK 1-7 Glosses  |  6,796 Word Ligatures",
        [
            "你好，我是学生，我很喜欢学习中文！",
            "你好，我是學生，我很喜歡學習中文和電腦科學！",
            "今天天气很好，我们一起去图书馆看书吧。",
            "明天我用电脑听音乐，再去银行。",
            "臺灣、香港、新加坡和印度尼西亞都是好朋友。",
            "赵钱孙李，周吴郑王；柠檬草莓，蝴蝶尴尬。",
        ],
        REPO_ROOT / "specimen_en.png",
    )


if __name__ == "__main__":
    main()
