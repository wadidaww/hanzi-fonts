#!/usr/bin/env python3
"""
Build a clean, curated Simplified Chinese -> Pinyin + Indonesian dictionary
for HanziPinyinID Sans fonts.

Combines:
1. Hand-curated core characters, particles, HSK 1-3 gap fills, and everyday words
2. LearnChinese HSK 3.0 Indonesian dataset (vocab.json, vocab_id.json, chars.json)
3. Ayo Mandarin HSK 3.0 Indonesian dataset (levels 1-2)
4. Indonesian common words reverse mapping (fireindark707/indonesian-common-words)
5. Wikidict id-zh filtered to HSK 1-6 vocabulary + major countries/cities
6. pypinyin fallback for remaining HSK 1-6 & top common Simplified Chinese characters
"""

import json
import os
import re
import pypinyin

BASE_DIR = "/home/antigravity/chinese-pinyin-id-fonts"
SRC_DIR = os.path.join(BASE_DIR, "data_sources")
OUT_PATH = os.path.join(BASE_DIR, "dictionary.json")

IS_HAN = lambda s: bool(s) and all("\u4e00" <= c <= "\u9fff" for c in s)
ALLOWED_ID_RE = re.compile(r"^[A-Za-z][A-Za-z \-/'\.]{0,28}$")

