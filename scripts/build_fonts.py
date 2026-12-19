#!/usr/bin/env python3
"""
Build the HanziPinyinID Sans font family (Regular & Bold) in TTF and WOFF2.

Architecture:
- Extracts Noto Sans CJK SC (Regular / Bold) outlines and converts cubic CFF
  outlines to TrueType quadratic curves via Cu2QuPen.
- Pre-scales Latin/Pinyin helper glyphs once so all annotated Hanzi and
  multi-character word glyphs are flat (depth-1) TrueType composite glyphs
  using pure integer (x, y) translations — ensuring 100% consistent rendering
  across Windows, macOS, Linux, browsers, and Office suites while keeping file
  sizes compact (~1.5-2 MB TTF, ~700 KB WOFF2).
- Uses OpenType GSUB (liga + calt with useExtension, ordered longest-first)
  so multi-character Chinese words automatically render per-character
  context-aware pinyin above each character and a unified Indonesian word
  translation centered underneath with a subtle word-grouping bar.
"""

import argparse
import json
import os
import time
from collections import defaultdict
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildLigatureSubstSubtable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST_DIR = os.path.join(BASE_DIR, "dist")
DATA_SOURCES_DIR = os.path.join(BASE_DIR, "data_sources")

LANG_CONFIGS = {
    "id": {
        "dict_path": os.path.join(BASE_DIR, "dictionary.json"),
        "gloss_key": "id",
        "family_name": "HanziPinyinID Sans",
        "ps_prefix": "HanziPinyinIDSans",
        "uid_tag": "HPID",
        "lang_name": "Indonesian",
    },
    "en": {
        "dict_path": os.path.join(BASE_DIR, "dictionary_en.json"),
        "gloss_key": "gloss",
        "family_name": "HanziPinyinEN Sans",
        "ps_prefix": "HanziPinyinENSans",
        "uid_tag": "HPEN",
        "lang_name": "English",
    },
}

NOTO_REGULAR = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
NOTO_BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
NOTO_SC_INDEX = 2  # Noto Sans CJK SC

# Source Han Sans SC v2.005 (covers all 20,992/20,992 Basic CJK U+4E00..U+9FFF + U+3007)
SHS_REGULAR = os.path.join(DATA_SOURCES_DIR, "SourceHanSansSC-Regular.otf")
SHS_BOLD = os.path.join(DATA_SOURCES_DIR, "SourceHanSansSC-Bold.otf")
HANZI_LIGHT_CANDIDATES = [
    os.path.join(DATA_SOURCES_DIR, "SourceHanSansSC-Light.otf"),
    os.path.join(DATA_SOURCES_DIR, "NotoSansCJKsc-Light.otf"),
]
HANZI_MEDIUM_CANDIDATES = [
    os.path.join(DATA_SOURCES_DIR, "SourceHanSansSC-Medium.otf"),
    os.path.join(DATA_SOURCES_DIR, "NotoSansCJKsc-Medium.otf"),
]

# Vertical & horizontal typographic constants (UPM = 1000)
# Bottom translation is lifted well above typical browser clip bounds (-216 lowest descender)
# while DESCENT = -440 guarantees a generous 224-unit bottom safety margin.
UPM = 1000
ASCENT = 1440
DESCENT = -440
LINE_GAP = 120

HANZI_SCALE = 0.72
HANZI_OFFSET_Y = 240
CJK_PUNCT_SCALE = 0.76
CJK_PUNCT_OFFSET_Y = 175

PY_SCALE = 0.355
PY_SCALE_SM = 0.300
PY_BASELINE_Y = 990

ID_SCALE = 0.305
ID_SCALE_SM = 0.260
ID_BASELINE_Y = -140

BAR_Y_BOTTOM = 122
BAR_Y_TOP = 134  # 12-unit hairline grouping bar for multi-character words

SINGLE_CELL_W = 1160
WORD_SLOT_W = 960
WORD_OUTER_PAD = 90

