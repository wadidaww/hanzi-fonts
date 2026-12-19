#!/usr/bin/env python3
"""
Build a comprehensive Chinese (Simplified & Traditional, full U+4E00..U+9FFF + 〇)
-> Pinyin + English dictionary for HanziPinyinEN Sans fonts.

Combines:
1. Hand-curated core characters (Simplified & Traditional), particles, numbers, surnames, and everyday words
2. Full CC-CEDICT (125k+ entries indexed by both Simplified and Traditional headwords)
   with smart entry ranking, bound-morpheme compound resolution, and surname fallbacks
3. Unicode Unihan kDefinition + Unihan_Variants (Simplified <-> Traditional inheritance)
4. Official HSK 3.0 word list (levels 1-6) + Traditional counterparts for clean multi-character word ligatures
5. pypinyin + Unihan kMandarin/kHanyuPinyin for complete context-aware tone-marked Pinyin across all 20,992 Basic CJK characters
"""

import json
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from cjk_coverage import (
    ALL_BASIC_CJK_CHARS,
    extract_referenced_han_targets,
    get_word_pinyin_list,
    is_han_word,
    load_cedict_like,
    load_unihan_data,
    resolve_char_pinyin,
)

BASE_DIR = os.path.dirname(SCRIPT_DIR)
SRC_DIR = os.path.join(BASE_DIR, "data_sources")
OUT_PATH = os.path.join(BASE_DIR, "dictionary_en.json")

IS_HAN = is_han_word
ALLOWED_EN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 \-/'\.!?&()]{0,26}$")