# ---------------------------------------------------------------------------
# 1. Hand-curated core single characters (particles, pronouns, top HSK 1-3)
# ---------------------------------------------------------------------------
CURATED_CHARS = {
    # Core grammar & particles (concise glosses instead of verbose textbook notes)
    "的": ("de", "milik"),
    "了": ("le", "sudah"),
    "是": ("shì", "adalah"),
    "不": ("bù", "tidak"),
    "在": ("zài", "di"),
    "有": ("yǒu", "ada"),
    "和": ("hé", "dan"),
    "个": ("gè", "buah"),
    "吗": ("ma", "apakah"),
    "呢": ("ne", "bagaimana"),
    "吧": ("ba", "yuk/ya"),
    "啊": ("a", "ah"),
    "着": ("zhe", "sedang"),
    "过": ("guò", "pernah"),
    "得": ("de", "dapat"),
    "地": ("de", "dengan"),
    "把": ("bǎ", "pegang"),
    "被": ("bèi", "di-"),
    "给": ("gěi", "beri"),
    "从": ("cóng", "dari"),
    "到": ("dào", "sampai"),
    "向": ("xiàng", "menuju"),
    "往": ("wǎng", "ke arah"),
    "离": ("lí", "jarak"),
    "比": ("bǐ", "banding"),
    "跟": ("gēn", "dengan"),
    "对": ("duì", "benar"),
    "为": ("wèi", "untuk"),
    "就": ("jiù", "langsung"),
    "才": ("cái", "baru"),
    "都": ("dōu", "semua"),
    "也": ("yě", "juga"),
    "还": ("hái", "masih"),
    "再": ("zài", "lagi"),
    "又": ("yòu", "lagi"),
    "很": ("hěn", "sangat"),
    "太": ("tài", "terlalu"),
    "最": ("zuì", "paling"),
    "更": ("gèng", "lebih"),
    "真": ("zhēn", "sungguh"),
    "没": ("méi", "tidak ada"),
    "别": ("bié", "jangan"),
    "只": ("zhǐ", "hanya"),
    "每": ("měi", "setiap"),
    "各": ("gè", "masing"),
    "某": ("mǒu", "tertentu"),
    "第": ("dì", "ke-"),
    "本": ("běn", "jilid"),
    "张": ("zhāng", "lembar"),
    "条": ("tiáo", "helai"),
    "件": ("jiàn", "potong"),
    "双": ("shuāng", "pasang"),
    "位": ("wèi", "orang"),
    "名": ("míng", "nama"),
    "次": ("cì", "kali"),
    "遍": ("biàn", "kali"),
    "些": ("xiē", "beberapa"),
    "点": ("diǎn", "jam/titik"),
    "块": ("kuài", "potong"),
    "元": ("yuán", "yuan"),
    "角": ("jiǎo", "sudut"),
    "毛": ("máo", "bulu"),
    "斤": ("jīn", "kati"),
    "岁": ("suì", "tahun"),
    "号": ("hào", "nomor"),
    "种": ("zhǒng", "jenis"),
    "辆": ("liàng", "unit"),
    "套": ("tào", "set"),
    "杯": ("bēi", "gelas"),
    "瓶": ("píng", "botol"),
    "碗": ("wǎn", "mangkuk"),
    "只": ("zhī", "ekor"),
    # Pronouns & demonstratives
    "我": ("wǒ", "saya"),
    "你": ("nǐ", "kamu"),
    "您": ("nín", "Anda"),
    "他": ("tā", "dia(lk)"),
    "她": ("tā", "dia(pr)"),
    "它": ("tā", "itu"),
    "们": ("men", "jamak"),
    "这": ("zhè", "ini"),
    "那": ("nà", "itu"),
    "哪": ("nǎ", "mana"),
    "谁": ("shéi", "siapa"),
    "什": ("shén", "apa"),
    "么": ("me", "apa"),
    "几": ("jǐ", "berapa"),
    "多": ("duō", "banyak"),
    "少": ("shǎo", "sedikit"),
    # Numbers
    "零": ("líng", "nol"),
    "一": ("yī", "satu"),
    "二": ("èr", "dua"),
    "两": ("liǎng", "dua"),
    "三": ("sān", "tiga"),
    "四": ("sì", "empat"),
    "五": ("wǔ", "lima"),
    "六": ("liù", "enam"),
    "七": ("qī", "tujuh"),
    "八": ("bā", "delapan"),
    "九": ("jiǔ", "sembilan"),
    "十": ("shí", "sepuluh"),
    "百": ("bǎi", "ratus"),
    "千": ("qiān", "ribu"),
    "万": ("wàn", "puluh rb"),
    "亿": ("yì", "ratus jt"),
    "半": ("bàn", "setengah"),
    # Essential verbs & adjectives
    "爱": ("ài", "cinta"),
    "吃": ("chī", "makan"),
    "喝": ("hē", "minum"),
    "看": ("kàn", "lihat"),
    "听": ("tīng", "dengar"),
    "说": ("shuō", "bicara"),
    "讲": ("jiǎng", "cerita"),
    "读": ("dú", "baca"),
    "写": ("xiě", "tulis"),
    "学": ("xué", "belajar"),
    "教": ("jiāo", "ajar"),
    "做": ("zuò", "buat"),
    "去": ("qù", "pergi"),
    "来": ("lái", "datang"),
    "回": ("huí", "pulang"),
    "走": ("zǒu", "jalan"),
    "跑": ("pǎo", "lari"),
    "坐": ("zuò", "duduk"),
    "站": ("zhàn", "berdiri"),
    "住": ("zhù", "tinggal"),
    "睡": ("shuì", "tidur"),
    "买": ("mǎi", "beli"),
    "卖": ("mài", "jual"),
    "开": ("kāi", "buka"),
    "关": ("guān", "tutup"),
    "想": ("xiǎng", "pikir"),
    "要": ("yào", "mau"),
    "会": ("huì", "bisa"),
    "能": ("néng", "mampu"),
    "可": ("kě", "boleh"),
    "以": ("yǐ", "dengan"),
    "让": ("ràng", "biarkan"),
    "请": ("qǐng", "silakan"),
    "问": ("wèn", "tanya"),
    "叫": ("jiào", "panggil"),
    "找": ("zhǎo", "cari"),
    "用": ("yòng", "pakai"),
    "穿": ("chuān", "pakai"),
    "带": ("dài", "bawa"),
    "拿": ("ná", "ambil"),
    "放": ("fàng", "taruh"),
    "送": ("sòng", "kirim"),
    "帮": ("bāng", "bantu"),
    "等": ("děng", "tunggu"),
    "玩": ("wán", "main"),
    "笑": ("xiào", "tertawa"),
    "哭": ("kū", "menangis"),
    "唱": ("chàng", "nyanyi"),
    "跳": ("tiào", "lompat"),
    "飞": ("fēi", "terbang"),
    "洗": ("xǐ", "cuci"),
    "画": ("huà", "gambar"),
    "打": ("dǎ", "pukul"),
    "好": ("hǎo", "baik"),
    "坏": ("huài", "buruk"),
    "大": ("dà", "besar"),
    "小": ("xiǎo", "kecil"),
    "高": ("gāo", "tinggi"),
    "矮": ("ǎi", "pendek"),
    "长": ("cháng", "panjang"),
    "短": ("duǎn", "pendek"),
    "新": ("xīn", "baru"),
    "旧": ("jiù", "lama"),
    "老": ("lǎo", "tua"),
    "快": ("kuài", "cepat"),
    "慢": ("màn", "lambat"),
    "早": ("zǎo", "pagi"),
    "晚": ("wǎn", "malam"),
    "冷": ("lěng", "dingin"),
    "热": ("rè", "panas"),
    "忙": ("máng", "sibuk"),
    "累": ("lèi", "lelah"),
    "难": ("nán", "sulit"),
    "贵": ("guì", "mahal"),
    "远": ("yuǎn", "jauh"),
    "近": ("jìn", "dekat"),
    "红": ("hóng", "merah"),
    "白": ("bái", "putih"),
    "黑": ("hēi", "hitam"),
    "黄": ("huáng", "kuning"),
    "蓝": ("lán", "biru"),
    "绿": ("lǜ", "hijau"),
    # Time, nature, people, body, places
    "人": ("rén", "orang"),
    "男": ("nán", "pria"),
    "女": ("nǚ", "wanita"),
    "家": ("jiā", "rumah"),
    "国": ("guó", "negara"),
    "中": ("zhōng", "tengah"),
    "外": ("wài", "luar"),
    "内": ("nèi", "dalam"),
    "上": ("shàng", "atas"),
    "下": ("xià", "bawah"),
    "前": ("qián", "depan"),
    "后": ("hòu", "belakang"),
    "左": ("zuǒ", "kiri"),
    "右": ("yòu", "kanan"),
    "里": ("lǐ", "dalam"),
    "东": ("dōng", "timur"),
    "西": ("xī", "barat"),
    "南": ("nán", "selatan"),
    "北": ("běi", "utara"),
    "天": ("tiān", "hari"),
    "日": ("rì", "hari"),
    "月": ("yuè", "bulan"),
    "年": ("nián", "tahun"),
    "时": ("shí", "waktu"),
    "分": ("fēn", "menit"),
    "秒": ("miǎo", "detik"),
    "水": ("shuǐ", "air"),
    "火": ("huǒ", "api"),
    "风": ("fēng", "angin"),
    "雨": ("yǔ", "hujan"),
    "雪": ("xuě", "salju"),
    "云": ("yún", "awan"),
    "山": ("shān", "gunung"),
    "河": ("hé", "sungai"),
    "海": ("hǎi", "laut"),
    "花": ("huā", "bunga"),
    "草": ("cǎo", "rumput"),
    "树": ("shù", "pohon"),
    "木": ("mù", "kayu"),
    "金": ("jīn", "emas"),
    "土": ("tǔ", "tanah"),
    "石": ("shí", "batu"),
    "手": ("shǒu", "tangan"),
    "脚": ("jiǎo", "kaki"),
    "头": ("tóu", "kepala"),
    "脸": ("liǎn", "wajah"),
    "口": ("kǒu", "mulut"),
    "嘴": ("zuǐ", "mulut"),
    "眼": ("yǎn", "mata"),
    "耳": ("ěr", "telinga"),
    "鼻": ("bí", "hidung"),
    "心": ("xīn", "hati"),
    "书": ("shū", "buku"),
    "字": ("zì", "huruf"),
    "笔": ("bǐ", "pena"),
    "纸": ("zhǐ", "kertas"),
    "钱": ("qián", "uang"),
    "车": ("chē", "mobil"),
    "船": ("chuán", "kapal"),
    "路": ("lù", "jalan"),
    "门": ("mén", "pintu"),
    "窗": ("chuāng", "jendela"),
    "床": ("chuáng", "kasur"),
    "饭": ("fàn", "nasi"),
    "菜": ("cài", "sayur"),
    "肉": ("ròu", "daging"),
    "鱼": ("yú", "ikan"),
    "鸡": ("jī", "ayam"),
    "蛋": ("dàn", "telur"),
    "奶": ("nǎi", "susu"),
    "茶": ("chá", "teh"),
    "酒": ("jiǔ", "arak"),
    "糖": ("táng", "gula"),
    "盐": ("yán", "garam"),
    "猫": ("māo", "kucing"),
    "狗": ("gǒu", "anjing"),
    "鸟": ("niǎo", "burung"),
    "马": ("mǎ", "kuda"),
    "牛": ("niú", "sapi"),
    "羊": ("yáng", "domba"),
    "猪": ("zhū", "babi"),
    "龙": ("lóng", "naga"),
    "虎": ("hǔ", "harimau"),
    "电": ("diàn", "listrik"),
    "脑": ("nǎo", "otak"),
    "网": ("wǎng", "jaringan"),
    "话": ("huà", "ucapan"),
    "歌": ("gē", "lagu"),
    "音": ("yīn", "suara"),
    "影": ("yǐng", "bayangan"),
    "光": ("guāng", "cahaya"),
    "声": ("shēng", "suara"),
    "力": ("lì", "tenaga"),
    "气": ("qì", "udara"),
    "生": ("shēng", "hidup"),
    "死": ("sǐ", "mati"),
    "病": ("bìng", "sakit"),
    "药": ("yào", "obat"),
    "梦": ("mèng", "mimpi"),
    "事": ("shì", "urusan"),
    "物": ("wù", "benda"),
    "件": ("jiàn", "buah"),
    "子": ("zi", "anak"),
    "爸": ("bà", "ayah"),
    "妈": ("mā", "ibu"),
    "哥": ("gē", "kakak lk"),
    "姐": ("jiě", "kakak pr"),
    "弟": ("dì", "adik lk"),
    "妹": ("mèi", "adik pr"),
    "儿": ("ér", "anak"),
    "工": ("gōng", "kerja"),
    "作": ("zuò", "buat"),
    "汉": ("hàn", "Han"),
    "语": ("yǔ", "bahasa"),
    "印": ("yìn", "cetak"),
    "尼": ("ní", "ni"),
    "雅": ("yǎ", "anggun"),
    "加": ("jiā", "tambah"),
    "达": ("dá", "capai"),
    # All 196 HSK 1-3 characters that were missing from base sources
    "丈": ("zhàng", "suami"),
    "且": ("qiě", "dan lagi"),
    "世": ("shì", "dunia"),
    "业": ("yè", "usaha"),
    "乎": ("hū", "hampir"),
    "乐": ("lè", "gembira"),
    "介": ("jiè", "perantara"),
    "休": ("xiū", "istirahat"),
    "体": ("tǐ", "tubuh"),
    "便": ("biàn", "mudah"),
    "候": ("hòu", "tunggu"),
    "健": ("jiàn", "sehat"),
    "公": ("gōng", "umum"),
    "共": ("gòng", "bersama"),
    "兴": ("xìng", "senang"),
    "其": ("qí", "itu"),
    "冒": ("mào", "keluar"),
    "决": ("jué", "putuskan"),
    "净": ("jìng", "bersih"),
    "准": ("zhǔn", "tepat"),
    "凌": ("líng", "dini"),
    "初": ("chū", "awal"),
    "化": ("huà", "ubah"),
    "医": ("yī", "medis"),
    "单": ("dān", "tunggal"),
    "卫": ("wèi", "jaga"),
    "历": ("lì", "sejarah"),
    "友": ("yǒu", "teman"),
    "叔": ("shū", "paman"),
    "史": ("shǐ", "sejarah"),
    "合": ("hé", "gabung"),
    "告": ("gào", "beritahu"),
    "咖": ("kā", "kopi"),
    "商": ("shāng", "dagang"),
    "啡": ("fēi", "kopi"),
    "啤": ("pí", "bir"),
    "喜": ("xǐ", "suka"),
    "因": ("yīn", "sebab"),
    "图": ("tú", "gambar"),
    "坚": ("jiān", "keras"),
    "城": ("chéng", "kota"),
    "境": ("jìng", "batas"),
    "士": ("shì", "sarjana"),
    "处": ("chù", "tempat"),
    "备": ("bèi", "siap"),
    "夫": ("fū", "suami"),
    "奇": ("qí", "aneh"),
    "如": ("rú", "seperti"),
    "妻": ("qī", "istri"),
    "始": ("shǐ", "mulai"),
    "姨": ("yí", "bibi"),
    "婚": ("hūn", "nikah"),
    "孩": ("hái", "anak"),
    "安": ("ān", "aman"),
    "定": ("dìng", "pasti"),
    "宜": ("yí", "cocok"),
    "客": ("kè", "tamu"),
    "害": ("hài", "bahaya"),
    "容": ("róng", "muat"),
    "宾": ("bīn", "tamu"),
    "居": ("jū", "tinggal"),
    "屋": ("wū", "rumah"),
    "展": ("zhǎn", "pamer"),
    "己": ("jǐ", "sendiri"),
    "已": ("yǐ", "sudah"),
    "师": ("shī", "guru"),
    "希": ("xī", "harap"),
    "应": ("yīng", "harus"),
    "康": ("kāng", "sehat"),
    "必": ("bì", "wajib"),
    "怎": ("zěn", "bagaimana"),
    "思": ("sī", "pikir"),
    "怪": ("guài", "aneh"),
    "息": ("xī", "napas"),
    "情": ("qíng", "perasaan"),
    "惯": ("guàn", "biasa"),
    "意": ("yì", "maksud"),
    "感": ("gǎn", "rasa"),
    "戏": ("xì", "drama"),
    "房": ("fáng", "kamar"),
    "所": ("suǒ", "tempat"),
    "护": ("hù", "lindung"),
    "报": ("bào", "lapor"),
    "担": ("dān", "pikul"),
    "拍": ("pāi", "tepuk"),
    "择": ("zé", "pilih"),
    "持": ("chí", "pegang"),
    "据": ("jù", "dasar"),
    "故": ("gù", "lama"),
    "文": ("wén", "tulisan"),
    "料": ("liào", "bahan"),
    "方": ("fāng", "arah"),
    "旁": ("páng", "samping"),
    "明": ("míng", "terang"),
    "易": ("yì", "mudah"),
    "星": ("xīng", "bintang"),
    "昨": ("zuó", "kemarin"),
    "朋": ("péng", "teman"),
    "服": ("fú", "baju"),
    "望": ("wàng", "harap"),
    "期": ("qī", "masa"),
    "末": ("mò", "akhir"),
    "朵": ("duǒ", "kuntum"),
    "机": ("jī", "mesin"),
    "束": ("shù", "ikat"),
    "果": ("guǒ", "buah"),
    "校": ("xiào", "sekolah"),
    "样": ("yàng", "macam"),
    "桌": ("zhuō", "meja"),
    "梯": ("tī", "tangga"),
    "检": ("jiǎn", "periksa"),
    "楚": ("chǔ", "jelas"),
    "概": ("gài", "kira"),
    "欢": ("huān", "senang"),
    "步": ("bù", "langkah"),
    "法": ("fǎ", "hukum"),
    "泳": ("yǒng", "renang"),
    "活": ("huó", "hidup"),
    "清": ("qīng", "jernih"),
    "漂": ("piào", "apung"),
    "演": ("yǎn", "tampil"),
    "澡": ("zǎo", "mandi"),
    "激": ("jī", "gugah"),
    "炼": ("liàn", "latih"),
    "然": ("rán", "demikian"),
    "熊": ("xióng", "beruang"),
    "爷": ("yé", "kakek"),
    "特": ("tè", "khusus"),
    "环": ("huán", "cincin"),
    "理": ("lǐ", "akal"),
    "盘": ("pán", "piring"),
    "直": ("zhí", "lurus"),
    "睛": ("jīng", "mata"),
    "知": ("zhī", "tahu"),
    "矿": ("kuàng", "tambang"),
    "空": ("kōng", "kosong"),
    "突": ("tū", "tiba-tiba"),
    "答": ("dá", "jawab"),
    "筷": ("kuài", "sumpit"),
    "简": ("jiǎn", "ringkas"),
    "箱": ("xiāng", "kotak"),
    "篮": ("lán", "keranjang"),
    "糕": ("gāo", "kue"),
    "系": ("xì", "hubung"),
    "终": ("zhōng", "akhir"),
    "绍": ("shào", "kenal"),
    "经": ("jīng", "lewat"),
    "结": ("jié", "ikat"),
    "绩": ("jì", "hasil"),
    "羽": ("yǔ", "bulu"),
    "者": ("zhě", "pelaku"),
    "而": ("ér", "namun"),
    "聪": ("cōng", "cerdas"),
    "舒": ("shū", "nyaman"),
    "舞": ("wǔ", "tari"),
    "色": ("sè", "warna"),
    "苹": ("píng", "apel"),
    "蕉": ("jiāo", "pisang"),
    "虽": ("suī", "walau"),
    "衣": ("yī", "baju"),
    "衫": ("shān", "kemeja"),
    "衬": ("chèn", "lapis"),
    "裤": ("kù", "celana"),
    "视": ("shì", "lihat"),
    "觉": ("jué", "rasa"),
    "解": ("jiě", "urai"),
    "认": ("rèn", "kenal"),
    "议": ("yì", "bahas"),
    "识": ("shí", "tahu"),
    "诉": ("sù", "beritahu"),
    "调": ("diào", "atur"),
    "谢": ("xiè", "terima"),
    "赛": ("sài", "lomba"),
    "超": ("chāo", "super"),
    "趣": ("qù", "seru"),
    "足": ("zú", "kaki"),
    "身": ("shēn", "badan"),
    "较": ("jiào", "lebih"),
    "迎": ("yíng", "sambut"),
    "运": ("yùn", "gerak"),
    "迟": ("chí", "telat"),
    "遇": ("yù", "temu"),
    "邮": ("yóu", "pos"),
    "邻": ("lín", "tetangga"),
    "银": ("yín", "perak"),
    "锻": ("duàn", "tempa"),
    "阿": ("ā", "kak/bi"),
    "附": ("fù", "dekat"),
    "除": ("chú", "kecuali"),
    "需": ("xū", "perlu"),
    "静": ("jìng", "tenang"),
    "须": ("xū", "harus"),
    "顾": ("gù", "jaga"),
    "颜": ("yán", "warna"),
    "馆": ("guǎn", "gedung"),
    "鲜": ("xiān", "segar"),
    "冬": ("dōng", "dingin"),
    "努": ("nǔ", "giat"),
    "泉": ("quán", "mata air"),
}