# Base characters to copy directly into cmap (ASCII + Pinyin + CJK & typographic punctuation)
BASE_LATIN_CHARS = (
    [chr(c) for c in range(0x20, 0x7F)]
    + list("āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜüêńňǹĀÁǍÀĒÉĚÈĪÍǏÌŌÓǑÒŪÚǓÙÜ")
    + list("，。！？、；：“”‘’（）【】《》—–…·・•～￥「」『』〈〉°±×÷％＋－＝")
)


def extract_tt_glyph(src_glyph_set, gname: str, scale: float = 1.0, dy: int = 0) -> Glyph:
    """Convert a CFF glyph to a TrueType quadratic Glyph, optionally scaled and shifted."""
    tt_pen = TTGlyphPen(None)
    cu2qu_pen = Cu2QuPen(tt_pen, max_err=1.0, reverse_direction=True)
    if scale != 1.0 or dy != 0:
        t_pen = TransformPen(cu2qu_pen, (scale, 0, 0, scale, 0, dy))
        src_glyph_set[gname].draw(t_pen)
    else:
        src_glyph_set[gname].draw(cu2qu_pen)
    return tt_pen.glyph()


def make_rect_glyph(x0: int, y0: int, x1: int, y1: int) -> Glyph:
    """Create a simple filled rectangle TrueType glyph (clockwise outer contour)."""
    pen = TTGlyphPen(None)
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()
    return pen.glyph()


def make_composite(components_spec: list[tuple[str, int, int]]) -> Glyph:
    """Build a flat TrueType composite Glyph from (glyphName, x, y) tuples."""
    g = Glyph()
    g.numberOfContours = -1
    g.components = []
    for gname, x, y in components_spec:
        comp = GlyphComponent()
        comp.glyphName = gname
        comp.x = int(round(x))
        comp.y = int(round(y))
        comp.flags = 0x0002  # ARGS_ARE_XY_VALUES
        g.components.append(comp)
    return g


def build_gsub_table(ligatures_by_first: dict[str, list[tuple[list[str], str]]]):
    """
    Build an OpenType GSUB table with word-level LigatureSubst subtables chunked
    safely below 64KB and wrapped in ExtensionSubst (Type 7 -> Type 4),
    registered under `liga` and `calt` across DFLT, hani (dflt, ZHH, ZHS, ZHT), and latn.
    """
    subtables = []
    cur_mapping = {}
    cur_count = 0
    MAX_PER_SUBTABLE = 1400

    for first_g in sorted(ligatures_by_first.keys()):
        entries = ligatures_by_first[first_g]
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

    feat_records = []
    for tag in ("calt", "liga"):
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