# ---------------------------------------------------------------------------
# 1. Hand-curated core single characters (particles, pronouns, top HSK 1-3)
# ---------------------------------------------------------------------------
CURATED_CHARS_EN = {
    # Core grammar & particles
    "的": ("de", "of/'s"),
    "了": ("le", "(done)"),
    "是": ("shì", "is/be"),
    "不": ("bù", "not"),
    "在": ("zài", "at/in"),
    "有": ("yǒu", "have"),
    "和": ("hé", "and"),
    "个": ("gè", "(item)"),
    "吗": ("ma", "(Q?)"),
    "呢": ("ne", "(and?)"),
    "吧": ("ba", "(let's)"),
    "啊": ("a", "ah"),
    "着": ("zhe", "-ing"),
    "过": ("guò", "(ever)"),
    "得": ("de", "get"),
    "地": ("de", "-ly"),
    "把": ("bǎ", "hold"),
    "被": ("bèi", "by"),
    "给": ("gěi", "give"),
    "从": ("cóng", "from"),
    "到": ("dào", "to"),
    "向": ("xiàng", "toward"),
    "往": ("wǎng", "toward"),
    "离": ("lí", "away"),
    "比": ("bǐ", "than"),
    "跟": ("gēn", "with"),
    "对": ("duì", "right"),
    "为": ("wèi", "for"),
    "就": ("jiù", "then"),
    "才": ("cái", "only"),
    "都": ("dōu", "all"),
    "也": ("yě", "also"),
    "还": ("hái", "still"),
    "再": ("zài", "again"),
    "又": ("yòu", "again"),
    "很": ("hěn", "very"),
    "太": ("tài", "too"),
    "最": ("zuì", "most"),
    "更": ("gèng", "more"),
    "真": ("zhēn", "really"),
    "没": ("méi", "no/not"),
    "别": ("bié", "don't"),
    "只": ("zhǐ", "only"),
    "每": ("měi", "every"),
    "各": ("gè", "each"),
    "某": ("mǒu", "some"),
    "第": ("dì", "-th"),
    "本": ("běn", "book"),
    "张": ("zhāng", "sheet"),
    "条": ("tiáo", "strip"),
    "件": ("jiàn", "piece"),
    "双": ("shuāng", "pair"),
    "位": ("wèi", "seat"),
    "名": ("míng", "name"),
    "次": ("cì", "time"),
    "遍": ("biàn", "time"),
    "些": ("xiē", "some"),
    "点": ("diǎn", "o'clock"),
    "块": ("kuài", "piece"),
    "元": ("yuán", "yuan"),
    "角": ("jiǎo", "corner"),
    "毛": ("máo", "hair"),
    "斤": ("jīn", "jin"),
    "岁": ("suì", "yr old"),
    "号": ("hào", "number"),
    "种": ("zhǒng", "kind"),
    "辆": ("liàng", "(car)"),
    "套": ("tào", "set"),
    "杯": ("bēi", "cup"),
    "瓶": ("píng", "bottle"),
    "碗": ("wǎn", "bowl"),
    # Pronouns & questions
    "我": ("wǒ", "I/me"),
    "你": ("nǐ", "you"),
    "您": ("nín", "you"),
    "他": ("tā", "he/him"),
    "她": ("tā", "she/her"),
    "它": ("tā", "it"),
    "们": ("men", "(pl.)"),
    "这": ("zhè", "this"),
    "那": ("nà", "that"),
    "哪": ("nǎ", "which"),
    "谁": ("shéi", "who"),
    "什": ("shén", "what"),
    "么": ("me", "(sfx)"),
    "几": ("jǐ", "how many"),
    "多": ("duō", "many"),
    "少": ("shǎo", "few"),
    # Numbers
    "零": ("líng", "zero"),
    "一": ("yī", "one"),
    "二": ("èr", "two"),
    "两": ("liǎng", "two"),
    "三": ("sān", "three"),
    "四": ("sì", "four"),
    "五": ("wǔ", "five"),
    "六": ("liù", "six"),
    "七": ("qī", "seven"),
    "八": ("bā", "eight"),
    "九": ("jiǔ", "nine"),
    "十": ("shí", "ten"),
    "百": ("bǎi", "hundred"),
    "千": ("qiān", "thousand"),
    "万": ("wàn", "10k"),
    "亿": ("yì", "100M"),
    "半": ("bàn", "half"),
    # Common characters prone to surname collisions in CEDICT
    "王": ("wáng", "king"),
    "李": ("lǐ", "plum"),
    "刘": ("liú", "kill/Liu"),
    "陈": ("chén", "display"),
    "杨": ("yáng", "poplar"),
    "黄": ("huáng", "yellow"),
    "周": ("zhōu", "week"),
    "吴": ("wú", "Wu"),
    "徐": ("xú", "slow"),
    "孙": ("sūn", "grandson"),
    "马": ("mǎ", "horse"),
    "朱": ("zhū", "red"),
    "胡": ("hú", "beard"),
    "郭": ("guō", "outer wall"),
    "林": ("lín", "forest"),
    "何": ("hé", "what"),
    "高": ("gāo", "tall"),
    "梁": ("liáng", "beam"),
    "郑": ("zhèng", "solemn"),
    "罗": ("luó", "net"),
    "宋": ("sòng", "Song"),
    "谢": ("xiè", "thank"),
    "唐": ("táng", "Tang"),
    "韩": ("hán", "Korea"),
    "曹": ("cáo", "group"),
    "许": ("xǔ", "allow"),
    "邓": ("dèng", "Deng"),
    "萧": ("xiāo", "flute"),
    "冯": ("féng", "gallop"),
    "曾": ("céng", "once"),
    "程": ("chéng", "journey"),
    "蔡": ("cài", "Cai"),
    "彭": ("péng", "Peng"),
    "潘": ("pān", "Pan"),
    "袁": ("yuán", "Yuan"),
    "于": ("yú", "at/in"),
    "董": ("dǒng", "direct"),
    "余": ("yú", "surplus"),
    "苏": ("sū", "revive"),
    "叶": ("yè", "leaf"),
    "吕": ("lǚ", "pitch"),
    "魏": ("wèi", "tall"),
    "蒋": ("jiǎng", "Jiang"),
    "田": ("tián", "field"),
    "杜": ("dù", "block"),
    "丁": ("dīng", "cube"),
    "沈": ("shěn", "sink"),
    "姜": ("jiāng", "ginger"),
    "范": ("fàn", "model"),
    "江": ("jiāng", "river"),
    "傅": ("fù", "tutor"),
    "钟": ("zhōng", "clock"),
    "卢": ("lú", "cottage"),
    "汪": ("wāng", "pond"),
    "戴": ("dài", "wear"),
    "崔": ("cuī", "high"),
    "任": ("rèn", "appoint"),
    "陆": ("lù", "land"),
    "廖": ("liào", "Liao"),
    "姚": ("yáo", "handsome"),
    "方": ("fāng", "square"),
    "金": ("jīn", "gold"),
    "邱": ("qiū", "mound"),
    "夏": ("xià", "summer"),
    "谭": ("tán", "talk"),
    "韦": ("wéi", "leather"),
    "贾": ("jiǎ", "merchant"),
    "邹": ("zōu", "Zou"),
    "石": ("shí", "stone"),
    "熊": ("xióng", "bear"),
    "孟": ("mèng", "first"),
    "秦": ("qín", "Qin"),
    "阎": ("yán", "gate"),
    "薛": ("xuē", "Xue"),
    "侯": ("hóu", "marquis"),
    "雷": ("léi", "thunder"),
    "白": ("bái", "white"),
    "龙": ("lóng", "dragon"),
    "段": ("duàn", "section"),
    "郝": ("hǎo", "Hao"),
    "孔": ("kǒng", "hole"),
    "邵": ("shào", "Shao"),
    "史": ("shǐ", "history"),
    "毛": ("máo", "fur"),
    "常": ("cháng", "often"),
    "万": ("wàn", "10k"),
    "顾": ("gù", "look back"),
    "赖": ("lài", "rely"),
    "武": ("wǔ", "martial"),
    "康": ("kāng", "healthy"),
    "贺": ("hè", "congrats"),
    "严": ("yán", "strict"),
    "尹": ("yǐn", "govern"),
    "钱": ("qián", "money"),
    "施": ("shī", "apply"),
    "牛": ("niú", "cow"),
    "洪": ("hóng", "flood"),
    "龚": ("gōng", "Gong"),
    # Essential everyday verbs, nouns, adjectives
    "爱": ("ài", "love"),
    "吃": ("chī", "eat"),
    "喝": ("hē", "drink"),
    "看": ("kàn", "look"),
    "听": ("tīng", "listen"),
    "说": ("shuō", "speak"),
    "讲": ("jiǎng", "tell"),
    "读": ("dú", "read"),
    "写": ("xiě", "write"),
    "学": ("xué", "study"),
    "教": ("jiāo", "teach"),
    "做": ("zuò", "do/make"),
    "去": ("qù", "go"),
    "来": ("lái", "come"),
    "回": ("huí", "return"),
    "走": ("zǒu", "walk"),
    "跑": ("pǎo", "run"),
    "坐": ("zuò", "sit"),
    "站": ("zhàn", "stand"),
    "住": ("zhù", "live"),
    "睡": ("shuì", "sleep"),
    "买": ("mǎi", "buy"),
    "卖": ("mài", "sell"),
    "开": ("kāi", "open"),
    "关": ("guān", "close"),
    "想": ("xiǎng", "think"),
    "要": ("yào", "want"),
    "会": ("huì", "can"),
    "能": ("néng", "able"),
    "可": ("kě", "may"),
    "以": ("yǐ", "with"),
    "让": ("ràng", "let"),
    "请": ("qǐng", "please"),
    "问": ("wèn", "ask"),
    "叫": ("jiào", "call"),
    "找": ("zhǎo", "find"),
    "用": ("yòng", "use"),
    "穿": ("chuān", "wear"),
    "带": ("dài", "bring"),
    "拿": ("ná", "take"),
    "放": ("fàng", "put"),
    "送": ("sòng", "send"),
    "帮": ("bāng", "help"),
    "等": ("děng", "wait"),
    "玩": ("wán", "play"),
    "笑": ("xiào", "smile"),
    "哭": ("kū", "cry"),
    "唱": ("chàng", "sing"),
    "跳": ("tiào", "jump"),
    "飞": ("fēi", "fly"),
    "洗": ("xǐ", "wash"),
    "画": ("huà", "draw"),
    "打": ("dǎ", "hit"),
    "好": ("hǎo", "good"),
    "坏": ("huài", "bad"),
    "大": ("dà", "big"),
    "小": ("xiǎo", "small"),
    "矮": ("ǎi", "short"),
    "长": ("cháng", "long"),
    "短": ("duǎn", "short"),
    "新": ("xīn", "new"),
    "旧": ("jiù", "old"),
    "老": ("lǎo", "old"),
    "快": ("kuài", "fast"),
    "慢": ("màn", "slow"),
    "早": ("zǎo", "early"),
    "晚": ("wǎn", "late"),
    "冷": ("lěng", "cold"),
    "热": ("rè", "hot"),
    "忙": ("máng", "busy"),
    "累": ("lèi", "tired"),
    "难": ("nán", "hard"),
    "贵": ("guì", "pricey"),
    "远": ("yuǎn", "far"),
    "近": ("jìn", "near"),
    "红": ("hóng", "red"),
    "黑": ("hēi", "black"),
    "蓝": ("lán", "blue"),
    "绿": ("lǜ", "green"),
    "人": ("rén", "person"),
    "男": ("nán", "male"),
    "女": ("nǚ", "female"),
    "家": ("jiā", "home"),
    "国": ("guó", "country"),
    "中": ("zhōng", "middle"),
    "外": ("wài", "outside"),
    "内": ("nèi", "inside"),
    "上": ("shàng", "up/on"),
    "下": ("xià", "down"),
    "前": ("qián", "front"),
    "后": ("hòu", "back"),
    "左": ("zuǒ", "left"),
    "右": ("yòu", "right"),
    "里": ("lǐ", "inside"),
    "东": ("dōng", "east"),
    "西": ("xī", "west"),
    "南": ("nán", "south"),
    "北": ("běi", "north"),
    "天": ("tiān", "day/sky"),
    "日": ("rì", "sun/day"),
    "月": ("yuè", "month"),
    "年": ("nián", "year"),
    "时": ("shí", "time"),
    "分": ("fēn", "minute"),
    "秒": ("miǎo", "second"),
    "水": ("shuǐ", "water"),
    "火": ("huǒ", "fire"),
    "风": ("fēng", "wind"),
    "雨": ("yǔ", "rain"),
    "雪": ("xuě", "snow"),
    "云": ("yún", "cloud"),
    "山": ("shān", "mountain"),
    "河": ("hé", "river"),
    "海": ("hǎi", "sea"),
    "花": ("huā", "flower"),
    "草": ("cǎo", "grass"),
    "树": ("shù", "tree"),
    "木": ("mù", "wood"),
    "土": ("tǔ", "earth"),
    "手": ("shǒu", "hand"),
    "脚": ("jiǎo", "foot"),
    "头": ("tóu", "head"),
    "脸": ("liǎn", "face"),
    "口": ("kǒu", "mouth"),
    "嘴": ("zuǐ", "mouth"),
    "眼": ("yǎn", "eye"),
    "耳": ("ěr", "ear"),
    "鼻": ("bí", "nose"),
    "心": ("xīn", "heart"),
    "书": ("shū", "book"),
    "字": ("zì", "char"),
    "笔": ("bǐ", "pen"),
    "纸": ("zhǐ", "paper"),
    "车": ("chē", "car"),
    "船": ("chuán", "boat"),
    "路": ("lù", "road"),
    "门": ("mén", "door"),
    "窗": ("chuāng", "window"),
    "床": ("chuáng", "bed"),
    "饭": ("fàn", "meal"),
    "菜": ("cài", "dish"),
    "肉": ("ròu", "meat"),
    "鱼": ("yú", "fish"),
    "鸡": ("jī", "chicken"),
    "蛋": ("dàn", "egg"),
    "奶": ("nǎi", "milk"),
    "茶": ("chá", "tea"),
    "酒": ("jiǔ", "wine"),
    "糖": ("táng", "sugar"),
    "盐": ("yán", "salt"),
    "猫": ("māo", "cat"),
    "狗": ("gǒu", "dog"),
    "鸟": ("niǎo", "bird"),
    "羊": ("yáng", "sheep"),
    "猪": ("zhū", "pig"),
    "虎": ("hǔ", "tiger"),
    "电": ("diàn", "electric"),
    "脑": ("nǎo", "brain"),
    "网": ("wǎng", "net"),
    "话": ("huà", "speech"),
    "歌": ("gē", "song"),
    "音": ("yīn", "sound"),
    "影": ("yǐng", "shadow"),
    "光": ("guāng", "light"),
    "声": ("shēng", "voice"),
    "力": ("lì", "power"),
    "气": ("qì", "air"),
    "生": ("shēng", "life"),
    "死": ("sǐ", "die"),
    "病": ("bìng", "sick"),
    "药": ("yào", "medicine"),
    "梦": ("mèng", "dream"),
    "事": ("shì", "matter"),
    "物": ("wù", "thing"),
    "子": ("zi", "child"),
    "爸": ("bà", "dad"),
    "妈": ("mā", "mom"),
    "哥": ("gē", "bro"),
    "姐": ("jiě", "sis"),
    "弟": ("dì", "y. bro"),
    "妹": ("mèi", "y. sis"),
    "儿": ("ér", "son"),
    "工": ("gōng", "work"),
    "作": ("zuò", "make"),
    "汉": ("hàn", "Han"),
    "语": ("yǔ", "language"),
    "乐": ("lè", "happy"),
    "行": ("xíng", "walk/OK"),
    "馆": ("guǎn", "hall"),
    "图": ("tú", "picture"),
    "啡": ("fēi", "coffee"),
    "园": ("yuán", "garden"),
    "饺": ("jiǎo", "dumpling"),
    "〇": ("líng", "zero"),
    "赵": ("zhào", "Zhao"),
    "趙": ("zhào", "Zhao"),
    "吳": ("wú", "Wu"),
    "鄭": ("zhèng", "Zheng"),
    "尴": ("gān", "awkward"),
    "尷": ("gān", "awkward"),
    "尬": ("gà", "awkward"),
    "柠": ("níng", "lemon"),
    "檸": ("níng", "lemon"),
    "檬": ("méng", "lemon"),
    "莓": ("méi", "berry"),
    "蝴": ("hú", "butterfly"),
    "蝶": ("dié", "butterfly"),
    # Core Traditional Chinese characters (ensuring crisp glosses & primary heteronym readings)
    "個": ("gè", "(item)"),
    "們": ("men", "(pl.)"),
    "嗎": ("ma", "(Q?)"),
    "過": ("guò", "(ever)"),
    "著": ("zhe", "-ing"),
    "這": ("zhè", "this"),
    "哪": ("nǎ", "which"),
    "誰": ("shéi", "who"),
    "麼": ("me", "(sfx)"),
    "幾": ("jǐ", "how many"),
    "兩": ("liǎng", "two"),
    "萬": ("wàn", "10k"),
    "億": ("yì", "100M"),
    "還": ("hái", "still"),
    "從": ("cóng", "from"),
    "對": ("duì", "right"),
    "為": ("wèi", "for"),
    "會": ("huì", "can"),
    "讓": ("ràng", "let"),
    "請": ("qǐng", "please"),
    "問": ("wèn", "ask"),
    "謝": ("xiè", "thank"),
    "愛": ("ài", "love"),
    "聽": ("tīng", "listen"),
    "說": ("shuō", "speak"),
    "講": ("jiǎng", "tell"),
    "讀": ("dú", "read"),
    "寫": ("xiě", "write"),
    "學": ("xué", "study"),
    "習": ("xí", "practice"),
    "買": ("mǎi", "buy"),
    "賣": ("mài", "sell"),
    "開": ("kāi", "open"),
    "關": ("guān", "close"),
    "長": ("cháng", "long"),
    "樂": ("lè", "happy"),
    "國": ("guó", "country"),
    "語": ("yǔ", "language"),
    "漢": ("hàn", "Han"),
    "書": ("shū", "book"),
    "車": ("chē", "car"),
    "門": ("mén", "door"),
    "電": ("diàn", "electric"),
    "腦": ("nǎo", "brain"),
    "體": ("tǐ", "body"),
    "臺": ("tái", "stage/TW"),
    "灣": ("wān", "bay"),
    "點": ("diǎn", "o'clock"),
    "時": ("shí", "time"),
    "間": ("jiān", "between"),
    "見": ("jiàn", "see"),
    "東": ("dōng", "east"),
    "風": ("fēng", "wind"),
    "雲": ("yún", "cloud"),
    "馬": ("mǎ", "horse"),
    "鳥": ("niǎo", "bird"),
    "魚": ("yú", "fish"),
    "雞": ("jī", "chicken"),
    "龍": ("lóng", "dragon"),
    "錢": ("qián", "money"),
    "飯": ("fàn", "meal"),
    "麵": ("miàn", "noodles"),
    "館": ("guǎn", "hall"),
    "圖": ("tú", "picture"),
    "園": ("yuán", "garden"),
    "餃": ("jiǎo", "dumpling"),
    "處": ("chù", "place"),
    "應": ("yīng", "should"),
    "當": ("dāng", "act as"),
    "發": ("fā", "send/emit"),
    "乾": ("gān", "dry"),
    "難": ("nán", "hard"),
    "兄": ("xiōng", "elder bro"),
    "棵": ("kē", "(plant)"),
    "琴": ("qín", "zither"),
    "媳": ("xí", "wife/bride"),
    "粽": ("zòng", "zongzi"),
    "菊": ("jú", "chrysanthemum"),
    "俘": ("fú", "captive"),
    "卦": ("guà", "trigram"),
    "叮": ("dīng", "sting"),
    "叼": ("diāo", "hold"),
    "嗜": ("shì", "fond of"),
    "嫂": ("sǎo", "sis-in-law"),
    "岭": ("lǐng", "ridge"),
    "嶺": ("lǐng", "ridge"),
    "矣": ("yǐ", "(indeed)"),
    "袱": ("fú", "cloth wrap"),
    "辐": ("fú", "spoke"),
    "輻": ("fú", "spoke"),
    "辰": ("chén", "time/star"),
    "驮": ("tuó", "carry"),
    "馱": ("tuó", "carry"),
}

