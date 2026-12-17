#!/usr/bin/env python3
"""
Build a clean, curated Simplified Chinese -> Pinyin + English dictionary
for HanziPinyinEN Sans fonts.

Combines:
1. Hand-curated core characters, particles, numbers, and everyday words
2. Full CC-CEDICT (125k+ entries) with smart entry ranking that skips
   surname/variant/classifier noise and strips verbose qualifiers & leading 'to '
3. Official HSK 3.0 word list (levels 1-6) to select clean, high-value
   multi-character OpenType word ligatures without phrase-hijacking noise
4. pypinyin for accurate context-aware per-character tone-marked pinyin
"""

import json
import os
import re
import pypinyin

BASE_DIR = "/home/antigravity/chinese-pinyin-id-fonts"
SRC_DIR = os.path.join(BASE_DIR, "data_sources")
OUT_PATH = os.path.join(BASE_DIR, "dictionary_en.json")

IS_HAN = lambda s: bool(s) and all("\u4e00" <= c <= "\u9fff" for c in s)
ALLOWED_EN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 \-/'\.!?&]{0,26}$")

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

CEDICT_LINE_RE = re.compile(r"^(\S+)\s+(\S+)\s+\[([^\]]+)\]\s+/(.+)/\s*$")

NOISE_PREFIXES = (
    "surname ", "variant of", "old variant of", "used in ", "abbr. for",
    "abbr. ", "cl:", "see ", "also written", "also pr.", "archaic ",
    "taiwan pr.", "erhua variant", "japanese variant", "classifier for",
    "measure word", "modal particle", "particle ", "interjection",
    "bound form", "one of the", "ancient ", "name of ", "short name for",
    "same as ", "lit. ", "fig. ", "idiom", "proverb", "slang",
)


def clean_en_gloss(raw_list: list[str], max_len: int = 12, is_single: bool = False) -> str | None:
    """Pick a crisp, natural English gloss from a list of CC-CEDICT definitions."""
    scored = []
    for idx, raw in enumerate(raw_list):
        if not raw:
            continue
        low_raw = raw.strip().lower()
        if any(low_raw.startswith(p) for p in NOISE_PREFIXES):
            continue
        # Remove parentheticals like (coll.), (bound form), (sth), etc.
        s = re.sub(r"\([^)]*\)", "", raw)
        s = re.sub(r"\[[^\]]*\]", "", s)
        # Split on semicolons and commas
        for sub_idx, part in enumerate(re.split(r"[;,/]+", s)):
            p = re.sub(r"\s+", " ", part).strip(" .:;,-'\"")
            if not p:
                continue
            low = p.lower()
            if any(low.startswith(np) for np in NOISE_PREFIXES):
                continue
            # Strip leading "to " / "a " / "an " / "the " for compact glyph labels
            if low.startswith("to ") and len(p) > 4:
                p = p[3:].strip()
            elif low.startswith("a ") and len(p) > 4:
                p = p[2:].strip()
            elif low.startswith("an ") and len(p) > 5:
                p = p[3:].strip()
            # Drop trailing " sth" or " sb"
            p = re.sub(r"\b(sth|sb)\b", "", p).strip()
            p = re.sub(r"\s+", " ", p).strip(" .:;,-")
            if not p or len(p) > max_len:
                continue
            if not ALLOWED_EN_RE.match(p):
                continue
            if is_single and len(p.split()) > 2:
                continue
            # Prefer earlier definitions, single words for single chars, concise length
            score = idx * 10 + sub_idx * 3 + (0 if " " not in p else 4) + len(p) * 0.2
            scored.append((score, p))
    if not scored:
        return None
    scored.sort(key=lambda x: x[0])
    return scored[0][1]


def get_pinyin_list(word: str) -> list[str]:
    res = pypinyin.pinyin(word, style=pypinyin.Style.TONE, heteronym=False)
    return [x[0] for x in res]


def load_cedict(path: str) -> dict[str, list[tuple[bool, list[str]]]]:
    """Parse CC-CEDICT into simplified -> [(is_proper_noun, [defs...]), ...]."""
    entries: dict[str, list[tuple[bool, list[str]]]] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line or line.startswith("#"):
                continue
            m = CEDICT_LINE_RE.match(line)
            if not m:
                continue
            _trad, simp, py, defs_raw = m.groups()
            if not IS_HAN(simp):
                continue
            is_proper = py[0].isupper()
            defs = [d.strip() for d in defs_raw.split("/") if d.strip()]
            entries.setdefault(simp, []).append((is_proper, defs))
    # Sort so lowercase (common word) entries come BEFORE capitalized surname/proper entries
    for k in entries:
        entries[k].sort(key=lambda x: (1 if x[0] else 0))
    return entries