# ---------------------------------------------------------------------------
# 2. Hand-curated core multi-character words (natural Indonesian + exact pinyin)
# ---------------------------------------------------------------------------
CURATED_WORDS = {
    # Greetings & politeness
    "你好": (["nǐ", "hǎo"], "halo"),
    "您好": (["nín", "hǎo"], "halo (sopan)"),
    "大家好": (["dà", "jiā", "hǎo"], "halo semua"),
    "早上好": (["zǎo", "shang", "hǎo"], "selamat pagi"),
    "下午好": (["xià", "wǔ", "hǎo"], "selamat sore"),
    "晚上好": (["wǎn", "shang", "hǎo"], "selamat malam"),
    "晚安": (["wǎn", "ān"], "selamat tidur"),
    "再见": (["zài", "jiàn"], "sampai jumpa"),
    "拜拜": (["bài", "bài"], "dadah"),
    "谢谢": (["xiè", "xie"], "terima kasih"),
    "非常感谢": (["fēi", "cháng", "gǎn", "xiè"], "terima kasih banyak"),
    "不客气": (["bú", "kè", "qi"], "sama-sama"),
    "不用谢": (["bú", "yòng", "xiè"], "sama-sama"),
    "对不起": (["duì", "bu", "qǐ"], "maaf"),
    "不好意思": (["bù", "hǎo", "yì", "si"], "permisi / maaf"),
    "没关系": (["méi", "guān", "xi"], "tidak apa-apa"),
    "请问": (["qǐng", "wèn"], "permisi tanya"),
    "欢迎": (["huān", "yíng"], "selamat datang"),
    "加油": (["jiā", "yóu"], "semangat"),
    "恭喜": (["gōng", "xǐ"], "selamat"),
    "生日快乐": (["shēng", "rì", "kuài", "lè"], "selamat ulang tahun"),
    "新年快乐": (["xīn", "nián", "kuài", "lè"], "selamat tahun baru"),
    # Countries, places, languages
    "中国": (["zhōng", "guó"], "Tiongkok"),
    "印尼": (["yìn", "ní"], "Indonesia"),
    "印度尼西亚": (["yìn", "dù", "ní", "xī", "yà"], "Indonesia"),
    "雅加达": (["yǎ", "jiā", "dá"], "Jakarta"),
    "巴厘岛": (["bā", "lí", "dǎo"], "Bali"),
    "北京": (["běi", "jīng"], "Beijing"),
    "上海": (["shàng", "hǎi"], "Shanghai"),
    "香港": (["xiāng", "gǎng"], "Hong Kong"),
    "台湾": (["tái", "wān"], "Taiwan"),
    "新加坡": (["xīn", "jiā", "pō"], "Singapura"),
    "马来西亚": (["mǎ", "lái", "xī", "yà"], "Malaysia"),
    "日本": (["rì", "běn"], "Jepang"),
    "韩国": (["hán", "guó"], "Korea"),
    "美国": (["měi", "guó"], "Amerika"),
    "英国": (["yīng", "guó"], "Inggris"),
    "法国": (["fǎ", "guó"], "Prancis"),
    "德国": (["dé", "guó"], "Jerman"),
    "中文": (["zhōng", "wén"], "bhs Mandarin"),
    "汉语": (["hàn", "yǔ"], "bhs Mandarin"),
    "汉字": (["hàn", "zì"], "aksara Han"),
    "拼音": (["pīn", "yīn"], "pinyin"),
    "印尼语": (["yìn", "ní", "yǔ"], "bhs Indonesia"),
    "英语": (["yīng", "yǔ"], "bhs Inggris"),
    "外语": (["wài", "yǔ"], "bahasa asing"),
    # Pronouns & questions
    "我们": (["wǒ", "men"], "kami / kita"),
    "你们": (["nǐ", "men"], "kalian"),
    "他们": (["tā", "men"], "mereka"),
    "她们": (["tā", "men"], "mereka (pr)"),
    "大家": (["dà", "jiā"], "semua orang"),
    "自己": (["zì", "jǐ"], "diri sendiri"),
    "什么": (["shén", "me"], "apa"),
    "怎么": (["zěn", "me"], "bagaimana"),
    "怎么样": (["zěn", "me", "yàng"], "bagaimana"),
    "为什么": (["wèi", "shén", "me"], "mengapa"),
    "哪里": (["nǎ", "lǐ"], "di mana"),
    "这里": (["zhè", "lǐ"], "di sini"),
    "那里": (["nà", "lǐ"], "di sana"),
    "多少": (["duō", "shao"], "berapa"),
    "什么时候": (["shén", "me", "shí", "hou"], "kapan"),
    # Time
    "今天": (["jīn", "tiān"], "hari ini"),
    "明天": (["míng", "tiān"], "besok"),
    "昨天": (["zuó", "tiān"], "kemarin"),
    "每天": (["měi", "tiān"], "setiap hari"),
    "现在": (["xiàn", "zài"], "sekarang"),
    "以前": (["yǐ", "qián"], "dulu"),
    "以后": (["yǐ", "hòu"], "nanti"),
    "早上": (["zǎo", "shang"], "pagi"),
    "上午": (["shàng", "wǔ"], "pagi-siang"),
    "中午": (["zhōng", "wǔ"], "siang"),
    "下午": (["xià", "wǔ"], "sore"),
    "晚上": (["wǎn", "shang"], "malam"),
    "时候": (["shí", "hou"], "saat"),
    "时间": (["shí", "jiān"], "waktu"),
    "小时": (["xiǎo", "shí"], "jam"),
    "分钟": (["fēn", "zhōng"], "menit"),
    "星期": (["xīng", "qī"], "minggu"),
    "周末": (["zhōu", "mò"], "akhir pekan"),
    "今年": (["jīn", "nián"], "tahun ini"),
    "明年": (["míng", "nián"], "tahun depan"),
    "去年": (["qù", "nián"], "tahun lalu"),
    "马上": (["mǎ", "shàng"], "segera"),
    "经常": (["jīng", "cháng"], "sering"),
    "总是": (["zǒng", "shì"], "selalu"),
    # People & family
    "爸爸": (["bà", "ba"], "ayah"),
    "妈妈": (["mā", "ma"], "ibu"),
    "父母": (["fù", "mǔ"], "orang tua"),
    "哥哥": (["gē", "ge"], "kakak (lk)"),
    "姐姐": (["jiě", "jie"], "kakak (pr)"),
    "弟弟": (["dì", "di"], "adik (lk)"),
    "妹妹": (["mèi", "mei"], "adik (pr)"),
    "爷爷": (["yé", "ye"], "kakek"),
    "奶奶": (["nǎi", "nai"], "nenek"),
    "儿子": (["ér", "zi"], "putra"),
    "女儿": (["nǚ", "ér"], "putri"),
    "孩子": (["hái", "zi"], "anak"),
    "家人": (["jiā", "rén"], "keluarga"),
    "家庭": (["jiā", "tíng"], "keluarga"),
    "丈夫": (["zhàng", "fu"], "suami"),
    "妻子": (["qī", "zi"], "istri"),
    "朋友": (["péng", "you"], "teman"),
    "同学": (["tóng", "xué"], "teman sekolah"),
    "同事": (["tóng", "shì"], "rekan kerja"),
    "老师": (["lǎo", "shī"], "guru"),
    "学生": (["xué", "shēng"], "pelajar"),
    "医生": (["yī", "shēng"], "dokter"),
    "护士": (["hù", "shi"], "perawat"),
    "先生": (["xiān", "sheng"], "tuan / pak"),
    "小姐": (["xiǎo", "jie"], "nona"),
    "女士": (["nǚ", "shì"], "nyonya / ibu"),
    "老板": (["lǎo", "bǎn"], "bos"),
    "客人": (["kè", "rén"], "tamu"),
    # Daily life, tech, places, food
    "电脑": (["diàn", "nǎo"], "komputer"),
    "手机": (["shǒu", "jī"], "ponsel"),
    "电话": (["diàn", "huà"], "telepon"),
    "电视": (["diàn", "shì"], "televisi"),
    "电影": (["diàn", "yǐng"], "film"),
    "音乐": (["yīn", "yuè"], "musik"),
    "银行": (["yín", "háng"], "bank"),
    "学校": (["xué", "xiào"], "sekolah"),
    "大学": (["dà", "xué"], "universitas"),
    "教室": (["jiào", "shì"], "ruang kelas"),
    "医院": (["yī", "yuàn"], "rumah sakit"),
    "饭店": (["fàn", "diàn"], "restoran"),
    "餐厅": (["cān", "tīng"], "restoran"),
    "商店": (["shāng", "diàn"], "toko"),
    "超市": (["chāo", "shì"], "supermarket"),
    "机场": (["jī", "chǎng"], "bandara"),
    "火车站": (["huǒ", "chē", "zhàn"], "stasiun kereta"),
    "图书馆": (["tú", "shū", "guǎn"], "perpustakaan"),
    "办公室": (["bàn", "gōng", "shì"], "kantor"),
    "公司": (["gōng", "sī"], "perusahaan"),
    "房间": (["fáng", "jiān"], "kamar"),
    "酒店": (["jiǔ", "diàn"], "hotel"),
    "公园": (["gōng", "yuán"], "taman"),
    "咖啡": (["kā", "fēi"], "kopi"),
    "牛奶": (["niú", "nǎi"], "susu"),
    "苹果": (["píng", "guǒ"], "apel"),
    "香蕉": (["xiāng", "jiāo"], "pisang"),
    "水果": (["shuǐ", "guǒ"], "buah-buahan"),
    "米饭": (["mǐ", "fàn"], "nasi"),
    "面条": (["miàn", "tiáo"], "mi"),
    "面包": (["miàn", "bāo"], "roti"),
    "鸡蛋": (["jī", "dàn"], "telur ayam"),
    "早饭": (["zǎo", "fàn"], "sarapan"),
    "午饭": (["wǔ", "fàn"], "makan siang"),
    "晚饭": (["wǎn", "fàn"], "makan malam"),
    "衣服": (["yī", "fu"], "pakaian"),
    "鞋子": (["xié", "zi"], "sepatu"),
    "桌子": (["zhuō", "zi"], "meja"),
    "椅子": (["yǐ", "zi"], "kursi"),
    "杯子": (["bēi", "zi"], "gelas"),
    "飞机": (["fēi", "jī"], "pesawat"),
    "火车": (["huǒ", "chē"], "kereta api"),
    "汽车": (["qì", "chē"], "mobil"),
    "出租车": (["chū", "zū", "chē"], "taksi"),
    "公共汽车": (["gōng", "gòng", "qì", "chē"], "bus kota"),
    "自行车": (["zì", "xíng", "chē"], "sepeda"),
    "天气": (["tiān", "qì"], "cuaca"),
    "东西": (["dōng", "xi"], "barang"),
    "问题": (["wèn", "tí"], "masalah"),
    "意思": (["yì", "si"], "arti"),
    "名字": (["míng", "zi"], "nama"),
    "事情": (["shì", "qing"], "urusan"),
    "工作": (["gōng", "zuò"], "kerja"),
    "生活": (["shēng", "huó"], "kehidupan"),
    "世界": (["shì", "jiè"], "dunia"),
    "文化": (["wén", "huà"], "budaya"),
    "历史": (["lì", "shǐ"], "sejarah"),
    "经济": (["jīng", "jì"], "ekonomi"),
    "社会": (["shè", "huì"], "masyarakat"),
    "科学": (["kē", "xué"], "sains"),
    "技术": (["jì", "shù"], "teknologi"),
    "网络": (["wǎng", "luò"], "internet"),
    "字体": (["zì", "tǐ"], "font / huruf"),
    "翻译": (["fān", "yì"], "terjemahan"),
    # High-frequency verbs, adjectives, conjunctions
    "学习": (["xué", "xí"], "belajar"),
    "喜欢": (["xǐ", "huan"], "suka"),
    "高兴": (["gāo", "xìng"], "senang"),
    "开心": (["kāi", "xīn"], "bahagia"),
    "快乐": (["kuài", "lè"], "bahagia"),
    "漂亮": (["piào", "liang"], "cantik"),
    "美丽": (["měi", "lì"], "indah"),
    "好吃": (["hǎo", "chī"], "enak"),
    "好喝": (["hǎo", "hē"], "enak diminum"),
    "好看": (["hǎo", "kàn"], "bagus"),
    "好玩": (["hǎo", "wán"], "seru"),
    "知道": (["zhī", "dào"], "tahu"),
    "不知道": (["bù", "zhī", "dào"], "tidak tahu"),
    "认识": (["rèn", "shi"], "kenal"),
    "觉得": (["jué", "de"], "merasa"),
    "认为": (["rèn", "wéi"], "berpendapat"),
    "以为": (["yǐ", "wéi"], "mengira"),
    "希望": (["xī", "wàng"], "berharap"),
    "需要": (["xū", "yào"], "perlu"),
    "应该": (["yīng", "gāi"], "seharusnya"),
    "可以": (["kě", "yǐ"], "boleh / bisa"),
    "可能": (["kě", "néng"], "mungkin"),
    "必须": (["bì", "xū"], "harus"),
    "一定": (["yí", "dìng"], "pasti"),
    "准备": (["zhǔn", "bèi"], "bersiap"),
    "开始": (["kāi", "shǐ"], "mulai"),
    "结束": (["jié", "shù"], "selesai"),
    "完成": (["wán", "chéng"], "selesai"),
    "帮助": (["bāng", "zhù"], "membantu"),
    "休息": (["xiū", "xi"], "istirahat"),
    "睡觉": (["shuì", "jiào"], "tidur"),
    "起床": (["qǐ", "chuáng"], "bangun tidur"),
    "吃饭": (["chī", "fàn"], "makan"),
    "做饭": (["zuò", "fàn"], "memasak"),
    "喝酒": (["hē", "jiǔ"], "minum arak"),
    "喝茶": (["hē", "chá"], "minum teh"),
    "看书": (["kàn", "shū"], "membaca buku"),
    "唱歌": (["chàng", "gē"], "bernyanyi"),
    "跳舞": (["tiào", "wǔ"], "menari"),
    "游泳": (["yóu", "yǒng"], "berenang"),
    "跑步": (["pǎo", "bù"], "berlari"),
    "运动": (["yùn", "dòng"], "olahraga"),
    "旅游": (["lǚ", "yóu"], "wisata"),
    "购物": (["gòu", "wù"], "belanja"),
    "说话": (["shuō", "huà"], "berbicara"),
    "告诉": (["gào", "su"], "memberitahu"),
    "回答": (["huí", "dá"], "menjawab"),
    "介绍": (["jiè", "shào"], "kenalkan"),
    "了解": (["liǎo", "jiě"], "memahami"),
    "明白": (["míng", "bai"], "mengerti"),
    "忘记": (["wàng", "jì"], "lupa"),
    "记得": (["jì", "de"], "ingat"),
    "相信": (["xiāng", "xìn"], "percaya"),
    "担心": (["dān", "xīn"], "khawatir"),
    "小心": (["xiǎo", "xīn"], "hati-hati"),
    "注意": (["zhù", "yì"], "perhatikan"),
    "决定": (["jué", "dìng"], "memutuskan"),
    "选择": (["xuǎn", "zé"], "memilih"),
    "参加": (["cān", "jiā"], "mengikuti"),
    "使用": (["shǐ", "yòng"], "menggunakan"),
    "非常": (["fēi", "cháng"], "sangat"),
    "特别": (["tè", "bié"], "khusus"),
    "比较": (["bǐ", "jiào"], "cukup"),
    "一点": (["yì", "diǎn"], "sedikit"),
    "一起": (["yì", "qǐ"], "bersama"),
    "一样": (["yí", "yàng"], "sama"),
    "一般": (["yì", "bān"], "biasa"),
    "重要": (["zhòng", "yào"], "penting"),
    "方便": (["fāng", "biàn"], "praktis"),
    "便宜": (["pián", "yi"], "murah"),
    "简单": (["jiǎn", "dān"], "sederhana"),
    "容易": (["róng", "yì"], "mudah"),
    "困难": (["kùn", "nan"], "sulit"),
    "清楚": (["qīng", "chu"], "jelas"),
    "认真": (["rèn", "zhēn"], "serius"),
    "努力": (["nǔ", "lì"], "giat"),
    "健康": (["jiàn", "kāng"], "sehat"),
    "安全": (["ān", "quán"], "aman"),
    "干净": (["gān", "jìng"], "bersih"),
    "安静": (["ān", "jìng"], "tenang"),
    "热闹": (["rè", "nao"], "ramai"),
    "聪明": (["cōng", "ming"], "pintar"),
    "舒服": (["shū", "fu"], "nyaman"),
    "因为": (["yīn", "wèi"], "karena"),
    "所以": (["suǒ", "yǐ"], "jadi"),
    "但是": (["dàn", "shì"], "tetapi"),
    "可是": (["kě", "shì"], "tetapi"),
    "不过": (["bú", "guò"], "namun"),
    "如果": (["rú", "guǒ"], "jika"),
    "虽然": (["suī", "rán"], "meskipun"),
    "而且": (["ér", "qiě"], "dan juga"),
    "或者": (["huò", "zhě"], "atau"),
    "还是": (["hái", "shì"], "atau / masih"),
    "然后": (["rán", "hòu"], "lalu"),
    "其实": (["qí", "shí"], "sebenarnya"),
    "当然": (["dāng", "rán"], "tentu saja"),
    "已经": (["yǐ", "jīng"], "sudah"),
    "正在": (["zhèng", "zài"], "sedang"),
    "没有": (["méi", "yǒu"], "tidak ada"),
    "不是": (["bú", "shì"], "bukan"),
    "不要": (["bú", "yào"], "jangan"),
    "不能": (["bù", "néng"], "tidak bisa"),
    "不会": (["bú", "huì"], "tidak akan"),
    "不错": (["bú", "cuò"], "bagus"),
    "一样": (["yí", "yàng"], "sama"),
    "不同": (["bù", "tóng"], "berbeda"),
    "真的": (["zhēn", "de"], "sungguh"),
    "很多": (["hěn", "duō"], "banyak"),
    "很好": (["hěn", "hǎo"], "sangat baik"),
}