# ---------------------------------------------------------------------------
# 2. Hand-curated core multi-character words (idiomatic English + exact pinyin)
# ---------------------------------------------------------------------------
CURATED_WORDS_EN = {
    # Greetings & politeness
    "你好": (["nǐ", "hǎo"], "hello"),
    "您好": (["nín", "hǎo"], "hello (polite)"),
    "大家好": (["dà", "jiā", "hǎo"], "hello everyone"),
    "早上好": (["zǎo", "shang", "hǎo"], "good morning"),
    "下午好": (["xià", "wǔ", "hǎo"], "good afternoon"),
    "晚上好": (["wǎn", "shang", "hǎo"], "good evening"),
    "晚安": (["wǎn", "ān"], "good night"),
    "再见": (["zài", "jiàn"], "goodbye"),
    "拜拜": (["bài", "bài"], "bye-bye"),
    "谢谢": (["xiè", "xie"], "thank you"),
    "非常感谢": (["fēi", "cháng", "gǎn", "xiè"], "thank you very much"),
    "不客气": (["bú", "kè", "qi"], "you're welcome"),
    "不用谢": (["bú", "yòng", "xiè"], "no thanks needed"),
    "对不起": (["duì", "bu", "qǐ"], "I'm sorry"),
    "不好意思": (["bù", "hǎo", "yì", "si"], "excuse me / sorry"),
    "没关系": (["méi", "guān", "xi"], "no problem"),
    "请问": (["qǐng", "wèn"], "excuse me"),
    "欢迎": (["huān", "yíng"], "welcome"),
    "加油": (["jiā", "yóu"], "keep going!"),
    "恭喜": (["gōng", "xǐ"], "congrats"),
    "生日快乐": (["shēng", "rì", "kuài", "lè"], "happy birthday"),
    "新年快乐": (["xīn", "nián", "kuài", "lè"], "happy new year"),
    # Countries, places, languages
    "中国": (["zhōng", "guó"], "China"),
    "印尼": (["yìn", "ní"], "Indonesia"),
    "印度尼西亚": (["yìn", "dù", "ní", "xī", "yà"], "Indonesia"),
    "雅加达": (["yǎ", "jiā", "dá"], "Jakarta"),
    "巴厘岛": (["bā", "lí", "dǎo"], "Bali"),
    "北京": (["běi", "jīng"], "Beijing"),
    "上海": (["shàng", "hǎi"], "Shanghai"),
    "香港": (["xiāng", "gǎng"], "Hong Kong"),
    "台湾": (["tái", "wān"], "Taiwan"),
    "新加坡": (["xīn", "jiā", "pō"], "Singapore"),
    "马来西亚": (["mǎ", "lái", "xī", "yà"], "Malaysia"),
    "日本": (["rì", "běn"], "Japan"),
    "韩国": (["hán", "guó"], "South Korea"),
    "美国": (["měi", "guó"], "USA"),
    "英国": (["yīng", "guó"], "UK"),
    "法国": (["fǎ", "guó"], "France"),
    "德国": (["dé", "guó"], "Germany"),
    "中文": (["zhōng", "wén"], "Chinese"),
    "汉语": (["hàn", "yǔ"], "Mandarin"),
    "汉字": (["hàn", "zì"], "Hanzi"),
    "拼音": (["pīn", "yīn"], "pinyin"),
    "英语": (["yīng", "yǔ"], "English"),
    "英文": (["yīng", "wén"], "English"),
    "印尼语": (["yìn", "ní", "yǔ"], "Indonesian"),
    "外语": (["wài", "yǔ"], "foreign lang"),
    # Pronouns & questions
    "我们": (["wǒ", "men"], "we / us"),
    "你们": (["nǐ", "men"], "you (pl.)"),
    "他们": (["tā", "men"], "they / them"),
    "她们": (["tā", "men"], "they (fem.)"),
    "大家": (["dà", "jiā"], "everyone"),
    "自己": (["zì", "jǐ"], "oneself"),
    "什么": (["shén", "me"], "what"),
    "怎么": (["zěn", "me"], "how"),
    "怎么样": (["zěn", "me", "yàng"], "how about"),
    "为什么": (["wèi", "shén", "me"], "why"),
    "哪里": (["nǎ", "lǐ"], "where"),
    "这里": (["zhè", "lǐ"], "here"),
    "那里": (["nà", "lǐ"], "there"),
    "多少": (["duō", "shao"], "how much"),
    "什么时候": (["shén", "me", "shí", "hou"], "when"),
    # Time
    "今天": (["jīn", "tiān"], "today"),
    "明天": (["míng", "tiān"], "tomorrow"),
    "昨天": (["zuó", "tiān"], "yesterday"),
    "每天": (["měi", "tiān"], "every day"),
    "现在": (["xiàn", "zài"], "now"),
    "以前": (["yǐ", "qián"], "before"),
    "以后": (["yǐ", "hòu"], "after"),
    "早上": (["zǎo", "shang"], "morning"),
    "上午": (["shàng", "wǔ"], "morning"),
    "中午": (["zhōng", "wǔ"], "noon"),
    "下午": (["xià", "wǔ"], "afternoon"),
    "晚上": (["wǎn", "shang"], "evening"),
    "时候": (["shí", "hou"], "time / when"),
    "时间": (["shí", "jiān"], "time"),
    "小时": (["xiǎo", "shí"], "hour"),
    "分钟": (["fēn", "zhōng"], "minute"),
    "星期": (["xīng", "qī"], "week"),
    "周末": (["zhōu", "mò"], "weekend"),
    "今年": (["jīn", "nián"], "this year"),
    "明年": (["míng", "nián"], "next year"),
    "去年": (["qù", "nián"], "last year"),
    "马上": (["mǎ", "shàng"], "right away"),
    "经常": (["jīng", "cháng"], "often"),
    "总是": (["zǒng", "shì"], "always"),
    # Family & people
    "爸爸": (["bà", "ba"], "father"),
    "妈妈": (["mā", "ma"], "mother"),
    "父母": (["fù", "mǔ"], "parents"),
    "哥哥": (["gē", "ge"], "older bro"),
    "姐姐": (["jiě", "jie"], "older sis"),
    "弟弟": (["dì", "di"], "younger bro"),
    "妹妹": (["mèi", "mei"], "younger sis"),
    "爷爷": (["yé", "ye"], "grandpa"),
    "奶奶": (["nǎi", "nai"], "grandma"),
    "儿子": (["ér", "zi"], "son"),
    "女儿": (["nǚ", "ér"], "daughter"),
    "孩子": (["hái", "zi"], "child"),
    "家人": (["jiā", "rén"], "family"),
    "家庭": (["jiā", "tíng"], "family"),
    "丈夫": (["zhàng", "fu"], "husband"),
    "妻子": (["qī", "zi"], "wife"),
    "朋友": (["péng", "you"], "friend"),
    "同学": (["tóng", "xué"], "classmate"),
    "同事": (["tóng", "shì"], "colleague"),
    "老师": (["lǎo", "shī"], "teacher"),
    "学生": (["xué", "shēng"], "student"),
    "医生": (["yī", "shēng"], "doctor"),
    "护士": (["hù", "shi"], "nurse"),
    "先生": (["xiān", "sheng"], "Mr. / sir"),
    "小姐": (["xiǎo", "jie"], "Miss"),
    "女士": (["nǚ", "shì"], "Ms. / lady"),
    "老板": (["lǎo", "bǎn"], "boss"),
    "客人": (["kè", "rén"], "guest"),
    # Daily life, tech, places, food
    "电脑": (["diàn", "nǎo"], "computer"),
    "手机": (["shǒu", "jī"], "phone"),
    "电话": (["diàn", "huà"], "telephone"),
    "电视": (["diàn", "shì"], "TV"),
    "电影": (["diàn", "yǐng"], "movie"),
    "音乐": (["yīn", "yuè"], "music"),
    "银行": (["yín", "háng"], "bank"),
    "学校": (["xué", "xiào"], "school"),
    "大学": (["dà", "xué"], "university"),
    "教室": (["jiào", "shì"], "classroom"),
    "医院": (["yī", "yuàn"], "hospital"),
    "饭店": (["fàn", "diàn"], "restaurant"),
    "餐厅": (["cān", "tīng"], "restaurant"),
    "商店": (["shāng", "diàn"], "shop"),
    "超市": (["chāo", "shì"], "supermarket"),
    "机场": (["jī", "chǎng"], "airport"),
    "火车站": (["huǒ", "chē", "zhàn"], "train station"),
    "图书馆": (["tú", "shū", "guǎn"], "library"),
    "办公室": (["bàn", "gōng", "shì"], "office"),
    "公司": (["gōng", "sī"], "company"),
    "房间": (["fáng", "jiān"], "room"),
    "酒店": (["jiǔ", "diàn"], "hotel"),
    "公园": (["gōng", "yuán"], "park"),
    "咖啡": (["kā", "fēi"], "coffee"),
    "牛奶": (["niú", "nǎi"], "milk"),
    "苹果": (["píng", "guǒ"], "apple"),
    "香蕉": (["xiāng", "jiāo"], "banana"),
    "水果": (["shuǐ", "guǒ"], "fruit"),
    "米饭": (["mǐ", "fàn"], "rice"),
    "面条": (["miàn", "tiáo"], "noodles"),
    "面包": (["miàn", "bāo"], "bread"),
    "鸡蛋": (["jī", "dàn"], "egg"),
    "早饭": (["zǎo", "fàn"], "breakfast"),
    "午饭": (["wǔ", "fàn"], "lunch"),
    "晚饭": (["wǎn", "fàn"], "dinner"),
    "衣服": (["yī", "fu"], "clothes"),
    "鞋子": (["xié", "zi"], "shoes"),
    "桌子": (["zhuō", "zi"], "table"),
    "椅子": (["yǐ", "zi"], "chair"),
    "杯子": (["bēi", "zi"], "cup"),
    "飞机": (["fēi", "jī"], "airplane"),
    "火车": (["huǒ", "chē"], "train"),
    "汽车": (["qì", "chē"], "car"),
    "出租车": (["chū", "zū", "chē"], "taxi"),
    "公共汽车": (["gōng", "gòng", "qì", "chē"], "public bus"),
    "自行车": (["zì", "xíng", "chē"], "bicycle"),
    "天气": (["tiān", "qì"], "weather"),
    "东西": (["dōng", "xi"], "thing"),
    "问题": (["wèn", "tí"], "question"),
    "意思": (["yì", "si"], "meaning"),
    "名字": (["míng", "zi"], "name"),
    "事情": (["shì", "qing"], "matter"),
    "工作": (["gōng", "zuò"], "work"),
    "生活": (["shēng", "huó"], "life"),
    "世界": (["shì", "jiè"], "world"),
    "文化": (["wén", "huà"], "culture"),
    "历史": (["lì", "shǐ"], "history"),
    "经济": (["jīng", "jì"], "economy"),
    "社会": (["shè", "huì"], "society"),
    "科学": (["kē", "xué"], "science"),
    "技术": (["jì", "shù"], "technology"),
    "网络": (["wǎng", "luò"], "network"),
    "字体": (["zì", "tǐ"], "font"),
    "翻译": (["fān", "yì"], "translate"),
    # High-frequency verbs, adjectives, conjunctions
    "学习": (["xué", "xí"], "study"),
    "喜欢": (["xǐ", "huan"], "like"),
    "高兴": (["gāo", "xìng"], "happy"),
    "开心": (["kāi", "xīn"], "happy"),
    "快乐": (["kuài", "lè"], "happy"),
    "漂亮": (["piào", "liang"], "pretty"),
    "美丽": (["měi", "lì"], "beautiful"),
    "好吃": (["hǎo", "chī"], "delicious"),
    "好喝": (["hǎo", "hē"], "tasty"),
    "好看": (["hǎo", "kàn"], "good-looking"),
    "好玩": (["hǎo", "wán"], "fun"),
    "知道": (["zhī", "dào"], "know"),
    "不知道": (["bù", "zhī", "dào"], "don't know"),
    "认识": (["rèn", "shi"], "know"),
    "觉得": (["jué", "de"], "feel / think"),
    "认为": (["rèn", "wéi"], "believe"),
    "以为": (["yǐ", "wéi"], "assume"),
    "希望": (["xī", "wàng"], "hope"),
    "需要": (["xū", "yào"], "need"),
    "应该": (["yīng", "gāi"], "should"),
    "可以": (["kě", "yǐ"], "can / may"),
    "可能": (["kě", "néng"], "maybe"),
    "必须": (["bì", "xū"], "must"),
    "一定": (["yí", "dìng"], "definitely"),
    "准备": (["zhǔn", "bèi"], "prepare"),
    "开始": (["kāi", "shǐ"], "start"),
    "结束": (["jié", "shù"], "end"),
    "完成": (["wán", "chéng"], "complete"),
    "帮助": (["bāng", "zhù"], "help"),
    "休息": (["xiū", "xi"], "rest"),
    "睡觉": (["shuì", "jiào"], "sleep"),
    "起床": (["qǐ", "chuáng"], "get up"),
    "吃饭": (["chī", "fàn"], "eat meal"),
    "做饭": (["zuò", "fàn"], "cook"),
    "喝酒": (["hē", "jiǔ"], "drink wine"),
    "喝茶": (["hē", "chá"], "drink tea"),
    "看书": (["kàn", "shū"], "read books"),
    "唱歌": (["chàng", "gē"], "sing"),
    "跳舞": (["tiào", "wǔ"], "dance"),
    "游泳": (["yóu", "yǒng"], "swim"),
    "跑步": (["pǎo", "bù"], "run / jog"),
    "运动": (["yùn", "dòng"], "exercise"),
    "旅游": (["lǚ", "yóu"], "travel"),
    "购物": (["gòu", "wù"], "shopping"),
    "说话": (["shuō", "huà"], "speak"),
    "告诉": (["gào", "su"], "tell"),
    "回答": (["huí", "dá"], "answer"),
    "介绍": (["jiè", "shào"], "introduce"),
    "了解": (["liǎo", "jiě"], "understand"),
    "明白": (["míng", "bai"], "understand"),
    "忘记": (["wàng", "jì"], "forget"),
    "记得": (["jì", "de"], "remember"),
    "相信": (["xiāng", "xìn"], "believe"),
    "担心": (["dān", "xīn"], "worry"),
    "小心": (["xiǎo", "xīn"], "be careful"),
    "注意": (["zhù", "yì"], "pay attention"),
    "决定": (["jué", "dìng"], "decide"),
    "选择": (["xuǎn", "zé"], "choose"),
    "参加": (["cān", "jiā"], "join"),
    "使用": (["shǐ", "yòng"], "use"),
    "非常": (["fēi", "cháng"], "very"),
    "特别": (["tè", "bié"], "especially"),
    "比较": (["bǐ", "jiào"], "fairly"),
    "一点": (["yì", "diǎn"], "a little"),
    "一起": (["yì", "qǐ"], "together"),
    "一样": (["yí", "yàng"], "the same"),
    "一般": (["yì", "bān"], "ordinary"),
    "重要": (["zhòng", "yào"], "important"),
    "方便": (["fāng", "biàn"], "convenient"),
    "便宜": (["pián", "yi"], "cheap"),
    "简单": (["jiǎn", "dān"], "simple"),
    "容易": (["róng", "yì"], "easy"),
    "困难": (["kùn", "nan"], "difficult"),
    "清楚": (["qīng", "chu"], "clear"),
    "认真": (["rèn", "zhēn"], "serious"),
    "努力": (["nǔ", "lì"], "hardworking"),
    "健康": (["jiàn", "kāng"], "healthy"),
    "安全": (["ān", "quán"], "safe"),
    "干净": (["gān", "jìng"], "clean"),
    "安静": (["ān", "jìng"], "quiet"),
    "热闹": (["rè", "nao"], "lively"),
    "聪明": (["cōng", "ming"], "smart"),
    "舒服": (["shū", "fu"], "comfortable"),
    "因为": (["yīn", "wèi"], "because"),
    "所以": (["suǒ", "yǐ"], "so"),
    "但是": (["dàn", "shì"], "but"),
    "可是": (["kě", "shì"], "however"),
    "不过": (["bú", "guò"], "however"),
    "如果": (["rú", "guǒ"], "if"),
    "虽然": (["suī", "rán"], "although"),
    "而且": (["ér", "qiě"], "moreover"),
    "或者": (["huò", "zhě"], "or"),
    "还是": (["hái", "shì"], "or / still"),
    "然后": (["rán", "hòu"], "then"),
    "其实": (["qí", "shí"], "actually"),
    "当然": (["dāng", "rán"], "of course"),
    "已经": (["yǐ", "jīng"], "already"),
    "正在": (["zhèng", "zài"], "currently"),
    "没有": (["méi", "yǒu"], "don't have"),
    "不是": (["bú", "shì"], "is not"),
    "不要": (["bú", "yào"], "don't"),
    "不能": (["bù", "néng"], "cannot"),
    "不会": (["bú", "huì"], "won't"),
    "不错": (["bú", "cuò"], "not bad"),
    "不同": (["bù", "tóng"], "different"),
    "真的": (["zhēn", "de"], "really"),
    "很多": (["hěn", "duō"], "many / a lot"),
    "很好": (["hěn", "hǎo"], "very good"),
}

