#!/usr/bin/env python3
"""
Shared Unicode Basic CJK (U+4E00..U+9FFF + U+3007) coverage utilities:
- Enumerates all 20,992 Basic CJK Unified Ideographs (+ U+3007 〇)
- Loads Unihan readings (kMandarin, kHanyuPinyin, kTGHZ2013, kXHC1983, kDefinition)
- Loads Unihan variants (Simplified <-> Traditional & semantic/orthographic variants)
- Converts numeric CEDICT/CIDICT Pinyin (e.g. 'lu:4', 'zhao4') to tone-marked Pinyin ('lǜ', 'zhào')
- Builds a high-confidence English -> Indonesian concise gloss map by aligning CC-CEDICT & CC-CIDICT
"""

from __future__ import annotations

import os
import re
import unicodedata
from collections import Counter, defaultdict
import pypinyin

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_SOURCES_DIR = os.path.join(REPO_ROOT, "data_sources")
UNIHAN_DIR = os.path.join(DATA_SOURCES_DIR, "unihan")
CEDICT_PATH = os.path.join(DATA_SOURCES_DIR, "cedict_ts.u8")
CIDICT_PATH = os.path.join(REPO_ROOT, "hanzi-indo", "data", "cidict_raw")

# All 20,992 Basic CJK Unified Ideographs (U+4E00..U+9FFF) plus U+3007 (〇)
ALL_BASIC_CJK_CHARS: list[str] = ["\u3007"] + [chr(cp) for cp in range(0x4E00, 0xA000)]
ALL_BASIC_CJK_SET: set[str] = set(ALL_BASIC_CJK_CHARS)

DICT_LINE_RE = re.compile(r"^(\S+)\s+(\S+)\s+\[([^\]]+)\]\s+/(.+)/\s*$")
CJK_CHAR_RE = re.compile(r"[\u3007\u4e00-\u9fff]")
CJK_WORD_RE = re.compile(r"[\u3007\u4e00-\u9fff]{1,6}")


def is_han_word(s: str) -> bool:
    return bool(s) and all(c == "\u3007" or ("\u4e00" <= c <= "\u9fff") for c in s)


_TONE_VOWELS = {
    "a": "āáǎàa",
    "e": "ēéěèe",
    "i": "īíǐìi",
    "o": "ōóǒòo",
    "u": "ūúǔùu",
    "ü": "ǖǘǚǜü",
}


def numeric_pinyin_to_tone(syllable: str) -> str:
    """Convert a single numeric Pinyin syllable (e.g. 'lu:4', 'zhao4', 'ni3') to tone-marked Pinyin."""
    s = syllable.strip().lower().replace("u:", "ü").replace("v", "ü")
    if not s:
        return ""
    if s in ("r5", "r"):
        return "r"
    tone = 5
    if s[-1].isdigit():
        d = int(s[-1])
        s = s[:-1]
        if 1 <= d <= 5:
            tone = d
    if not s or not all(c.isalpha() or c == "ü" for c in s):
        return ""
    if tone == 5:
        return s

    idx = -1
    if "a" in s:
        idx = s.index("a")
    elif "e" in s:
        idx = s.index("e")
    elif "ou" in s:
        idx = s.index("o")
    else:
        for i in range(len(s) - 1, -1, -1):
            if s[i] in _TONE_VOWELS:
                idx = i
                break
    if idx < 0:
        return s
    ch = s[idx]
    marked = _TONE_VOWELS[ch][tone - 1]
    return unicodedata.normalize("NFC", s[:idx] + marked + s[idx + 1 :])