def clean_gloss(raw: str, max_len: int = 12, is_single: bool = False) -> str | None:
    """Extract a clean, concise Indonesian gloss suitable for rendering under glyphs."""
    if not raw:
        return None
    s = raw.strip()
    # Remove parenthetical notes first
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"\[[^\]]*\]", "", s)
    # Split on semicolons / commas / slashes and pick best short candidate
    parts = [p.strip(" .:;,-/") for p in re.split(r"[;,/|]+", s) if p.strip()]
    bad_prefixes = (
        "partikel", "kata penggolong", "kata bantu", "penghubung", "penanda",
        "akhiran", "awalan", "digunakan", "dipakai", "mis.", "lihat ", "nama ",
        "singkatan", "varian", "bentuk ", "dalam ", "sebuah ",
    )
    candidates = []
    for p in parts:
        # Remove leading 'untuk ' / 'yang ' / 'secara ' if verbose
        p_clean = re.sub(r"\s+", " ", p).strip()
        if not p_clean:
            continue
        low = p_clean.lower()
        if any(low.startswith(bp) for bp in bad_prefixes):
            continue
        if not ALLOWED_ID_RE.match(p_clean):
            continue
        if is_single and len(p_clean.split()) > 2:
            continue
        if len(p_clean) <= max_len:
            candidates.append(p_clean)
    if candidates:
        # Prefer first clean candidate; for single chars, prefer single-word if short
        if is_single:
            one_word = [c for c in candidates if " " not in c and len(c) <= 10]
            if one_word:
                return one_word[0].lower()
        return candidates[0]
    return None