NOISE_PREFIXES = (
    "surname ", "variant of", "old variant of", "used in ", "abbr. for",
    "abbr. ", "cl:", "see ", "also written", "also pr.", "archaic ",
    "taiwan pr.", "erhua variant", "japanese variant", "classifier for",
    "measure word", "modal particle", "particle ", "interjection",
    "bound form", "one of the", "ancient ", "name of ", "short name for",
    "same as ", "lit. ", "fig. ", "idiom", "proverb", "slang",
    "kangxi radical", "radical ", "(j)", "(k)",
)


def clean_en_gloss(raw_list: list[str], max_len: int = 12, is_single: bool = False) -> str | None:
    """Pick a crisp, natural English gloss from CC-CEDICT or Unihan definitions."""
    scored = []
    for idx, raw in enumerate(raw_list):
        if not raw:
            continue
        # Remove parentheticals like (coll.), (bound form), (sth), (Cant.), etc. FIRST
        # so entries like "(bound form) to practice" cleanly yield "practice"!
        s = re.sub(r"\([^)]*\)", "", raw)
        s = re.sub(r"\[[^\]]*\]", "", s).strip()
        if not s:
            continue
        low_raw = s.lower()
        if any(low_raw.startswith(p) for p in NOISE_PREFIXES):
            continue
        for sub_idx, part in enumerate(re.split(r"[;,/]+", s)):
            p = re.sub(r"\s+", " ", part).strip(" .:;,-'\"")
            if not p:
                continue
            low = p.lower()
            if any(low.startswith(np) for np in NOISE_PREFIXES):
                continue
            if "radical" in low or "variant" in low or "surname" in low:
                continue
            # Strip leading "to " / "a " / "an " / "the " for compact glyph labels
            for art in ("to ", "an ", "the ", "a "):
                if low.startswith(art) and len(p) > len(art) + 2:
                    p = p[len(art) :].strip()
                    low = p.lower()
                    break
            # Drop trailing " sth" or " sb" or " etc"
            p = re.sub(r"\b(sth|sb|etc)\b", "", p).strip()
            p = re.sub(r"\s+", " ", p).strip(" .:;,-")
            if not p or len(p) > max_len:
                continue
            if not ALLOWED_EN_RE.match(p):
                continue
            if is_single and len(p.split()) > 2:
                continue
            score = idx * 10 + sub_idx * 3 + (0 if " " not in p else 4) + len(p) * 0.2
            scored.append((score, p))
    if not scored:
        return None
    scored.sort(key=lambda x: x[0])
    return scored[0][1]


