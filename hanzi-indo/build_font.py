#!/usr/bin/env python3
"""
HanziIndo Sans OpenType/TrueType Font Compiler

Builds a real installable TrueType (.ttf) and WebFont (.woff2) Simplified Chinese
sans-serif font that displays Indonesian translations directly above each Chinese
character and multi-character word (via OpenType GSUB word-level ligatures).

Base outline sources:
  - Hanzi & CJK punctuation: Noto Sans CJK SC Regular (OFL 1.1)
  - Latin & Ruby gloss letters: Liberation Sans Regular & Bold (OFL 1.1)
  - Chinese -> Indonesian glossary: CC-CIDICT v29 + HSK 2.0/3.0 + Curated Core (CC BY-SA 4.0)
"""

import json
import math
import time
from collections import defaultdict
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildLigatureSubstSubtable, buildLookup
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTCollection, TTFont, newTable
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUT_DIR = BASE_DIR.parent / "dist"

NOTO_CJK_TTC = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
NOTO_SC_INDEX = 2  # Noto Sans CJK SC
LIB_SANS_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
LIB_SANS_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

# ---------------------------------------------------------------------------
# Typographic Constants (1000 UPM)
# ---------------------------------------------------------------------------
UPM = 1000
CELL_W = 1180           # Horizontal cell per Hanzi (1000 Hanzi + 180 breathing room)
HANZI_X_OFF = 90        # Center 1000-upm Hanzi inside 1180-upm cell

# Vertical metrics
ASCENT = 1380
DESCENT = -220
LINE_GAP = 120
WIN_ASCENT = 1420
WIN_DESCENT = 240

# Ruby Latin pre-scale (Liberation Sans Bold is 2048 UPM)
# 0.125 * 2048 = 256 upm nominal ruby em; cap height ≈ 186 upm, x-height ≈ 140 upm
RUBY_BASE_SCALE = 0.125
RUBY_Y_SINGLE = 1005    # Baseline for single-line ruby gloss
RUBY_Y_LINE1 = 1175     # Baseline for top line of 2-line wrapped gloss
RUBY_Y_LINE2 = 975      # Baseline for bottom line of 2-line wrapped gloss
RUBY_TWO_LINE_SCALE = 0.78
RUBY_SIDE_PAD = 85      # Minimum left/right padding inside cell (170 total gap between words!)

# Word-span grouping bar (subtle thin underline under multi-char word glosses)
BAR_Y0 = 906
BAR_Y1 = 918            # 12 upm thin hairline bar
BAR_UNIT_W = 6000       # Base bar width (>= max 5-char span so scale stays <= 1.0 in F2Dot14)
BAR_INSET = 155         # Left/right inset from cell edges

# CJK punctuation & fullwidth symbols to copy from Noto Sans CJK SC
CJK_PUNCT_CODEPOINTS = [
    0x3000,  # Ideographic space
    0x3001,  # 、
    0x3002,  # 。
    0x3008, 0x3009,  # 〈 〉
    0x300A, 0x300B,  # 《 》
    0x300C, 0x300D,  # 「 」
    0x300E, 0x300F,  # 『 』
    0x3010, 0x3011,  # 【 】
    0x3014, 0x3015,  # 〔 〕
    0x2014,  # —
    0x2018, 0x2019,  # ‘ ’
    0x201C, 0x201D,  # “ ”
    0x2026,  # …
    0x00B7,  # ·
    0xFF01,  # ！
    0xFF08, 0xFF09,  # （ ）
    0xFF0C,  # ，
    0xFF0E,  # ．
    0xFF1A,  # ：
    0xFF1B,  # ；
    0xFF1F,  # ？
    0xFF5E,  # ～
    0xFFE5,  # ￥
]