def cedict_best_gloss(cedict_entries, headword: str, max_len: int, is_single: bool) -> str | None:
    items = cedict_entries.get(headword)
    if not items:
        return None
    # Try non-proper entries first
    for is_proper, defs in items:
        if is_proper:
            continue
        g = clean_en_gloss(defs, max_len=max_len, is_single=is_single)
        if g:
            return g
    # Fallback to proper entries if nothing else (e.g. country/city names)
    for is_proper, defs in items:
        if not is_proper:
            continue
        g = clean_en_gloss(defs, max_len=max_len, is_single=is_single)
        if g:
            return g
    return None


def main():
    lc_vocab = json.load(open(os.path.join(SRC_DIR, "lc_vocab.json"), encoding="utf-8"))
    cedict = load_cedict(os.path.join(SRC_DIR, "cedict_ts.u8"))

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

    chars = {}
    words = {}

    # --- Layer 1: Hand-curated core characters & everyday words ---
    for ch, (py, gloss) in CURATED_CHARS_EN.items():
        chars[ch] = {"pinyin": py, "gloss": gloss}

    for w, (py_list, gloss) in CURATED_WORDS_EN.items():
        if len(py_list) == len(w):
            words[w] = {"pinyin": py_list, "gloss": gloss}

    # --- Layer 2: All HSK 1-7 single characters via CC-CEDICT + lc_vocab ---
    all_target_chars = set(chars.keys())
    for w in words:
        all_target_chars.update(w)
    for ch, lvl in hsk_chars_by_lvl.items():
        if lvl <= 7:
            all_target_chars.add(ch)

    for ch in sorted(all_target_chars):
        if ch in chars:
            continue
        gloss = cedict_best_gloss(cedict, ch, max_len=11, is_single=True)
        if not gloss and ch in hsk_words:
            gloss = clean_en_gloss(hsk_words[ch].get("gloss_en") or [], max_len=11, is_single=True)
        chars[ch] = {
            "pinyin": get_pinyin_list(ch)[0],
            "gloss": gloss or "",
        }

    # --- Layer 3: Multi-character HSK 1-5 words (plus top HSK 6 2-4 char words) ---
    # Sort by HSK level ascending so core everyday words are prioritized cleanly
    hsk_multi = [
        item for item in hsk_words.values()
        if 2 <= len(item["word"]) <= 4 and item["level"] <= 5
    ]
    hsk_multi.sort(key=lambda x: (x["level"], x["word"]))

    for item in hsk_multi:
        w = item["word"]
        if w in words:
            continue
        if not all(c in chars for c in w):
            continue
        max_len = 7 * len(w) + 2
        gloss = cedict_best_gloss(cedict, w, max_len=max_len, is_single=False)
        if not gloss:
            gloss = clean_en_gloss(item.get("gloss_en") or [], max_len=max_len, is_single=False)
        if gloss:
            words[w] = {
                "pinyin": get_pinyin_list(w),
                "gloss": gloss,
            }

    # Verify all word characters exist in chars
    for w in list(words.keys()):
        if not all(c in chars for c in w):
            del words[w]

    out = {
        "meta": {
            "language": "en",
            "total_chars": len(chars),
            "chars_with_gloss": sum(1 for v in chars.values() if v["gloss"]),
            "chars_pinyin_only": sum(1 for v in chars.values() if not v["gloss"]),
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

    for max_lvl in [1, 2, 3, 4, 5, 6]:
        lvl_chars = {ch for ch, lvl in hsk_chars_by_lvl.items() if lvl <= max_lvl}
        with_g = sum(1 for ch in lvl_chars if chars.get(ch, {}).get("gloss"))
        print(f"HSK 1-{max_lvl} chars with English gloss: {with_g}/{len(lvl_chars)} ({100*with_g/len(lvl_chars):.1f}%)")

    samples = [
        "你好，我是学生，我很喜欢学习中文！",
        "今天天气很好，我们一起去图书馆看书吧。",
        "谢谢你的帮助，没关系，不客气。",
        "明天我用电脑听音乐，再去银行。",
        "世界那么大，我想去看看。",
    ]
    print("\n--- Sample sentence token preview ---")
    for s in samples:
        i = 0
        toks = []
        while i < len(s):
            matched = None
            for n in (5, 4, 3, 2):
                sub = s[i:i+n]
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
        print("   ->", " | ".join(f"{t[0]}({t[1]}={t[2]})" if t[1] else t[0] for t in toks))


if __name__ == "__main__":
    main()