def load_unihan_data(unihan_dir: str = UNIHAN_DIR):
    """
    Return:
      unihan_pinyin: dict[char, str]
      unihan_defs:   dict[char, list[str]]
      unihan_vars:   dict[char, list[str]]  (ordered by variant priority)
    """
    raw_readings: dict[str, dict[str, str]] = defaultdict(dict)
    unihan_defs: dict[str, list[str]] = {}

    readings_path = os.path.join(unihan_dir, "Unihan_Readings.txt")
    if os.path.exists(readings_path):
        with open(readings_path, encoding="utf-8") as f:
            for line in f:
                if not line.startswith("U+"):
                    continue
                parts = line.rstrip("\n").split("\t", 2)
                if len(parts) < 3:
                    continue
                cp = int(parts[0][2:], 16)
                if cp != 0x3007 and not (0x4E00 <= cp <= 0x9FFF):
                    continue
                ch = chr(cp)
                field, val = parts[1], parts[2].strip()
                if field == "kDefinition":
                    unihan_defs[ch] = [d.strip() for d in re.split(r"[;]+", val) if d.strip()]
                elif field in ("kMandarin", "kHanyuPinyin", "kTGHZ2013", "kXHC1983", "kHanyuPinlu"):
                    raw_readings[ch][field] = val

    unihan_pinyin: dict[str, str] = {}
    for ch, fields in raw_readings.items():
        py = ""
        if "kMandarin" in fields:
            py = fields["kMandarin"].split()[0]
        elif "kTGHZ2013" in fields:
            # e.g. 421.090:zhào
            token = fields["kTGHZ2013"].split()[0]
            py = token.split(":")[-1].split(",")[0]
        elif "kXHC1983" in fields:
            token = fields["kXHC1983"].split()[0]
            py = token.split(":")[-1].split(",")[0]
        elif "kHanyuPinyin" in fields:
            token = fields["kHanyuPinyin"].split()[0]
            py = token.split(":")[-1].split(",")[0]
        elif "kHanyuPinlu" in fields:
            token = fields["kHanyuPinlu"].split()[0]
            py = re.sub(r"\([^)]*\)", "", token)
        py = unicodedata.normalize("NFC", py.strip().lower())
        if py:
            unihan_pinyin[ch] = py

    var_buckets: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    variants_path = os.path.join(unihan_dir, "Unihan_Variants.txt")
    if os.path.exists(variants_path):
        with open(variants_path, encoding="utf-8") as f:
            for line in f:
                if not line.startswith("U+"):
                    continue
                parts = line.rstrip("\n").split("\t", 2)
                if len(parts) < 3:
                    continue
                cp = int(parts[0][2:], 16)
                if cp != 0x3007 and not (0x4E00 <= cp <= 0x9FFF):
                    continue
                ch = chr(cp)
                field, val = parts[1], parts[2]
                for hex_cp in re.findall(r"U\+([0-9A-F]{4,5})", val):
                    vcp = int(hex_cp, 16)
                    if (vcp == 0x3007 or (0x4E00 <= vcp <= 0x9FFF)) and vcp != cp:
                        vch = chr(vcp)
                        if vch not in var_buckets[ch][field]:
                            var_buckets[ch][field].append(vch)

    priority_fields = (
        "kSimplifiedVariant",
        "kTraditionalVariant",
        "kSemanticVariant",
        "kSpecializedSemanticVariant",
        "kZVariant",
    )
    unihan_vars: dict[str, list[str]] = {}
    for ch, fdict in var_buckets.items():
        ordered = []
        for pf in priority_fields:
            for vch in fdict.get(pf, []):
                if vch not in ordered:
                    ordered.append(vch)
        for pf, vlist in fdict.items():
            if pf not in priority_fields:
                for vch in vlist:
                    if vch not in ordered:
                        ordered.append(vch)
        if ordered:
            unihan_vars[ch] = ordered

    return unihan_pinyin, unihan_defs, unihan_vars


def load_cedict_like(path: str):
    """
    Parse a CC-CEDICT or CC-CIDICT file, indexing BOTH simplified AND traditional headwords!
    Returns:
      by_headword: dict[word, list[tuple[bool, str, list[str]]]]
         -> [(is_proper, raw_pinyin, [defs...]), ...] sorted lowercase-first
      simp_to_trads: dict[simp_word, list[trad_word]]
      char_pairs: dict[char, list[char]] (trad <-> simp single-char links)
    """
    by_headword: dict[str, list[tuple[bool, str, list[str]]]] = defaultdict(list)
    simp_to_trads: dict[str, list[str]] = defaultdict(list)
    char_pairs: dict[str, list[str]] = defaultdict(list)

    if not os.path.exists(path):
        return by_headword, simp_to_trads, char_pairs

    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line or line.startswith("#"):
                continue
            m = DICT_LINE_RE.match(line)
            if not m:
                continue
            trad, simp, py, defs_raw = m.groups()
            defs = [d.strip() for d in defs_raw.split("/") if d.strip()]
            is_proper = bool(py and py[0].isupper())

            if is_han_word(simp):
                by_headword[simp].append((is_proper, py, defs))
            if trad != simp and is_han_word(trad):
                by_headword[trad].append((is_proper, py, defs))
                if is_han_word(simp) and trad not in simp_to_trads[simp]:
                    simp_to_trads[simp].append(trad)
                if len(trad) == 1 and len(simp) == 1:
                    if simp not in char_pairs[trad]:
                        char_pairs[trad].append(simp)
                    if trad not in char_pairs[simp]:
                        char_pairs[simp].append(trad)

    for k in by_headword:
        by_headword[k].sort(key=lambda x: (1 if x[0] else 0))

    return by_headword, simp_to_trads, char_pairs


