#!/usr/bin/env python3
"""
Verify HanziIndo Sans OpenType shaping and render visual specimen PNGs via HarfBuzz (hb-shape & hb-view).
"""

import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).parent
TTF_PATH = BASE_DIR.parent / "dist" / "HanziIndoSans-Regular.ttf"
OUT_DIR = BASE_DIR / "previews"

SENTENCES = [
    "你好，我来自印度尼西亚！",
    "我非常喜欢学习中文和中国文化。",
    "你好，我喜歡學習中文和電腦科學！（繁體中文）",
    "今天天气很好，我们一起去公园散步吧。",
    "谢谢你的帮助，不客气！",
    "明天我要坐飞机去北京旅游。",
    "人工智能技术发展得非常快。",
    "雅加达、巴厘岛和臺灣都是著名的地方。",
]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert TTF_PATH.exists(), f"Missing {TTF_PATH}"

    print("=== 1. HARFBUZZ SHAPING VERIFICATION (hb-shape) ===")
    for s in SENTENCES[:4]:
        res = subprocess.run(
            ["hb-shape", str(TTF_PATH), s],
            capture_output=True, text=True, check=True,
        )
        print(f"Input:  {s}")
        print(f"Shaped: {res.stdout.strip()}")

    print("\n=== 2. RENDERING SPECIMEN PNGs (hb-view) ===")
    line_imgs = []
    for i, s in enumerate(SENTENCES):
        out_png = OUT_DIR / f"line_{i:02d}.png"
        subprocess.run(
            [
                "hb-view",
                str(TTF_PATH),
                "--font-size=56",
                "--margin=28 36 24 36",
                "--background=ffffff",
                "--foreground=111827",
                "-O", "png",
                "-o", str(out_png),
                s,
            ],
            check=True,
        )
        line_imgs.append(Image.open(out_png).convert("RGB"))

    # Compose a crisp full specimen sheet PNG
    max_w = max(im.width for im in line_imgs) + 80
    header_h = 110
    total_h = header_h + sum(im.height + 10 for im in line_imgs) + 40
    sheet = Image.new("RGB", (max_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)

    # Header bar
    draw.rectangle([0, 0, max_w, 86], fill=(15, 23, 42))
    try:
        hdr_font = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", 28)
        sub_font = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 16)
    except Exception:
        hdr_font = ImageFont.load_default()
        sub_font = hdr_font

    draw.text((36, 18), "HanziIndo Sans Regular — Live HarfBuzz Specimen", fill=(255, 255, 255), font=hdr_font)
    draw.text(
        (36, 54),
        "Simplified & Traditional Chinese (all 20,992 Basic CJK)  |  14,132 character glosses  +  15,748 word ligatures",
        fill=(148, 163, 184),
        font=sub_font,
    )

    y = header_h
    for idx, im in enumerate(line_imgs):
        sheet.paste(im, (40, y))
        y += im.height + 10
        if idx < len(line_imgs) - 1:
            draw.line([(40, y - 5), (max_w - 40, y - 5)], fill=(229, 231, 235), width=1)

    specimen_path = OUT_DIR / "specimen_sheet.png"
    sheet.save(specimen_path)
    print(f"Saved full specimen PNG: {specimen_path} ({sheet.width}x{sheet.height})")

    # Also render a zoomed close-up PNG of 2 rich sentences to inspect crispness & alignment
    closeup_path = OUT_DIR / "closeup.png"
    subprocess.run(
        [
            "hb-view",
            str(TTF_PATH),
            "--font-size=96",
            "--line-space=24",
            "--margin=40 48 40 48",
            "--background=ffffff",
            "--foreground=0f172a",
            "-O", "png",
            "-o", str(closeup_path),
            "我非常喜欢学习中文！\n印度尼西亚和中国是好朋友。",
        ],
        check=True,
    )
    print(f"Saved close-up PNG:      {closeup_path}")


if __name__ == "__main__":
    main()