def extract_proper_fallback_en(items: list[tuple[bool, str, list[str]]], max_len: int = 12) -> str | None:
    """Fallback for characters whose only dictionary entry is a surname or proper place/state name."""
    for _is_prop, _py, defs in items:
        for d in defs:
            m = re.match(r"^surname\s+([A-Z][A-Za-z'-]{1,10})\b", d.strip())
            if m and len(m.group(1)) <= max_len:
                return m.group(1)
            m2 = re.match(r"^([A-Z][A-Za-z'-]{1,10}),\s+(?:a|an|one of)\b", d.strip())
            if m2 and len(m2.group(1)) <= max_len:
                return m2.group(1)
    return None


def cedict_best_gloss(cedict_entries, headword: str, max_len: int, is_single: bool) -> str | None:
    items = cedict_entries.get(headword)
    if not items:
        return None
    for is_proper, _py, defs in items:
        if is_proper:
            continue
        g = clean_en_gloss(defs, max_len=max_len, is_single=is_single)
        if g:
            return g
    for is_proper, _py, defs in items:
        if not is_proper:
            continue
        g = clean_en_gloss(defs, max_len=max_len, is_single=is_single)
        if g:
            return g
    return None


def main():
    lc_vocab = json.load(open(os.path.join(SRC_DIR, "lc_vocab.json"), encoding="utf-8"))
    cedict, simp_to_trads, cedict_char_pairs = load_cedict_like(os.path.join(SRC_DIR, "cedict_ts.u8"))
    unihan_pinyin, unihan_defs, unihan_vars = load_unihan_data()

    # Merge single-char variant links from Unihan + CC-CEDICT trad<->simp pairs
    merged_vars: dict[str, list[str]] = {}
    for ch in ALL_BASIC_CJK_CHARS:
        vlist = list(cedict_char_pairs.get(ch, []))
        for uv in unihan_vars.get(ch, []):
            if uv not in vlist:
                vlist.append(uv)
        if vlist:
            merged_vars[ch] = vlist

    hsk_words = {}
    hsk_chars_by_lvl = {}
    for item in lc_vocab:
        w = item["word"]
        if not IS_HAN(w):
            continue
        lvl = item["level"]
        if w not in hsk_words or lvl < hsk_words[w]["level"]:
            hsk_words[w] = item
        for ch in w:
            if ch not in hsk_chars_by_lvl or lvl < hsk_chars_by_lvl[ch]:
                hsk_chars_by_lvl[ch] = lvl

    chars: dict[str, dict[str, str]] = {}
    words: dict[str, dict] = {}

    # --- Layer 1: Hand-curated core characters (Simplified & Traditional) ---
    for ch, (py, gloss) in CURATED_CHARS_EN.items():
        if IS_HAN(ch) and len(ch) == 1:
            chars[ch] = {"pinyin": py, "gloss": gloss}

    # --- Layer 2: Direct glosses across ALL 20,992 Basic CJK characters (+ 〇) ---
    for ch in ALL_BASIC_CJK_CHARS:
        if ch in chars:
            continue
        py = resolve_char_pinyin(ch, None, unihan_pinyin, cedict, merged_vars)

        # 2a. CC-CEDICT (Simplified & Traditional headwords)
        gloss = cedict_best_gloss(cedict, ch, max_len=13, is_single=True)
        # 2b. HSK vocabulary fallback
        if not gloss and ch in hsk_words:
            gloss = clean_en_gloss(hsk_words[ch].get("gloss_en") or [], max_len=13, is_single=True)
        # 2c. Unihan kDefinition (14,500+ scholarly English definitions)
        if not gloss and ch in unihan_defs:
            gloss = clean_en_gloss(unihan_defs[ch], max_len=13, is_single=True)
        # 2d. Bound-morpheme / cross-reference compound resolution ("used in 柠檬", "see 尴尬", "variant of X")
        if not gloss and ch in cedict:
            all_defs = [d for _p, _py, ds in cedict[ch] for d in ds]
            for ref_w in extract_referenced_han_targets(all_defs, ch):
                gloss = cedict_best_gloss(cedict, ref_w, max_len=13, is_single=True)
                if not gloss and len(ref_w) == 1 and ref_w in unihan_defs:
                    gloss = clean_en_gloss(unihan_defs[ref_w], max_len=13, is_single=True)
                if gloss:
                    break
        # 2e. Surname / proper state name fallback (e.g. "surname Wu" -> "Wu")
        if not gloss and ch in cedict:
            gloss = extract_proper_fallback_en(cedict[ch], max_len=13)

        chars[ch] = {
            "pinyin": py,
            "gloss": gloss or "",
        }

    # --- Layer 3: Variant gloss & pinyin inheritance (Simplified <-> Traditional / Unihan variants) ---
    for _pass in range(2):
        inherited = 0
        for ch in ALL_BASIC_CJK_CHARS:
            info = chars[ch]
            if not info["gloss"]:
                for vch in merged_vars.get(ch, []):
                    vg = chars.get(vch, {}).get("gloss", "")
                    if vg:
                        info["gloss"] = vg
                        inherited += 1
                        break
            if not info["pinyin"]:
                for vch in merged_vars.get(ch, []):
                    vp = chars.get(vch, {}).get("pinyin", "")
                    if vp:
                        info["pinyin"] = vp
                        break
        if inherited == 0:
            break

    char_py_map = {ch: info["pinyin"] for ch, info in chars.items()}

    # --- Layer 4: Multi-character words (Simplified + Traditional OpenType ligatures) ---
    BAD_STARTS = set("的了着吗呢吧啊呀嘛啦嗎")
    ALLOWED_ENDING_DE = {"好的", "是的", "真的", "别的", "有的", "目的", "的确", "似的"}

    def add_word_and_trad(w_simp: str, py_list: list[str], gloss: str):
        if len(py_list) == len(w_simp) and all(c in chars for c in w_simp):
            if w_simp not in words:
                words[w_simp] = {"pinyin": py_list, "gloss": gloss}
            for w_trad in simp_to_trads.get(w_simp, []):
                if (
                    w_trad != w_simp
                    and len(w_trad) == len(w_simp)
                    and w_trad not in words
                    and all(c in chars for c in w_trad)
                ):
                    # Preserve exact context-aware heteronym/neutral-tone Pinyin from the Simplified entry!
                    words[w_trad] = {"pinyin": py_list, "gloss": gloss}

    # 4a. Hand-curated core words (+ automatic Traditional counterparts!)
    for w, (py_list, gloss) in CURATED_WORDS_EN.items():
        add_word_and_trad(w, py_list, gloss)

    # 4b. HSK 1-6 clean 2-4 character words (+ automatic Traditional counterparts!)
    hsk_multi = [
        item for item in hsk_words.values()
        if 2 <= len(item["word"]) <= 4 and item["level"] <= 6
    ]
    hsk_multi.sort(key=lambda x: (x["level"], x["word"]))

    for item in hsk_multi:
        w = item["word"]
        if w in words:
            continue
        if w[0] in BAD_STARTS:
            continue
        if w.endswith("的") and w not in ALLOWED_ENDING_DE:
            continue
        if not all(c in chars for c in w):
            continue
        max_len = 7 * len(w) + 2
        gloss = cedict_best_gloss(cedict, w, max_len=max_len, is_single=False)
        if not gloss:
            gloss = clean_en_gloss(item.get("gloss_en") or [], max_len=max_len, is_single=False)
        if gloss:
            py_list = get_word_pinyin_list(w, char_py_map)
            add_word_and_trad(w, py_list, gloss)

    # Verify all word characters exist in chars
    for w in list(words.keys()):
        if not all(c in chars for c in w):
            del words[w]

    basic_covered = sum(1 for cp in range(0x4E00, 0xA000) if chr(cp) in chars)
    out = {
        "meta": {
            "language": "en",
            "unicode_range": "U+4E00..U+9FFF (+ U+3007)",
            "basic_cjk_covered": basic_covered,
            "total_chars": len(chars),
            "chars_with_pinyin": sum(1 for v in chars.values() if v["pinyin"]),
            "chars_with_gloss": sum(1 for v in chars.values() if v["gloss"]),
            "chars_pinyin_only": sum(1 for v in chars.values() if v["pinyin"] and not v["gloss"]),
            "total_words": len(words),
            "words_by_len": {
                str(n): sum(1 for w in words if len(w) == n)
                for n in sorted(set(len(w) for w in words))
            },
        },
        "chars": {k: chars[k] for k in sorted(chars)},
        "words": {k: words[k] for k in sorted(words)},
    }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("English dictionary written to:", OUT_PATH)
    print("Stats:", json.dumps(out["meta"], indent=2))

    for max_lvl in [1, 2, 3, 4, 5, 6, 7]:
        lvl_chars = {ch for ch, lvl in hsk_chars_by_lvl.items() if lvl <= max_lvl}
        if not lvl_chars:
            continue
        with_g = sum(1 for ch in lvl_chars if chars.get(ch, {}).get("gloss"))
        print(f"HSK 1-{max_lvl} chars with English gloss: {with_g}/{len(lvl_chars)} ({100*with_g/len(lvl_chars):.1f}%)")

    samples = [
        "你好，我是学生，我很喜欢学习中文！",
        "你好，我是學生，我很喜歡學習中文和電腦科學！",
        "臺灣、香港、新加坡和印度尼西亞都是好朋友。",
        "赵钱孙李，周吴郑王；柠檬草莓，蝴蝶尴尬。",
    ]
    print("\n--- Sample sentence token preview ---")
    for s in samples:
        i = 0
        toks = []
        while i < len(s):
            matched = None
            for n in (5, 4, 3, 2):
                sub = s[i : i + n]
                if sub in words:
                    matched = (sub, " ".join(words[sub]["pinyin"]), words[sub]["gloss"])
                    i += n
                    break
            if not matched:
                ch = s[i]
                if ch in chars:
                    toks.append((ch, chars[ch]["pinyin"], chars[ch]["gloss"]))
                else:
                    toks.append((ch, "", ""))
                i += 1
            else:
                toks.append(matched)
        print(" ", s)
        print("   ->", " | ".join(f"{t[0]}({t[1]}={t[2]})" if (t[1] or t[2]) else t[0] for t in toks))


if __name__ == "__main__":
    main()