def cff_to_tt_glyph(glyph_set, glyph_name: str, scale: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Glyph:
    """Convert a CFF cubic glyph to a quadratic TrueType simple Glyph."""
    tt_pen = TTGlyphPen(None)
    cu2qu_pen = Cu2QuPen(tt_pen, max_err=1.0, reverse_direction=True)
    if scale != 1.0 or dx != 0.0 or dy != 0.0:
        pen = TransformPen(cu2qu_pen, (scale, 0, 0, scale, dx, dy))
    else:
        pen = cu2qu_pen
    glyph_set[glyph_name].draw(pen)
    return tt_pen.glyph()


def tt_to_simple_glyph(glyph_set, glyph_name: str, scale: float = 1.0, dx: float = 0.0, dy: float = 0.0) -> Glyph:
    """Decompose and scale a TrueType glyph into a guaranteed-simple TrueType Glyph."""
    rec = DecomposingRecordingPen(glyph_set)
    glyph_set[glyph_name].draw(rec)
    tt_pen = TTGlyphPen(None)
    if scale != 1.0 or dx != 0.0 or dy != 0.0:
        pen = TransformPen(tt_pen, (scale, 0, 0, scale, dx, dy))
    else:
        pen = tt_pen
    rec.replay(pen)
    return tt_pen.glyph()


def make_rect_glyph(x0: int, y0: int, x1: int, y1: int) -> Glyph:
    """Build a simple clockwise TrueType rectangle glyph."""
    pen = TTGlyphPen(None)
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()
    return pen.glyph()


def make_notdef_glyph() -> Glyph:
    """Build a crisp .notdef hollow box glyph."""
    pen = TTGlyphPen(None)
    # Outer clockwise
    pen.moveTo((100, 0))
    pen.lineTo((100, 750))
    pen.lineTo((600, 750))
    pen.lineTo((600, 0))
    pen.closePath()
    # Inner counter-clockwise
    pen.moveTo((160, 60))
    pen.lineTo((540, 60))
    pen.lineTo((540, 690))
    pen.lineTo((160, 690))
    pen.closePath()
    return pen.glyph()


def make_component(glyph_name: str, x: float = 0.0, y: float = 0.0, sx: float = 1.0, sy: float = 1.0) -> GlyphComponent:
    """Create a TrueType GlyphComponent with optional scale and integer offset."""
    comp = GlyphComponent()
    comp.glyphName = glyph_name
    comp.x = int(round(x))
    comp.y = int(round(y))
    comp.flags = 0x0002  # ARGS_ARE_XY_VALUES
    if abs(sx - 1.0) > 1e-4 or abs(sy - 1.0) > 1e-4:
        comp.transform = ((sx, 0.0), (0.0, sy))
    return comp


def build_composite_glyph(components: list[GlyphComponent]) -> Glyph:
    g = Glyph()
    g.numberOfContours = -1
    g.components = components
    return g


def measure_ruby_text(text: str, ruby_widths: dict[str, float]) -> float:
    return sum(ruby_widths.get(ch, ruby_widths[" "]) for ch in text)


def split_two_lines(text: str, ruby_widths: dict[str, float]) -> tuple[str, str] | None:
    """Split a multi-word Indonesian gloss into two visually balanced lines."""
    words = text.split(" ")
    if len(words) < 2:
        # Also allow splitting on '/' or '-' if long
        for sep in ("/", "-"):
            if sep in text and len(text) >= 10:
                idx = text.find(sep)
                if 2 <= idx <= len(text) - 3:
                    return (text[: idx + 1], text[idx + 1 :])
        return None

    best_split = None
    best_max_w = float("inf")
    for i in range(1, len(words)):
        l1 = " ".join(words[:i])
        l2 = " ".join(words[i:])
        w1 = measure_ruby_text(l1, ruby_widths)
        w2 = measure_ruby_text(l2, ruby_widths)
        m = max(w1, w2)
        if m < best_max_w:
            best_max_w = m
            best_split = (l1, l2)
    return best_split


def layout_ruby_components(
    gloss: str,
    cell_width: int,
    ruby_glyph_names: dict[str, str],
    ruby_widths: dict[str, float],
) -> list[GlyphComponent]:
    """
    Layout ruby Latin components centered horizontally above a Hanzi cell of `cell_width`.
    Automatically chooses:
      - 1 centered line at full ruby size if it fits cleanly
      - 1 gently scaled line if slightly wider and unbreakable (or nearly fits)
      - 2 balanced stacked lines if multi-word gloss is wide (keeps text super legible!)
    """
    gloss = gloss.strip()
    if not gloss:
        return []

    max_w = cell_width - 2 * RUBY_SIDE_PAD
    w_single = measure_ruby_text(gloss, ruby_widths)
    if w_single <= 0:
        return []

    def emit_line(line_text: str, baseline_y: float, sx: float, sy: float) -> list[GlyphComponent]:
        line_w = measure_ruby_text(line_text, ruby_widths) * sx
        cursor_x = (cell_width - line_w) / 2.0
        comps = []
        for ch in line_text:
            adv = ruby_widths.get(ch, ruby_widths[" "]) * sx
            gname = ruby_glyph_names.get(ch)
            if gname is not None:  # skip spaces (no outline)
                comps.append(make_component(gname, x=cursor_x, y=baseline_y, sx=sx, sy=sy))
            cursor_x += adv
        return comps

    # Case 1: Fits comfortably on 1 line at natural 1.0 scale
    if w_single <= max_w:
        return emit_line(gloss, RUBY_Y_SINGLE, 1.0, 1.0)

    ratio_single = max_w / w_single

    # Case 2: Nearly fits on 1 line (>= 0.80) -> gently condense & keep clean 1-line rhythm
    if ratio_single >= 0.80:
        sx = ratio_single
        sy = min(1.0, sx / 0.88)
        return emit_line(gloss, RUBY_Y_SINGLE, sx, sy)

    # Case 3: Try 2-line split for multi-word glosses (much more legible than squishing!)
    split = split_two_lines(gloss, ruby_widths)
    if split is not None:
        l1, l2 = split
        w1 = measure_ruby_text(l1, ruby_widths) * RUBY_TWO_LINE_SCALE
        w2 = measure_ruby_text(l2, ruby_widths) * RUBY_TWO_LINE_SCALE
        max_line = max(w1, w2)
        if max_line <= max_w:
            sx = RUBY_TWO_LINE_SCALE
            sy = RUBY_TWO_LINE_SCALE
        else:
            fit = max_w / max_line
            sx = RUBY_TWO_LINE_SCALE * fit
            sy = RUBY_TWO_LINE_SCALE * max(0.70, min(1.0, fit / 0.88))

        # Only pick 2-line if its effective horizontal scale is better than 1-line
        if sx > ratio_single * 1.05:
            return emit_line(l1, RUBY_Y_LINE1, sx, sy) + emit_line(l2, RUBY_Y_LINE2, sx, sy)

    # Case 4: Single long word (no good split) -> smoothly scale to fit
    sx = ratio_single
    sy = max(0.58, min(0.95, sx * 1.15))
    return emit_line(gloss, RUBY_Y_SINGLE, sx, sy)


def build_gsub_table(ligatures_by_first: dict[str, list[tuple[list[str], str]]]):
    """
    Build an OpenType GSUB table with word-level LigatureSubst lookups
    chunked safely below the 64KB subtable offset limit and wrapped in ExtensionSubst (Type 7).
    Registered under both `ccmp` and `liga` for scripts DFLT, hani (dflt & ZHS ), and latn.
    """
    # Partition first-glyph groups into subtables of <= 1,400 ligatures each
    # (keeping every first-glyph's entire LigatureSet intact so longest-match never breaks!)
    subtables = []
    cur_mapping = {}
    cur_count = 0
    MAX_PER_SUBTABLE = 1400

    for first_g in sorted(ligatures_by_first.keys()):
        entries = ligatures_by_first[first_g]
        # Sort longest first (most components first), then deterministic glyph order
        entries_sorted = sorted(entries, key=lambda x: (-len(x[0]), x[0]))
        if cur_count > 0 and cur_count + len(entries_sorted) > MAX_PER_SUBTABLE:
            subtables.append(buildLigatureSubstSubtable(cur_mapping))
            cur_mapping = {}
            cur_count = 0
        for comps, lig_g in entries_sorted:
            cur_mapping[(first_g,) + tuple(comps)] = lig_g
        cur_count += len(entries_sorted)

    if cur_mapping:
        subtables.append(buildLigatureSubstSubtable(cur_mapping))

    # Wrap each subtable as ExtensionSubst (LookupType 7 -> ExtensionLookupType 4)
    ext_subtables = []
    for st in subtables:
        ext = otTables.ExtensionSubst()
        ext.Format = 1
        ext.ExtensionLookupType = 4  # LigatureSubst
        ext.ExtSubTable = st
        ext_subtables.append(ext)

    lookup = otTables.Lookup()
    lookup.LookupType = 7  # ExtensionSubst
    lookup.LookupFlag = 0
    lookup.SubTable = ext_subtables
    lookup.SubTableCount = len(ext_subtables)

    lookup_list = otTables.LookupList()
    lookup_list.Lookup = [lookup]
    lookup_list.LookupCount = 1

    # Features: `ccmp` (always active in Word/CoreText/DirectWrite/HarfBuzz) + `liga` (standard ligatures)
    feat_records = []
    for tag in ("ccmp", "liga"):
        fr = otTables.FeatureRecord()
        fr.FeatureTag = tag
        f = otTables.Feature()
        f.FeatureParams = None
        f.LookupListIndex = [0]
        f.LookupCount = 1
        fr.Feature = f
        feat_records.append(fr)

    feature_list = otTables.FeatureList()
    feature_list.FeatureRecord = feat_records
    feature_list.FeatureCount = len(feat_records)

    def make_langsys():
        ls = otTables.LangSys()
        ls.LookupOrder = None
        ls.ReqFeatureIndex = 0xFFFF
        ls.FeatureIndex = [0, 1]
        ls.FeatureCount = 2
        return ls

    script_records = []
    for stag in ("DFLT", "hani", "latn"):
        sr = otTables.ScriptRecord()
        sr.ScriptTag = stag
        sc = otTables.Script()
        sc.DefaultLangSys = make_langsys()
        if stag == "hani":
            lang_recs = []
            for ltag in ("ZHH ", "ZHS ", "ZHT "):
                lr = otTables.LangSysRecord()
                lr.LangSysTag = ltag
                lr.LangSys = make_langsys()
                lang_recs.append(lr)
            sc.LangSysRecord = lang_recs
            sc.LangSysCount = len(lang_recs)
        else:
            sc.LangSysRecord = []
            sc.LangSysCount = 0
        sr.Script = sc
        script_records.append(sr)

    script_list = otTables.ScriptList()
    script_list.ScriptRecord = script_records
    script_list.ScriptCount = len(script_records)

    gsub_table = otTables.GSUB()
    gsub_table.Version = 0x00010000
    gsub_table.ScriptList = script_list
    gsub_table.FeatureList = feature_list
    gsub_table.LookupList = lookup_list

    gsub = newTable("GSUB")
    gsub.table = gsub_table
    return gsub, len(subtables)


def main():
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load vocabulary
    with open(DATA_DIR / "vocab.json", encoding="utf-8") as f:
        vocab = json.load(f)
    char_glosses: dict[str, str] = vocab["chars"]
    word_glosses: dict[str, str] = vocab["words"]
    print(f"Loaded vocab: {len(char_glosses)} glossed single chars, {len(word_glosses)} multi-char words")

    # 2. Load source fonts (prefer Source Han Sans SC v2.005 for full 20,992/20,992 U+4E00..U+9FFF coverage)
    shs_reg_path = BASE_DIR.parent / "data_sources" / "SourceHanSansSC-Regular.otf"
    if shs_reg_path.exists():
        print(f"Loading {shs_reg_path.name} & Liberation Sans...")
        noto = TTFont(str(shs_reg_path))
    else:
        print("Loading Noto Sans CJK SC & Liberation Sans...")
        noto_ttc = TTCollection(NOTO_CJK_TTC)
        noto = noto_ttc.fonts[NOTO_SC_INDEX]
    noto_cmap = noto.getBestCmap()
    noto_gs = noto.getGlyphSet()
    noto_hmtx = noto["hmtx"].metrics

    lib_reg = TTFont(LIB_SANS_REG)
    lib_reg_cmap = lib_reg.getBestCmap()
    lib_reg_gs = lib_reg.getGlyphSet()
    lib_reg_hmtx = lib_reg["hmtx"].metrics
    lib_upm = lib_reg["head"].unitsPerEm
    lib_body_scale = UPM / lib_upm

    lib_bold = TTFont(LIB_SANS_BOLD)
    lib_bold_cmap = lib_bold.getBestCmap()
    lib_bold_gs = lib_bold.getGlyphSet()
    lib_bold_hmtx = lib_bold["hmtx"].metrics

    # 3. Collect EVERY Basic CJK character (all 20,992 U+4E00..U+9FFF + U+3007 〇) + any vocab chars
    all_hanzi = {"\u3007"} | {chr(cp) for cp in range(0x4E00, 0xA000)} | set(char_glosses.keys())
    for w in word_glosses:
        for ch in w:
            all_hanzi.add(ch)
    valid_hanzi = sorted(ch for ch in all_hanzi if ord(ch) in noto_cmap)
    valid_hanzi_set = set(valid_hanzi)
    print(f"Valid Hanzi in base font: {len(valid_hanzi)} (Basic CJK U+4E00..U+9FFF: {sum(1 for cp in range(0x4E00, 0xA000) if chr(cp) in valid_hanzi_set)}/20992)")

    # Filter words so all constituent chars exist in valid_hanzi_set
    valid_words = {
        w: g for w, g in word_glosses.items()
        if all(ch in valid_hanzi_set for ch in w)
    }
    print(f"Valid multi-char words: {len(valid_words)}")

    # 4. Collect all characters needed in Ruby Latin glosses
    ruby_chars_needed = set()
    for g in char_glosses.values():
        ruby_chars_needed.update(g)
    for g in valid_words.values():
        ruby_chars_needed.update(g)
    ruby_chars_needed.add(" ")

    # Storage for FontBuilder
    glyph_order = [".notdef", "space"]
    glyf_map: dict[str, Glyph] = {}
    hmtx_map: dict[str, tuple[int, int]] = {}
    cmap: dict[int, str] = {}

    # .notdef & space
    glyf_map[".notdef"] = make_notdef_glyph()
    hmtx_map[".notdef"] = (700, 100)

    glyf_map["space"] = Glyph()
    hmtx_map["space"] = (int(round(lib_reg_hmtx[lib_reg_cmap[0x20]][0] * lib_body_scale)), 0)
    cmap[0x20] = "space"
    cmap[0x00A0] = "space"

    # 5. Copy standard ASCII glyphs (0x21..0x7E) from Liberation Sans Regular
    print("Extracting ASCII body glyphs...")
    for cp in range(0x21, 0x7F):
        if cp not in lib_reg_cmap:
            continue
        src_g = lib_reg_cmap[cp]
        gname = f"asc_{cp:02X}"
        glyph_order.append(gname)
        g = tt_to_simple_glyph(lib_reg_gs, src_g, scale=lib_body_scale)
        glyf_map[gname] = g
        adv = int(round(lib_reg_hmtx[src_g][0] * lib_body_scale))
        lsb = int(round(lib_reg_hmtx[src_g][1] * lib_body_scale))
        hmtx_map[gname] = (adv, lsb)
        cmap[cp] = gname

    # 6. Copy CJK punctuation from Noto Sans CJK SC
    print("Extracting CJK punctuation glyphs...")
    for cp in CJK_PUNCT_CODEPOINTS:
        if cp not in noto_cmap or cp in cmap:
            continue
        src_g = noto_cmap[cp]
        gname = f"p_{cp:04X}"
        glyph_order.append(gname)
        g = cff_to_tt_glyph(noto_gs, src_g)
        glyf_map[gname] = g
        adv, lsb = noto_hmtx[src_g]
        hmtx_map[gname] = (adv, lsb)
        cmap[cp] = gname

    # 7. Build pre-scaled Ruby Latin simple glyphs (from Liberation Sans Bold)
    print(f"Building {len(ruby_chars_needed)} Ruby Latin glyphs...")
    ruby_glyph_names: dict[str, str] = {}
    ruby_widths: dict[str, float] = {}
    for ch in sorted(ruby_chars_needed):
        cp = ord(ch)
        if cp == 0x20:
            ruby_widths[" "] = lib_bold_hmtx[lib_bold_cmap[0x20]][0] * RUBY_BASE_SCALE
            continue
        if cp not in lib_bold_cmap:
            continue
        src_g = lib_bold_cmap[cp]
        gname = f"r_{cp:02X}"
        glyph_order.append(gname)
        g = tt_to_simple_glyph(lib_bold_gs, src_g, scale=RUBY_BASE_SCALE)
        glyf_map[gname] = g
        adv = lib_bold_hmtx[src_g][0] * RUBY_BASE_SCALE
        ruby_widths[ch] = adv
        ruby_glyph_names[ch] = gname
        hmtx_map[gname] = (int(round(adv)), 0)

    # Subtle word-span grouping bar glyph (1000 units wide, BAR_Y0..BAR_Y1)
    glyph_order.append("wordbar")
    glyf_map["wordbar"] = make_rect_glyph(0, BAR_Y0, BAR_UNIT_W, BAR_Y1)
    hmtx_map["wordbar"] = (BAR_UNIT_W, 0)

    # 8. Convert base Hanzi outlines & compose single-character mapped glyphs
    # Characters with a gloss OR used in any multi-char word need a base glyph h_XXXX + composite uXXXX.
    # Unglossed standalone characters emit uXXXX directly as a centered simple glyph to save ~6,800 glyph slots!
    chars_in_words = {ch for w in valid_words for ch in w}
    needs_base = {ch for ch in valid_hanzi if char_glosses.get(ch) or ch in chars_in_words}
    print(
        f"Converting {len(valid_hanzi)} Hanzi outlines "
        f"({len(needs_base)} annotated/word base + {len(valid_hanzi) - len(needs_base)} direct simple)..."
    )
    t_conv = time.time()
    for idx, ch in enumerate(valid_hanzi):
        cp = ord(ch)
        src_g = noto_cmap[cp]
        if ch in needs_base:
            base_name = f"h_{cp:04X}"
            glyph_order.append(base_name)
            glyf_map[base_name] = cff_to_tt_glyph(noto_gs, src_g)
            hmtx_map[base_name] = (1000, noto_hmtx[src_g][1])
        if (idx + 1) % 5000 == 0:
            print(f"  processed {idx + 1}/{len(valid_hanzi)} Hanzi ({time.time() - t_conv:.1f}s)...")
    print(f"Base Hanzi conversion complete in {time.time() - t_conv:.1f}s")

    # 9. Build single-character mapped glyphs (uXXXX)
    print(f"Composing {len(valid_hanzi)} mapped single-character glyphs...")
    for ch in valid_hanzi:
        cp = ord(ch)
        mapped_name = f"u{cp:04X}"
        glyph_order.append(mapped_name)
        cmap[cp] = mapped_name

        if ch in needs_base:
            base_name = f"h_{cp:04X}"
            comps = [make_component(base_name, x=HANZI_X_OFF, y=0)]
            gloss = char_glosses.get(ch, "")
            if gloss:
                comps.extend(layout_ruby_components(gloss, CELL_W, ruby_glyph_names, ruby_widths))
            glyf_map[mapped_name] = build_composite_glyph(comps)
            hmtx_map[mapped_name] = (CELL_W, HANZI_X_OFF)
        else:
            src_g = noto_cmap[cp]
            glyf_map[mapped_name] = cff_to_tt_glyph(noto_gs, src_g, dx=HANZI_X_OFF, dy=0)
            hmtx_map[mapped_name] = (CELL_W, noto_hmtx[src_g][1] + HANZI_X_OFF)

    # 10. Build multi-character word ligature composite glyphs & collect GSUB mapping
    print(f"Composing {len(valid_words)} multi-character word ligatures...")
    ligatures_by_first: dict[str, list[tuple[list[str], str]]] = defaultdict(list)

    for w_idx, (word, gloss) in enumerate(sorted(valid_words.items(), key=lambda kv: (-len(kv[0]), kv[0]))):
        n = len(word)
        word_w = n * CELL_W
        lig_name = f"w{w_idx:05d}"
        glyph_order.append(lig_name)

        comps = []
        # Place each constituent Hanzi side by side
        for pos, ch in enumerate(word):
            cp = ord(ch)
            comps.append(make_component(f"h_{cp:04X}", x=pos * CELL_W + HANZI_X_OFF, y=0))

        # Subtle word-span grouping bar under the Indonesian translation
        bar_w = word_w - 2 * BAR_INSET
        bar_sx = bar_w / BAR_UNIT_W
        comps.append(make_component("wordbar", x=BAR_INSET, y=0, sx=bar_sx, sy=1.0))

        # Centered Indonesian translation spanning all N characters
        comps.extend(layout_ruby_components(gloss, word_w, ruby_glyph_names, ruby_widths))

        glyf_map[lig_name] = build_composite_glyph(comps)
        hmtx_map[lig_name] = (word_w, HANZI_X_OFF)

        # Register GSUB ligature: uXXXX + [uYYYY, ...] -> wNNNNN
        first_g = f"u{ord(word[0]):04X}"
        rest_gs = [f"u{ord(ch):04X}" for ch in word[1:]]
        ligatures_by_first[first_g].append((rest_gs, lig_name))

    print(f"Total glyphs in font: {len(glyph_order)} (TrueType max: 65535)")

    # 11. Assemble TrueType font with FontBuilder
    print("Assembling TrueType tables & OpenType GSUB...")
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyf_map)

    # Recalculate exact LSBs from glyph bounding boxes for clean rendering
    glyf_table = fb.font["glyf"]
    for gname in glyph_order:
        g = glyf_table[gname]
        if g.numberOfContours != 0:
            g.recalcBounds(glyf_table)
            adv, _ = hmtx_map[gname]
            hmtx_map[gname] = (adv, g.xMin)

    fb.setupHorizontalMetrics(hmtx_map)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT, lineGap=LINE_GAP)

    name_strings = {
        "familyName": "HanziIndo Sans",
        "styleName": "Regular",
        "uniqueFontIdentifier": "HanziIndoSans-Regular-1.000",
        "fullName": "HanziIndo Sans Regular",
        "version": "Version 1.000",
        "psName": "HanziIndoSans-Regular",
        "copyright": (
            "HanziIndo Sans. Hanzi outlines from Noto Sans CJK SC (OFL 1.1); "
            "Latin outlines from Liberation Sans (OFL 1.1); "
            "Chinese-Indonesian glossary derived from CC-CIDICT v29 & HSK (CC BY-SA 4.0)."
        ),
        "description": (
            "Simplified Chinese sans-serif font displaying Indonesian translations "
            "directly above each Chinese character and multi-character word via OpenType ligatures."
        ),
        "licenseDescription": "SIL Open Font License 1.1 (outlines) & CC BY-SA 4.0 (CC-CIDICT glossary)",
    }
    fb.setupNameTable(name_strings)

    fb.setupOS2(
        version=4,
        sTypoAscender=ASCENT,
        sTypoDescender=DESCENT,
        sTypoLineGap=LINE_GAP,
        usWinAscent=WIN_ASCENT,
        usWinDescent=WIN_DESCENT,
        usWeightClass=400,
        usWidthClass=5,
        fsType=0,  # Installable embedding
        fsSelection=(1 << 6) | (1 << 7),  # REGULAR | USE_TYPO_METRICS
        sxHeight=520,
        sCapHeight=720,
    )
    fb.setupPost(formatType=3.0)  # Omit post glyph names to save ~250KB file size!
    fb.setupMaxp()

    # Attach GSUB table
    gsub, n_sub = build_gsub_table(ligatures_by_first)
    fb.font["GSUB"] = gsub
    print(f"Built GSUB ExtensionSubst lookup across {n_sub} subtables ({len(valid_words)} word ligatures)")

    # Save TTF
    ttf_path = OUT_DIR / "HanziIndoSans-Regular.ttf"
    fb.font.save(str(ttf_path))
    ttf_mb = ttf_path.stat().st_size / (1024 * 1024)
    print(f"Saved {ttf_path} ({ttf_mb:.2f} MB)")

    # Save WOFF2 webfont (use native C++ woff2_compress if installed for ~30x speedup)
    import shutil
    import subprocess

    woff2_path = OUT_DIR / "HanziIndoSans-Regular.woff2"
    woff2_bin = shutil.which("woff2_compress")
    if woff2_bin:
        subprocess.run([woff2_bin, str(ttf_path)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        fb.font.flavor = "woff2"
        fb.font.save(str(woff2_path))
    woff2_mb = woff2_path.stat().st_size / (1024 * 1024)
    print(f"Saved {woff2_path} ({woff2_mb:.2f} MB)")

    print(f"All done in {time.time() - t0:.1f}s!")


if __name__ == "__main__":
    main()