def resolve_char_pinyin(
    ch: str,
    curated_pinyin: str | None,
    unihan_pinyin: dict[str, str],
    dict_entries_by_char: dict[str, list[tuple[bool, str, list[str]]]],
    variants_map: dict[str, list[str]],
) -> str:
    """Resolve the best tone-marked Mandarin Pinyin for any single Basic CJK character."""
    if curated_pinyin:
        return unicodedata.normalize("NFC", curated_pinyin)
    if ch == "\u3007":
        return "líng"

    res = pypinyin.pinyin(ch, style=pypinyin.Style.TONE, heteronym=False, errors="ignore")
    if res and res[0] and res[0][0] and res[0][0] != ch:
        py = unicodedata.normalize("NFC", res[0][0].strip())
        if all(ord(c) < 0x3000 for c in py):
            return py

    if ch in unihan_pinyin:
        return unihan_pinyin[ch]

    if ch in dict_entries_by_char:
        for _is_prop, raw_py, _defs in dict_entries_by_char[ch]:
            first_syl = raw_py.strip().split()[0] if raw_py.strip() else ""
            conv = numeric_pinyin_to_tone(first_syl)
            if conv:
                return conv

    # Variant fallback (e.g. rare Traditional/orthographic variant of a standard character)
    for vch in variants_map.get(ch, []):
        res_v = pypinyin.pinyin(vch, style=pypinyin.Style.TONE, heteronym=False, errors="ignore")
        if res_v and res_v[0] and res_v[0][0] and res_v[0][0] != vch:
            py = unicodedata.normalize("NFC", res_v[0][0].strip())
            if all(ord(c) < 0x3000 for c in py):
                return py
        if vch in unihan_pinyin:
            return unihan_pinyin[vch]

    return ""


def get_word_pinyin_list(
    word: str,
    char_pinyin_fallback: dict[str, str],
) -> list[str]:
    """Return context-aware per-character tone-marked Pinyin list of length == len(word)."""
    res = pypinyin.pinyin(word, style=pypinyin.Style.TONE, heteronym=False)
    out: list[str] = []
    if len(res) == len(word):
        for ch, item in zip(word, res):
            cand = unicodedata.normalize("NFC", item[0].strip()) if item and item[0] else ""
            if cand and cand != ch and all(ord(c) < 0x3000 for c in cand):
                out.append(cand)
            else:
                out.append(char_pinyin_fallback.get(ch, ""))
        return out

    # Character-by-character fallback if pypinyin merged/split anything unusual
    for ch in word:
        r = pypinyin.pinyin(ch, style=pypinyin.Style.TONE, heteronym=False, errors="ignore")
        if r and r[0] and r[0][0] and r[0][0] != ch:
            out.append(unicodedata.normalize("NFC", r[0][0].strip()))
        else:
            out.append(char_pinyin_fallback.get(ch, ""))
    return out


def extract_referenced_han_targets(defs: list[str], self_char: str) -> list[str]:
    """
    Extract referenced Chinese compounds/variants from metadata definitions such as:
      - 'used in 檸檬|柠檬[ning2 meng2]' / 'digunakan dalam 檸檬|柠檬[ning2 meng2]'
      - 'see 尷尬|尴尬[gan1 ga4]' / 'lihat 尷尬|尴尬[gan1 ga4]'
      - 'variant of 體|体[ti3]' / 'varian dari 體|体[ti3]'
      - 'same as X' / 'sama dengan X' / 'abbr. for XY' / 'singkatan dari XY'
    """
    targets: list[str] = []
    ref_clues = (
        "used in", "see ", "variant of", "old variant", "same as", "abbr. for", "abbr. of",
        "also written", "short for",
        "digunakan dalam", "digunakan di", "lihat ", "varian ", "variasi ", "sama dengan",
        "singkatan ", "bentuk ", "kependekan ",
    )
    for d in defs:
        low = d.strip().lower()
        if any(clue in low for clue in ref_clues):
            for w in CJK_WORD_RE.findall(d):
                if w != self_char and w not in targets:
                    targets.append(w)
    return targets


def build_en_to_id_lexicon(
    cedict_by_hw: dict[str, list[tuple[bool, str, list[str]]]],
    cidict_by_hw: dict[str, list[tuple[bool, str, list[str]]]],
    clean_en_fn,
    clean_id_fn,
) -> dict[str, str]:
    """
    Align CC-CEDICT and CC-CIDICT on shared Chinese headwords to build an accurate
    concise English gloss -> concise Indonesian gloss lookup table for Unihan fallback.
    """
    pair_counts: dict[str, Counter] = defaultdict(Counter)
    shared_keys = set(cedict_by_hw.keys()) & set(cidict_by_hw.keys())
    for hw in shared_keys:
        if len(hw) > 3:
            continue
        en_items = cedict_by_hw[hw]
        id_items = cidict_by_hw[hw]
        en_g = None
        for is_prop, _py, defs in en_items:
            if not is_prop:
                en_g = clean_en_fn(defs, max_len=14, is_single=(len(hw) == 1))
                if en_g:
                    break
        if not en_g:
            continue
        id_g = None
        for is_prop, _py, defs in id_items:
            if not is_prop:
                for d in defs:
                    id_g = clean_id_fn(d, max_len=13, is_single=(len(hw) == 1))
                    if id_g:
                        break
            if id_g:
                break
        if en_g and id_g:
            pair_counts[en_g.lower()][id_g.lower()] += 1

    en_to_id: dict[str, str] = {}
    for en_k, counter in pair_counts.items():
        best_id, best_n = counter.most_common(1)[0]
        if best_n >= 1 and len(best_id) <= 12:
            en_to_id[en_k] = best_id
    return en_to_id