def get_pinyin_list(word: str) -> list[str]:
    """Return per-character pinyin with tone marks using pypinyin."""
    res = pypinyin.pinyin(word, style=pypinyin.Style.TONE, heteronym=False)
    return [x[0] for x in res]


def main():
    lc_vocab = json.load(open(os.path.join(SRC_DIR, "lc_vocab.json"), encoding="utf-8"))
    lc_vid = json.load(open(os.path.join(SRC_DIR, "lc_vocab_id.json"), encoding="utf-8"))
    lc_chars = json.load(open(os.path.join(SRC_DIR, "lc_chars.json"), encoding="utf-8"))
    ayo = json.load(open(os.path.join(SRC_DIR, "ayoMandarin.json"), encoding="utf-8"))["words"]
    id_common = json.load(open(os.path.join(SRC_DIR, "id_common.json"), encoding="utf-8"))

    # Build HSK lookup table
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

    chars = {}  # ch -> {"pinyin": str, "id": str, "src": str}
    words = {}  # w -> {"pinyin": [str], "id": str, "src": str}

    # --- Layer 1: Curated overrides (highest priority) ---
    for ch, (py, gloss) in CURATED_CHARS.items():
        chars[ch] = {"pinyin": py, "id": gloss, "src": "curated"}

    for w, (py_list, gloss) in CURATED_WORDS.items():
        if len(py_list) == len(w):
            words[w] = {"pinyin": py_list, "id": gloss, "src": "curated"}

    # --- Layer 2: LearnChinese HSK 3.0 Indonesian (human curated) ---
    id_by_vid = {int(k): v for k, v in lc_vid.items()}
    for item in lc_vocab:
        w = item["word"]
        if not IS_HAN(w) or item["id"] not in id_by_vid:
            continue
        arti = id_by_vid[item["id"]].get("arti", "")
        if len(w) == 1:
            if w not in chars:
                g = clean_gloss(arti, max_len=11, is_single=True)
                if g:
                    chars[w] = {"pinyin": item["pinyin"].split("/")[0].strip(), "id": g, "src": "lc_vocab_id"}
        elif 2 <= len(w) <= 4:
            if w not in words:
                g = clean_gloss(arti, max_len=7 * len(w) + 2, is_single=False)
                if g:
                    words[w] = {"pinyin": get_pinyin_list(w), "id": g, "src": "lc_vocab_id"}

    for ch, info in lc_chars.items():
        if IS_HAN(ch) and len(ch) == 1 and ch not in chars:
            g = clean_gloss(info.get("arti", ""), max_len=11, is_single=True)
            if g:
                chars[ch] = {"pinyin": info["pinyin"].split("/")[0].strip(), "id": g, "src": "lc_chars"}

    # --- Layer 3: Ayo Mandarin HSK 3.0 Indonesian ---
    for item in ayo:
        w = item["word"]
        if not IS_HAN(w):
            continue
        arti = item.get("indonesian", "")
        if len(w) == 1:
            if w not in chars:
                g = clean_gloss(arti, max_len=11, is_single=True)
                if g:
                    chars[w] = {"pinyin": get_pinyin_list(w)[0], "id": g, "src": "ayoMandarin"}
        elif 2 <= len(w) <= 4:
            if w not in words:
                g = clean_gloss(arti, max_len=7 * len(w) + 2, is_single=False)
                if g:
                    words[w] = {"pinyin": get_pinyin_list(w), "id": g, "src": "ayoMandarin"}

    # --- Layer 4: Reverse mapping of 3,037 common Indonesian words ---
    # Sorted by rank (most frequent Indonesian words first!)
    SLANG_BLOCK = {
        "yak", "gini", "gitu", "gede", "enaknya", "ahok", "nya", "nih", "sih",
        "dong", "kok", "lho", "kan", "banget", "bgt", "gak", "nggak", "aja",
        "doang", "tau", "udah", "lagi", "biar", "kayak", "bikin", "cuma",
    }
    ranked_common = sorted(id_common.items(), key=lambda kv: kv[1].get("rank", 99999))
    for id_word, info in ranked_common:
        id_clean = id_word.strip().lower()
        if not ALLOWED_ID_RE.match(id_clean) or len(id_clean) > 16:
            continue
        if id_clean in SLANG_BLOCK or id_clean.endswith("nya"):
            continue
        meaning = info.get("meaning", "")
        for part in re.split(r"[；;，,、/\s（）()]+", meaning):
            part = part.strip()
            if not IS_HAN(part):
                continue
            if len(part) == 1:
                if part not in chars and len(id_clean) <= 11:
                    chars[part] = {"pinyin": get_pinyin_list(part)[0], "id": id_clean, "src": "id_common"}
            elif 2 <= len(part) <= 4:
                # Only allow real HSK headwords from reverse mapping so ligatures never hijack phrases
                if part not in words and part in hsk_words:
                    if len(id_clean) <= 7 * len(part) + 2:
                        words[part] = {"pinyin": get_pinyin_list(part), "id": id_clean, "src": "id_common"}

    # --- Layer 5: Wikidict id-zh filtered strictly to HSK 1-6 + single chars ---
    wiki_path = os.path.join(SRC_DIR, "id-zh_wiki.txt")
    with open(wiki_path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) != 2:
                continue
            id_raw, zh_w = parts[0].strip(), parts[1].strip()
            if not IS_HAN(zh_w):
                continue
            # Clean wiki title (strip disambiguation parens)
            id_clean = re.sub(r"\s*\([^)]*\)", "", id_raw).strip()
            if not ALLOWED_ID_RE.match(id_clean):
                continue
            # Skip obvious proper-noun/title noise (all-caps acronyms or >2 words)
            if id_clean.isupper() or len(id_clean.split()) > 2:
                continue
            if len(zh_w) == 1:
                if zh_w not in chars and len(id_clean) <= 11 and " " not in id_clean:
                    chars[zh_w] = {"pinyin": get_pinyin_list(zh_w)[0], "id": id_clean.lower(), "src": "wikidict"}
            elif 2 <= len(zh_w) <= 4 and zh_w in hsk_words and hsk_words[zh_w]["level"] <= 6:
                if zh_w not in words and len(id_clean) <= 7 * len(zh_w) + 2:
                    words[zh_w] = {"pinyin": get_pinyin_list(zh_w), "id": id_clean.lower(), "src": "wikidict"}

    # --- Layer 6: Ensure every single character appearing in any included word or HSK 1-6 has a pinyin entry ---
    # First collect all characters from words + HSK 1-6 + top HSK 7-9
    all_target_chars = set(chars.keys())
    for w in words:
        for ch in w:
            all_target_chars.add(ch)
    for ch, lvl in hsk_chars_by_lvl.items():
        if lvl <= 7:
            all_target_chars.add(ch)

    pinyin_only_count = 0
    for ch in sorted(all_target_chars):
        if ch not in chars:
            chars[ch] = {"pinyin": get_pinyin_list(ch)[0], "id": "", "src": "pypinyin_only"}
            pinyin_only_count += 1

    # Verify all multi-char word components exist in chars
    for w in list(words.keys()):
        if not all(c in chars for c in w):
            del words[w]

    # Sort deterministically
    out = {
        "meta": {
            "total_chars": len(chars),
            "chars_with_id": sum(1 for v in chars.values() if v["id"]),
            "chars_pinyin_only": pinyin_only_count,
            "total_words": len(words),
            "words_by_len": {
                str(n): sum(1 for w in words if len(w) == n)
                for n in sorted(set(len(w) for w in words))
            },
        },
        "chars": {k: {"pinyin": v["pinyin"], "id": v["id"]} for k, v in sorted(chars.items())},
        "words": {k: {"pinyin": v["pinyin"], "id": v["id"]} for k, v in sorted(words.items())},
    }

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print("Dictionary written to:", OUT_PATH)
    print("Stats:", json.dumps(out["meta"], indent=2))

    # Check HSK 1-3 character coverage with Indonesian gloss
    for max_lvl in [1, 2, 3, 4, 6]:
        lvl_chars = {ch for ch, lvl in hsk_chars_by_lvl.items() if lvl <= max_lvl}
        with_id = sum(1 for ch in lvl_chars if chars.get(ch, {}).get("id"))
        print(f"HSK 1-{max_lvl} chars with Indonesian gloss: {with_id}/{len(lvl_chars)} ({100*with_id/len(lvl_chars):.1f}%)")

    # Print sample sentences word segmentation check
    samples = [
        "你好，我是印尼学生，我很喜欢学习中文！",
        "今天天气很好，我们一起去图书馆看书吧。",
        "谢谢你的帮助，没关系，不客气。",
        "明天我用电脑听音乐，再去银行。",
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
                    matched = (sub, " ".join(words[sub]["pinyin"]), words[sub]["id"])
                    i += n
                    break
            if not matched:
                ch = s[i]
                if ch in chars:
                    toks.append((ch, chars[ch]["pinyin"], chars[ch]["id"]))
                else:
                    toks.append((ch, "", ""))
                i += 1
            else:
                toks.append(matched)
        print(" ", s)
        print("   ->", " | ".join(f"{t[0]}({t[1]}={t[2]})" if t[1] else t[0] for t in toks))


if __name__ == "__main__":
    main()