def build_font(style: str, latin_font_path: str, hanzi_candidates: list[str], dictionary: dict, cfg: dict):
    t0 = time.time()
    is_bold = style == "Bold"
    gloss_key = cfg["gloss_key"]
    print(f"\n=== Building {cfg['family_name']} {style} ===")

    if latin_font_path.endswith(".ttc"):
        src_font = TTFont(latin_font_path, fontNumber=NOTO_SC_INDEX)
    else:
        src_font = TTFont(latin_font_path)
    src_gs = src_font.getGlyphSet()
    src_cmap = src_font.getBestCmap()
    src_hmtx = src_font["hmtx"]

    # Load lighter CJK weight for sleeker/thinner Chinese character outlines (full 20,992 Basic CJK)
    hanzi_otf_path = next((p for p in hanzi_candidates if os.path.exists(p)), "")
    if hanzi_otf_path:
        hz_font = TTFont(hanzi_otf_path)
        hz_gs = hz_font.getGlyphSet()
        hz_cmap = hz_font.getBestCmap()
        print(f"  Using thinner Hanzi weight: {os.path.basename(hanzi_otf_path)}")
    else:
        hz_gs = src_gs
        hz_cmap = src_cmap

    chars_dict = dictionary["chars"]
    words_dict = dictionary["words"]

    glyphs: dict[str, Glyph] = {}
    metrics: dict[str, tuple[int, int]] = {}  # glyphName -> (advanceWidth, lsb)
    cmap: dict[int, str] = {}

    # 1. .notdef glyph (clean hollow box)
    pen = TTGlyphPen(None)
    pen.moveTo((100, 0))
    pen.lineTo((100, 750))
    pen.lineTo((600, 750))
    pen.lineTo((600, 0))
    pen.closePath()
    pen.moveTo((170, 70))
    pen.lineTo((530, 70))
    pen.lineTo((530, 680))
    pen.lineTo((170, 680))
    pen.closePath()
    glyphs[".notdef"] = pen.glyph()
    metrics[".notdef"] = (700, 100)

    # 2. Copy base Latin, Pinyin, and CJK punctuation directly
    for ch in BASE_LATIN_CHARS:
        cp = ord(ch)
        if cp not in src_cmap:
            continue
        src_gname = src_cmap[cp]
        gname = f"u{cp:04X}"
        if gname in glyphs:
            continue
        is_cjk_punct = cp >= 0x3000
        scale = CJK_PUNCT_SCALE if is_cjk_punct else 1.0
        dy = CJK_PUNCT_OFFSET_Y if is_cjk_punct else 0
        glyphs[gname] = extract_tt_glyph(src_gs, src_gname, scale=scale, dy=dy)
        adv, lsb = src_hmtx[src_gname]
        if is_cjk_punct:
            adv = int(round(adv * scale))
            lsb = int(round(lsb * scale))
        # Give space slightly wider visual rhythm to pair nicely with annotated Hanzi
        if cp == 0x20:
            adv = 300
        metrics[gname] = (adv, lsb)
        cmap[cp] = gname

    # 3. Collect all Latin/Pinyin characters needed for annotations and pre-scale ONCE
    py_needed = set()
    id_needed = set()
    for info in chars_dict.values():
        py_needed.update(info["pinyin"])
        id_needed.update(info.get(gloss_key, ""))
    for info in words_dict.values():
        for p in info["pinyin"]:
            py_needed.update(p)
        id_needed.update(info.get(gloss_key, ""))

    # Pre-scaled helper glyphs + scaled advance widths
    py_adv: dict[str, int] = {}
    py_sm_adv: dict[str, int] = {}
    for ch in sorted(py_needed):
        cp = ord(ch)
        if cp not in src_cmap:
            continue
        src_gname = src_cmap[cp]
        orig_adv = src_hmtx[src_gname][0]
        if ch != " ":
            glyphs[f"py.{cp:04X}"] = extract_tt_glyph(src_gs, src_gname, scale=PY_SCALE)
            metrics[f"py.{cp:04X}"] = (int(round(orig_adv * PY_SCALE)), 0)
            glyphs[f"pysm.{cp:04X}"] = extract_tt_glyph(src_gs, src_gname, scale=PY_SCALE_SM)
            metrics[f"pysm.{cp:04X}"] = (int(round(orig_adv * PY_SCALE_SM)), 0)
        py_adv[ch] = int(round(orig_adv * PY_SCALE))
        py_sm_adv[ch] = int(round(orig_adv * PY_SCALE_SM))

    id_adv: dict[str, int] = {}
    id_sm_adv: dict[str, int] = {}
    for ch in sorted(id_needed):
        cp = ord(ch)
        if cp not in src_cmap:
            continue
        src_gname = src_cmap[cp]
        orig_adv = src_hmtx[src_gname][0]
        if ch != " ":
            glyphs[f"id.{cp:04X}"] = extract_tt_glyph(src_gs, src_gname, scale=ID_SCALE)
            metrics[f"id.{cp:04X}"] = (int(round(orig_adv * ID_SCALE)), 0)
            glyphs[f"idsm.{cp:04X}"] = extract_tt_glyph(src_gs, src_gname, scale=ID_SCALE_SM)
            metrics[f"idsm.{cp:04X}"] = (int(round(orig_adv * ID_SCALE_SM)), 0)
        id_adv[ch] = int(round(orig_adv * ID_SCALE))
        id_sm_adv[ch] = int(round(orig_adv * ID_SCALE_SM))

    def measure_text(text: str, adv_map: dict[str, int], tracking: int = 0) -> int:
        if not text:
            return 0
        total = sum(adv_map.get(c, 0) for c in text)
        if len(text) > 1 and tracking:
            total += tracking * (len(text) - 1)
        return total

    def layout_text_components(
        text: str,
        prefix: str,
        adv_map: dict[str, int],
        center_x: float,
        baseline_y: int,
        tracking: int = 0,
    ) -> list[tuple[str, int, int]]:
        total_w = measure_text(text, adv_map, tracking)
        cur_x = center_x - total_w / 2.0
        comps = []
        for ch in text:
            cp = ord(ch)
            if ch != " " and f"{prefix}.{cp:04X}" in glyphs:
                comps.append((f"{prefix}.{cp:04X}", int(round(cur_x)), baseline_y))
            cur_x += adv_map.get(ch, 0) + tracking
        return comps

    # 4. Extract scaled base Hanzi simple glyphs (hz.uXXXX) from thinner weight
    hanzi_w = int(round(1000 * HANZI_SCALE))
    hanzi_half_w = hanzi_w / 2.0
    valid_hanzi = set()
    for ch in sorted(chars_dict.keys()):
        cp = ord(ch)
        if cp in hz_cmap:
            hz_gname = hz_cmap[cp]
            g = extract_tt_glyph(hz_gs, hz_gname, scale=HANZI_SCALE)
        elif cp in src_cmap:
            g = extract_tt_glyph(src_gs, src_cmap[cp], scale=HANZI_SCALE)
        else:
            continue
        hz_name = f"hz.u{cp:04X}"
        glyphs[hz_name] = g
        metrics[hz_name] = (hanzi_w, 0)
        valid_hanzi.add(ch)

    print(f"  Extracted {len(valid_hanzi)} base Hanzi glyphs in {time.time() - t0:.1f}s")

    # 5. Build annotated single-character composite glyphs (uXXXX -> mapped in cmap)
    for ch in sorted(valid_hanzi):
        cp = ord(ch)
        info = chars_dict[ch]
        py_text = info["pinyin"]
        id_text = info.get(gloss_key, "")

        # Choose pinyin scale to stay comfortably inside SINGLE_CELL_W
        py_w = measure_text(py_text, py_adv, tracking=4)
        if py_w <= SINGLE_CELL_W - 80:
            py_prefix, py_map, py_track = "py", py_adv, 4
        else:
            py_prefix, py_map, py_track = "pysm", py_sm_adv, 2
            py_w = measure_text(py_text, py_sm_adv, tracking=2)

        # Choose translation gloss scale & advance width (zero horizontal collisions!)
        cell_w = SINGLE_CELL_W
        id_prefix, id_map, id_track = "id", id_adv, 3
        if id_text:
            id_w = measure_text(id_text, id_adv, tracking=3)
            if id_w <= SINGLE_CELL_W - 80:
                id_prefix, id_map, id_track = "id", id_adv, 3
            else:
                id_w_sm = measure_text(id_text, id_sm_adv, tracking=2)
                id_prefix, id_map, id_track = "idsm", id_sm_adv, 2
                if id_w_sm > SINGLE_CELL_W - 70:
                    cell_w = int(id_w_sm + 110)

        center_x = cell_w / 2.0
        hz_x = int(round(center_x - hanzi_half_w))

        comps = [(f"hz.u{cp:04X}", hz_x, HANZI_OFFSET_Y)]
        if py_text:
            comps.extend(
                layout_text_components(py_text, py_prefix, py_map, center_x, PY_BASELINE_Y, py_track)
            )
        if id_text:
            comps.extend(
                layout_text_components(id_text, id_prefix, id_map, center_x, ID_BASELINE_Y, id_track)
            )

        gname = f"u{cp:04X}"
        glyphs[gname] = make_composite(comps)
        metrics[gname] = (cell_w, 0)
        cmap[cp] = gname

    # 6. Pre-build subtle word-group hairline bar glyphs (reused by all multi-char words!)
    bar_cache: dict[int, str] = {}

    def get_bar_glyph(bar_w: int) -> str:
        # Quantize bar width to nearest 40 units to keep helper glyph count tiny
        qw = max(400, int(round(bar_w / 40.0)) * 40)
        if qw not in bar_cache:
            bname = f"bar.{qw}"
            glyphs[bname] = make_rect_glyph(0, BAR_Y_BOTTOM, qw, BAR_Y_TOP)
            metrics[bname] = (qw, 0)
            bar_cache[qw] = bname
        return bar_cache[qw]

    # 7. Build multi-character word composite glyphs & GSUB rules (ordered longest-first!)
    ligatures_by_first: dict[str, list[tuple[list[str], str]]] = defaultdict(list)
    word_list = [
        (w, info)
        for w, info in words_dict.items()
        if all(c in valid_hanzi for c in w) and len(info["pinyin"]) == len(w)
    ]
    # Sort longest first, then lexicographically — critical for OpenType greedy match!
    word_list.sort(key=lambda item: (-len(item[0]), item[0]))

    for idx, (word, info) in enumerate(word_list):
        n = len(word)
        py_list = info["pinyin"]
        id_text = info.get(gloss_key, "")

        base_w = n * WORD_SLOT_W + 2 * WORD_OUTER_PAD
        # Check word translation width
        id_w = measure_text(id_text, id_adv, tracking=4)
        if id_w <= base_w - 100:
            id_prefix, id_map, id_track = "id", id_adv, 4
            total_w = base_w
        else:
            id_w_sm = measure_text(id_text, id_sm_adv, tracking=2)
            id_prefix, id_map, id_track = "idsm", id_sm_adv, 2
            total_w = max(base_w, int(id_w_sm + 130))

        # Center the N Hanzi slots inside total_w
        slots_total_w = n * WORD_SLOT_W
        slots_start_x = (total_w - slots_total_w) / 2.0

        comps = []
        for i, ch in enumerate(word):
            cp = ord(ch)
            slot_cx = slots_start_x + i * WORD_SLOT_W + WORD_SLOT_W / 2.0
            hz_x = int(round(slot_cx - hanzi_half_w))
            comps.append((f"hz.u{cp:04X}", hz_x, HANZI_OFFSET_Y))

            py_text = py_list[i]
            if py_text:
                py_w = measure_text(py_text, py_adv, tracking=4)
                if py_w <= WORD_SLOT_W - 60:
                    comps.extend(
                        layout_text_components(py_text, "py", py_adv, slot_cx, PY_BASELINE_Y, 4)
                    )
                else:
                    comps.extend(
                        layout_text_components(py_text, "pysm", py_sm_adv, slot_cx, PY_BASELINE_Y, 2)
                    )

        # Subtle word-group bar spanning under the Hanzi word
        bar_span = int(slots_total_w - 120)
        bname = get_bar_glyph(bar_span)
        actual_bar_w = metrics[bname][0]
        bar_x = int(round((total_w - actual_bar_w) / 2.0))
        comps.append((bname, bar_x, 0))

        # Centered translation below the bar
        if id_text:
            comps.extend(
                layout_text_components(
                    id_text, id_prefix, id_map, total_w / 2.0, ID_BASELINE_Y, id_track
                )
            )

        w_gname = f"w.{idx:05d}"
        glyphs[w_gname] = make_composite(comps)
        metrics[w_gname] = (total_w, 0)

        first_g = f"u{ord(word[0]):04X}"
        rest_gs = [f"u{ord(c):04X}" for c in word[1:]]
        ligatures_by_first[first_g].append((rest_gs, w_gname))

    print(
        f"  Built {len(valid_hanzi)} char glyphs + {len(word_list)} word ligatures "
        f"(total {len(glyphs)} glyphs; TrueType max 65535) in {time.time() - t0:.1f}s"
    )

    # 8. Assemble TrueType font using FontBuilder
    glyph_order = [".notdef"] + sorted(k for k in glyphs.keys() if k != ".notdef")

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)

    # Recalculate accurate bounding boxes for all simple + composite glyphs
    glyf_table = fb.font["glyf"]
    for gname in glyph_order:
        g = glyf_table[gname]
        if g.numberOfContours != 0:
            g.recalcBounds(glyf_table)
            xMin = getattr(g, "xMin", 0)
            adv = metrics[gname][0]
            metrics[gname] = (adv, xMin)

    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT, lineGap=LINE_GAP)

    family_name = cfg["family_name"]
    ps_name = f"{cfg['ps_prefix']}-{style}"
    full_name = f"{family_name} {style}"
    lang_name = cfg["lang_name"]

    fb.setupNameTable(
        {
            "familyName": family_name,
            "styleName": style,
            "uniqueFontIdentifier": f"1.100;{cfg['uid_tag']};{ps_name}",
            "fullName": full_name,
            "version": "Version 1.100",
            "psName": ps_name,
            "copyright": f"Derived from Noto Sans CJK / Source Han Sans SC (SIL OFL 1.1). Pinyin & {lang_name} dictionary annotations CC BY-SA 4.0.",
            "description": f"Simplified & Traditional Chinese font (full U+4E00-U+9FFF coverage) with Pinyin above each character and {lang_name} word/character translations below.",
        }
    )

    fb.setupOS2(
        version=4,
        sTypoAscender=ASCENT,
        sTypoDescender=DESCENT,
        sTypoLineGap=LINE_GAP,
        usWinAscent=ASCENT,
        usWinDescent=abs(DESCENT),
        usWeightClass=700 if is_bold else 400,
        fsSelection=(0x0020 if is_bold else 0x0040) | 0x0080,  # USE_TYPO_METRICS
        sxHeight=557,
        sCapHeight=733,
    )
    fb.font["head"].macStyle = 0x0001 if is_bold else 0x0000
    fb.setupPost(formatType=3.0)  # Omit post glyph names to save ~450KB file size
    fb.setupMaxp()

    # 9. Compile OpenType GSUB feature table (chunked ExtensionSubst liga + calt)
    print("  Compiling OpenType GSUB ligature table...")
    gsub, n_sub = build_gsub_table(ligatures_by_first)
    fb.font["GSUB"] = gsub
    print(f"  Attached GSUB across {n_sub} subtables ({len(word_list)} word ligatures)")

    os.makedirs(DIST_DIR, exist_ok=True)
    ttf_path = os.path.join(DIST_DIR, f"{ps_name}.ttf")
    woff2_path = os.path.join(DIST_DIR, f"{ps_name}.woff2")

    fb.save(ttf_path)
    ttf_size = os.path.getsize(ttf_path) / (1024 * 1024)
    print(f"  Saved TTF:   {ttf_path} ({ttf_size:.2f} MB)")

    # Also save WOFF2 for fast web embedding (use native C++ woff2_compress if installed for ~30x speedup)
    import shutil
    import subprocess

    woff2_bin = shutil.which("woff2_compress")
    if woff2_bin:
        subprocess.run([woff2_bin, ttf_path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        fb.font.flavor = "woff2"
        fb.font.save(woff2_path)
    woff_size = os.path.getsize(woff2_path) / (1024 * 1024)
    print(f"  Saved WOFF2: {woff2_path} ({woff_size:.2f} MB) [total {time.time() - t0:.1f}s]")

    return ttf_path, woff2_path


def main():
    parser = argparse.ArgumentParser(description="Build HanziPinyin Sans font sets.")
    parser.add_argument(
        "--lang",
        choices=["id", "en", "all"],
        default="id",
        help="Language edition to build (id, en, or all)",
    )
    args = parser.parse_args()
    langs = ["id", "en"] if args.lang == "all" else [args.lang]

    reg_base = SHS_REGULAR if os.path.exists(SHS_REGULAR) else NOTO_REGULAR
    bold_base = SHS_BOLD if os.path.exists(SHS_BOLD) else NOTO_BOLD

    for lang in langs:
        cfg = LANG_CONFIGS[lang]
        dictionary = json.load(open(cfg["dict_path"], encoding="utf-8"))
        build_font("Regular", reg_base, HANZI_LIGHT_CANDIDATES, dictionary, cfg)
        build_font("Bold", bold_base, HANZI_MEDIUM_CANDIDATES, dictionary, cfg)
    print("\nAll requested fonts built successfully!")


if __name__ == "__main__":
    main()
