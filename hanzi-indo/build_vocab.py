#!/usr/bin/env python3
"""
Build a clean, curated Chinese (Simplified) -> Indonesian vocabulary dataset
for the HanziIndo Sans OpenType font.

Sources:
  1. Hand-curated core overrides (grammar particles, top verbs/adjectives, countries/cities)
  2. ayoMandarin HSK 3.0 levels 1-2 Indonesian glossary (CC BY-SA 4.0)
  3. CC-CIDICT v29 Chinese-Indonesian dictionary (CC BY-SA 4.0, cidict.org)
  4. complete-hsk-vocabulary (HSK 2.0 + HSK 3.0 word list & frequency/pinyin)

Outputs:
  data/vocab.json: {
    "meta": {...},
    "chars": { "<hanzi>": "<indonesian_gloss>", ... },
    "words": { "<multi_char_hanzi>": "<indonesian_gloss>", ... }
  }
"""

import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from cjk_coverage import (
    ALL_BASIC_CJK_CHARS,
    CEDICT_PATH,
    build_en_to_id_lexicon,
    extract_referenced_han_targets,
    is_han_word,
    load_cedict_like,
    load_unihan_data,
)
from build_dictionary_en import clean_en_gloss

# ---------------------------------------------------------------------------
# Tier 1: Hand-curated ultra-clean Indonesian glosses for top chars & phrases
# ---------------------------------------------------------------------------
CHAR_OVERRIDES = {
    # Pronouns & demonstratives
    "我": "saya",
    "你": "kamu",
    "您": "Anda",
    "他": "dia",
    "她": "dia",
    "它": "itu",
    "这": "ini",
    "那": "itu",
    "哪": "mana",
    "谁": "siapa",
    "自": "diri",
    "己": "sendiri",
    "某": "tertentu",
    "每": "setiap",
    "各": "masing2",
    "另": "lain",
    "别": "jangan",
    # Particles, structural & aspect markers
    "的": "milik",
    "地": "tanah",
    "得": "dapat",
    "了": "sudah",
    "着": "sedang",
    "过": "pernah",
    "们": "(jamak)",
    "个": "buah",
    "吗": "(tanya?)",
    "呢": "(tanya?)",
    "吧": "(yuk)",
    "啊": "(seru)",
    "呀": "(seru)",
    "嘛": "(kan)",
    "啦": "(lah)",
    "哇": "(wah)",
    "哈": "haha",
    "嗯": "hmm",
    "哦": "oh",
    "哎": "hei",
    "喂": "halo",
    "把": "(objek)",
    "被": "di-",
    "所": "tempat",
    "之": "dari",
    "而": "dan",
    "且": "serta",
    "以": "dengan",
    "于": "pada",
    "则": "maka",
    "乃": "adalah",
    "其": "itu",
    "者": "orang",
    # Negation, adverbs, conjunctions, prepositions
    "不": "tidak",
    "没": "tidak",
    "无": "tanpa",
    "非": "bukan",
    "未": "belum",
    "勿": "jangan",
    "是": "adalah",
    "有": "ada",
    "在": "di",
    "和": "dan",
    "与": "dan",
    "及": "serta",
    "跟": "dengan",
    "同": "sama",
    "比": "daripada",
    "为": "untuk",
    "给": "beri",
    "从": "dari",
    "到": "sampai",
    "往": "menuju",
    "向": "ke arah",
    "朝": "menghadap",
    "离": "jarak",
    "按": "sesuai",
    "据": "menurut",
    "对": "benar",
    "让": "biarkan",
    "叫": "panggil",
    "使": "membuat",
    "令": "membuat",
    "帮": "bantu",
    "替": "ganti",
    "代": "wakili",
    "因": "karena",
    "但": "tetapi",
    "却": "namun",
    "虽": "walau",
    "若": "jika",
    "如": "seperti",
    "或": "atau",
    "即": "yaitu",
    "既": "sudah",
    "便": "lalu",
    "就": "langsung",
    "才": "baru",
    "都": "semua",
    "全": "seluruh",
    "也": "juga",
    "还": "masih",
    "再": "lagi",
    "又": "lagi",
    "很": "sangat",
    "太": "terlalu",
    "最": "paling",
    "更": "lebih",
    "挺": "cukup",
    "较": "agak",
    "极": "sangat",
    "超": "super",
    "真": "sungguh",
    "只": "hanya",
    "仅": "hanya",
    "刚": "baru saja",
    "已": "sudah",
    "曾": "pernah",
    "将": "akan",
    "正": "sedang",
    "常": "sering",
    "总": "selalu",
    "永": "abadi",
    "先": "dulu",
    "后": "nanti",
    "快": "cepat",
    "慢": "lambat",
    "早": "pagi",
    "晚": "malam",
    "多": "banyak",
    "少": "sedikit",
    "几": "berapa",
    "半": "setengah",
    # Numbers & measure words
    "零": "nol",
    "一": "satu",
    "二": "dua",
    "两": "dua",
    "三": "tiga",
    "四": "empat",
    "五": "lima",
    "六": "enam",
    "七": "tujuh",
    "八": "delapan",
    "九": "sembilan",
    "十": "sepuluh",
    "百": "ratus",
    "千": "ribu",
    "万": "10 ribu",
    "亿": "100 juta",
    "第": "ke-",
    "次": "kali",
    "遍": "kali",
    "位": "orang",
    "本": "jilid",
    "张": "lembar",
    "条": "helai",
    "件": "potong",
    "辆": "unit",
    "家": "rumah",
    "间": "ruang",
    "杯": "gelas",
    "瓶": "botol",
    "碗": "mangkuk",
    "盘": "piring",
    "块": "potong",
    "元": "yuan",
    "角": "sudut",
    "分": "menit",
    "毛": "bulu",
    "斤": "kati",
    "米": "meter",
    "岁": "tahun",
    "年": "tahun",
    "月": "bulan",
    "日": "hari",
    "天": "hari",
    "号": "nomor",
    "点": "jam",
    "秒": "detik",
    "周": "minggu",
    "季": "musim",
    # Core verbs & modal verbs
    "能": "bisa",
    "会": "bisa",
    "可": "boleh",
    "要": "mau",
    "想": "ingin",
    "愿": "bersedia",
    "敢": "berani",
    "该": "harus",
    "得": "dapat",
    "需": "perlu",
    "须": "wajib",
    "去": "pergi",
    "来": "datang",
    "回": "pulang",
    "进": "masuk",
    "出": "keluar",
    "上": "atas",
    "下": "bawah",
    "起": "bangun",
    "开": "buka",
    "关": "tutup",
    "看": "lihat",
    "见": "bertemu",
    "观": "amati",
    "望": "pandang",
    "听": "dengar",
    "闻": "cium",
    "说": "bicara",
    "讲": "cerita",
    "谈": "bincang",
    "话": "ucapan",
    "问": "tanya",
    "答": "jawab",
    "读": "baca",
    "写": "tulis",
    "画": "gambar",
    "记": "ingat",
    "忘": "lupa",
    "知": "tahu",
    "懂": "paham",
    "学": "belajar",
    "教": "ajar",
    "练": "latih",
    "考": "ujian",
    "做": "buat",
    "作": "karya",
    "干": "kerja",
    "办": "urus",
    "用": "pakai",
    "吃": "makan",
    "喝": "minum",
    "煮": "rebus",
    "炒": "tumis",
    "买": "beli",
    "卖": "jual",
    "付": "bayar",
    "花": "bunga",
    "走": "jalan",
    "行": "jalan",
    "跑": "lari",
    "跳": "lompat",
    "飞": "terbang",
    "游": "renang",
    "爬": "panjat",
    "坐": "duduk",
    "站": "berdiri",
    "躺": "baring",
    "睡": "tidur",
    "醒": "bangun",
    "住": "tinggal",
    "留": "tinggal",
    "等": "tunggu",
    "停": "berhenti",
    "打": "pukul",
    "拿": "ambil",
    "带": "bawa",
    "送": "kirim",
    "放": "taruh",
    "收": "terima",
    "借": "pinjam",
    "还": "masih",
    "换": "tukar",
    "找": "cari",
    "选": "pilih",
    "穿": "pakai",
    "戴": "kenakan",
    "脱": "lepas",
    "洗": "cuci",
    "擦": "lap",
    "扫": "sapu",
    "修": "perbaiki",
    "建": "bangun",
    "造": "cipta",
    "生": "lahir",
    "死": "mati",
    "活": "hidup",
    "长": "panjang",
    "变": "ubah",
    "成": "jadi",
    "完": "selesai",
    "始": "mulai",
    "终": "akhir",
    "爱": "cinta",
    "喜": "suka",
    "欢": "senang",
    "乐": "gembira",
    "笑": "tertawa",
    "哭": "menangis",
    "怒": "marah",
    "怕": "takut",
    "恨": "benci",
    "愁": "sedih",
    "急": "buru2",
    "忙": "sibuk",
    "累": "lelah",
    "病": "sakit",
    "痛": "nyeri",
    "疼": "sakit",
    "饿": "lapar",
    "饱": "kenyang",
    "渴": "haus",
    "玩": "main",
    "唱": "nyanyi",
    "舞": "tari",
    "拍": "foto",
    "拉": "tarik",
    "推": "dorong",
    "抱": "peluk",
    "握": "genggam",
    "举": "angkat",
    "扔": "lempar",
    "抓": "tangkap",
    "切": "potong",
    "破": "pecah",
    "碎": "hancur",
    "掉": "jatuh",
    "落": "jatuh",
    "倒": "tumbang",
    "赢": "menang",
    "输": "kalah",
    "败": "gagal",
    "胜": "menang",
    "救": "selamat",
    "护": "lindung",
    "助": "bantu",
    "谢": "terima",
    "请": "silakan",
    "迎": "sambut",
    "祝": "doakan",
    "信": "percaya",
    "思": "pikir",
    "念": "rindu",
    "梦": "mimpi",
    "猜": "tebak",
    "算": "hitung",
    "数": "angka",
    "量": "ukur",
    "称": "sebut",
    "评": "nilai",
    "判": "putus",
    "决": "putus",
    "定": "tetap",
    "准": "tepat",
    "许": "izin",
    "禁": "larang",
    "管": "atur",
    "治": "obati",
    "理": "urus",
    "解": "urai",
    "结": "ikat",
    "连": "hubung",
    "合": "gabung",
    "加": "tambah",
    "减": "kurang",
    "乘": "naik",
    "除": "bagi",
    "占": "kuasai",
    "属": "milik",
    "含": "kandung",
    "包": "bungkus",
    "装": "pasang",
    "满": "penuh",
    "空": "kosong",
    "缺": "kurang",
    "剩": "sisa",
    "存": "simpan",
    "藏": "sembunyi",
    "显": "tampak",
    "露": "tampak",
    "照": "foto",
    "亮": "terang",
    "暗": "gelap",
    "烧": "bakar",
    "烤": "panggang",
    "冻": "beku",
    "化": "cair",
    "干": "kering",
    "湿": "basah",
    # Core adjectives & directions
    "好": "baik",
    "坏": "buruk",
    "美": "indah",
    "丑": "jelek",
    "大": "besar",
    "小": "kecil",
    "高": "tinggi",
    "矮": "pendek",
    "低": "rendah",
    "短": "pendek",
    "宽": "lebar",
    "窄": "sempit",
    "厚": "tebal",
    "薄": "tipis",
    "胖": "gemuk",
    "瘦": "kurus",
    "重": "berat",
    "轻": "ringan",
    "硬": "keras",
    "软": "lembut",
    "强": "kuat",
    "弱": "lemah",
    "新": "baru",
    "旧": "lama",
    "老": "tua",
    "幼": "kecil",
    "冷": "dingin",
    "热": "panas",
    "暖": "hangat",
    "凉": "sejuk",
    "远": "jauh",
    "近": "dekat",
    "深": "dalam",
    "浅": "dangkal",
    "贵": "mahal",
    "贱": "murah",
    "穷": "miskin",
    "富": "kaya",
    "难": "sulit",
    "易": "mudah",
    "错": "salah",
    "假": "palsu",
    "甜": "manis",
    "苦": "pahit",
    "酸": "asam",
    "辣": "pedas",
    "咸": "asin",
    "香": "harum",
    "臭": "bau",
    "鲜": "segar",
    "红": "merah",
    "橙": "oranye",
    "黄": "kuning",
    "绿": "hijau",
    "青": "biru-hijau",
    "蓝": "biru",
    "紫": "ungu",
    "白": "putih",
    "黑": "hitam",
    "灰": "abu-abu",
    "粉": "merah muda",
    "金": "emas",
    "银": "perak",
    "铜": "tembaga",
    "铁": "besi",
    "钢": "baja",
    "东": "timur",
    "西": "barat",
    "南": "selatan",
    "北": "utara",
    "中": "tengah",
    "左": "kiri",
    "右": "kanan",
    "前": "depan",
    "内": "dalam",
    "外": "luar",
    "里": "dalam",
    "旁": "samping",
    "边": "tepi",
    "顶": "puncak",
    "底": "dasar",
    "角": "sudut",
    "直": "lurus",
    "弯": "belok",
    "圆": "bulat",
    "方": "persegi",
    "平": "datar",
    "斜": "miring",
    "尖": "tajam",
    "乱": "kacau",
    "整": "rapi",
    "静": "tenang",
    "吵": "ribut",
    "险": "bahaya",
    "安": "aman",
    "稳": "stabil",
    "顺": "lancar",
    "纯": "murni",
    "净": "bersih",
    "脏": "kotor",
    "奇": "aneh",
    "怪": "aneh",
    "妙": "hebat",
    "绝": "luar biasa",
    # Core nouns (people, nature, body, daily life)
    "人": "orang",
    "民": "rakyat",
    "男": "pria",
    "女": "wanita",
    "父": "ayah",
    "母": "ibu",
    "爸": "ayah",
    "妈": "ibu",
    "哥": "kakak",
    "姐": "kakak",
    "弟": "adik",
    "妹": "adik",
    "儿": "anak",
    "子": "anak",
    "孙": "cucu",
    "爷": "kakek",
    "奶": "susu",
    "叔": "paman",
    "姨": "bibi",
    "夫": "suami",
    "妻": "istri",
    "友": "teman",
    "客": "tamu",
    "主": "tuan",
    "师": "guru",
    "王": "raja",
    "官": "pejabat",
    "兵": "tentara",
    "医": "dokter",
    "农": "petani",
    "工": "pekerja",
    "商": "dagang",
    "头": "kepala",
    "发": "rambut",
    "脸": "wajah",
    "面": "muka",
    "眼": "mata",
    "目": "mata",
    "耳": "telinga",
    "鼻": "hidung",
    "口": "mulut",
    "嘴": "mulut",
    "牙": "gigi",
    "舌": "lidah",
    "颈": "leher",
    "肩": "bahu",
    "手": "tangan",
    "指": "jari",
    "臂": "lengan",
    "胸": "dada",
    "背": "punggung",
    "腰": "pinggang",
    "腹": "perut",
    "肚": "perut",
    "腿": "kaki",
    "脚": "kaki",
    "足": "kaki",
    "心": "hati",
    "脑": "otak",
    "血": "darah",
    "骨": "tulang",
    "皮": "kulit",
    "肉": "daging",
    "身": "tubuh",
    "体": "badan",
    "力": "tenaga",
    "气": "udara",
    "命": "nyawa",
    "声": "suara",
    "音": "bunyi",
    "影": "bayang",
    "光": "cahaya",
    "色": "warna",
    "味": "rasa",
    "形": "bentuk",
    "水": "air",
    "火": "api",
    "风": "angin",
    "雨": "hujan",
    "雪": "salju",
    "云": "awan",
    "雾": "kabut",
    "雷": "guntur",
    "电": "listrik",
    "冰": "es",
    "山": "gunung",
    "河": "sungai",
    "江": "sungai",
    "湖": "danau",
    "海": "laut",
    "洋": "samudra",
    "岛": "pulau",
    "岸": "pantai",
    "林": "hutan",
    "森": "hutan",
    "树": "pohon",
    "木": "kayu",
    "草": "rumput",
    "叶": "daun",
    "根": "akar",
    "枝": "cabang",
    "果": "buah",
    "种": "benih",
    "田": "sawah",
    "土": "tanah",
    "石": "batu",
    "沙": "pasir",
    "星": "bintang",
    "阳": "matahari",
    "春": "semi",
    "夏": "panas",
    "秋": "gugur",
    "冬": "dingin",
    "猫": "kucing",
    "狗": "anjing",
    "鸟": "burung",
    "鱼": "ikan",
    "马": "kuda",
    "牛": "sapi",
    "羊": "domba",
    "猪": "babi",
    "鸡": "ayam",
    "鸭": "bebek",
    "龙": "naga",
    "虎": "harimau",
    "兔": "kelinci",
    "蛇": "ular",
    "猴": "monyet",
    "鼠": "tikus",
    "虫": "serangga",
    "饭": "nasi",
    "菜": "sayur",
    "汤": "sup",
    "茶": "teh",
    "酒": "arak",
    "糖": "gula",
    "盐": "garam",
    "油": "minyak",
    "蛋": "telur",
    "豆": "kacang",
    "瓜": "melon",
    "桃": "persik",
    "梨": "pir",
    "衣": "baju",
    "裤": "celana",
    "鞋": "sepatu",
    "帽": "topi",
    "裙": "rok",
    "房": "rumah",
    "屋": "rumah",
    "楼": "gedung",
    "门": "pintu",
    "窗": "jendela",
    "墙": "dinding",
    "床": "ranjang",
    "桌": "meja",
    "椅": "kursi",
    "灯": "lampu",
    "镜": "cermin",
    "钟": "jam",
    "表": "jam",
    "书": "buku",
    "笔": "pena",
    "纸": "kertas",
    "字": "aksara",
    "文": "teks",
    "语": "bahasa",
    "言": "kata",
    "词": "kata",
    "句": "kalimat",
    "诗": "puisi",
    "歌": "lagu",
    "曲": "melodi",
    "画": "lukisan",
    "剧": "drama",
    "戏": "opera",
    "球": "bola",
    "车": "mobil",
    "船": "kapal",
    "机": "mesin",
    "路": "jalan",
    "街": "jalan",
    "道": "jalan",
    "桥": "jembatan",
    "城": "kota",
    "市": "kota",
    "村": "desa",
    "乡": "kampung",
    "镇": "kota",
    "省": "provinsi",
    "区": "daerah",
    "国": "negara",
    "界": "dunia",
    "世": "dunia",
    "校": "sekolah",
    "院": "institut",
    "班": "kelas",
    "课": "pelajaran",
    "题": "soal",
    "厂": "pabrik",
    "店": "toko",
    "场": "lapangan",
    "园": "taman",
    "馆": "gedung",
    "堂": "aula",
    "室": "ruangan",
    "厅": "lobi",
    "站": "stasiun",
    "港": "pelabuhan",
    "网": "jaringan",
    "钱": "uang",
    "币": "mata uang",
    "价": "harga",
    "费": "biaya",
    "税": "pajak",
    "债": "utang",
    "利": "untung",
    "权": "hak",
    "法": "hukum",
    "规": "aturan",
    "制": "sistem",
    "政": "politik",
    "军": "militer",
    "战": "perang",
    "事": "urusan",
    "物": "benda",
    "品": "produk",
    "货": "barang",
    "礼": "hadiah",
    "节": "festival",
    "史": "sejarah",
    "科": "sains",
    "技": "teknik",
    "术": "seni",
    "艺": "seni",
    "药": "obat",
    "毒": "racun",
    "刀": "pisau",
    "剑": "pedang",
    "枪": "senjata",
    "伞": "payung",
    "袋": "tas",
    "箱": "kotak",
    "盒": "kotak",
    "锁": "kunci",
    "线": "benang",
    "绳": "tali",
    "针": "jarum",
    "钉": "paku",
    "旗": "bendera",
    "牌": "papan",
    "票": "tiket",
    "证": "bukti",
    "卡": "kartu",
    "图": "gambar",
    "片": "keping",
    "段": "bagian",
    "层": "lantai",
    "排": "baris",
    "组": "kelompok",
    "队": "tim",
    "群": "kumpulan",
    "类": "jenis",
    "样": "macam",
    "型": "tipe",
    "式": "gaya",
    "度": "derajat",
    "级": "tingkat",
    "率": "rasio",
    "额": "jumlah",
    "值": "nilai",
    "局": "biro",
    "部": "bagian",
    "系": "jurusan",
    "团": "grup",
    "社": "komunitas",
    "党": "partai",
    "报": "koran",
    "刊": "majalah",
    "台": "panggung",
    "播": "siaran",
    "版": "edisi",
    "页": "halaman",
    "章": "bab",
    "篇": "artikel",
    "条": "pasal",
    "项": "butir",
    "款": "pasal",
    "号": "nomor",
    "码": "kode",
    "名": "nama",
    "姓": "marga",
    "称": "gelar",
    "职": "jabatan",
    "位": "posisi",
    "权": "kuasa",
    "责": "tanggung",
    "务": "tugas",
    "业": "usaha",
    "绩": "prestasi",
    "功": "jasa",
    "效": "hasil",
    "益": "manfaat",
    "害": "bahaya",
    "灾": "bencana",
    "难": "sulit",
    "苦": "derita",
    "福": "berkah",
    "运": "nasib",
    "缘": "jodoh",
    "情": "perasaan",
    "意": "makna",
    "志": "tekad",
    "愿": "harapan",
    "望": "harap",
    "德": "moral",
    "义": "makna",
    "礼": "sopan",
    "智": "cerdas",
    "诚": "jujur",
    "善": "baik",
    "恶": "jahat",
    "美": "indah",
    "丑": "buruk",
    "神": "dewa",
    "鬼": "hantu",
    "灵": "roh",
    "魂": "jiwa",
    "佛": "Buddha",
    "仙": "dewa",
    "魔": "iblis",
    "圣": "suci",
    "〇": "nol",
    "赵": "Zhao",
    "趙": "Zhao",
    "吴": "Wu",
    "吳": "Wu",
    "郑": "Zheng",
    "鄭": "Zheng",
    "尴": "canggung",
    "尷": "canggung",
    "尬": "canggung",
    "柠": "lemon",
    "檸": "lemon",
    "檬": "lemon",
    "莓": "beri",
    "蝴": "kupu-kupu",
    "蝶": "kupu-kupu",
    "琴": "kecapi",
    "赔": "ganti rugi",
    "賠": "ganti rugi",
    "姻": "nikah",
    "媳": "menantu",
    "粽": "bakcang",
    "艘": "kapal",
    "侥": "untung",
    "僥": "untung",
    "剂": "dosis",
    "劑": "dosis",
    "卦": "trigram",
    "叮": "sengat",
    "叼": "gigit",
    "咕": "gumam",
    "岭": "pegunungan",
    "嶺": "pegunungan",
    "峙": "menjulang",
    "溯": "hulu",
    "矣": "(partikel)",
    "粕": "ampas",
    "袱": "bungkus",
    "辐": "jeruji",
    "輻": "jeruji",
    "霞": "senja",
    "驮": "angkut",
    "馱": "angkut",
    # Core Traditional Chinese overrides
    "個": "buah",
    "們": "(jamak)",
    "嗎": "(tanya?)",
    "過": "pernah",
    "著": "sedang",
    "這": "ini",
    "哪": "mana",
    "誰": "siapa",
    "麼": "apa",
    "幾": "berapa",
    "兩": "dua",
    "萬": "10 ribu",
    "億": "100 juta",
    "還": "masih",
    "從": "dari",
    "對": "benar",
    "為": "untuk",
    "會": "bisa",
    "讓": "biarkan",
    "請": "silakan",
    "問": "tanya",
    "謝": "terima",
    "愛": "cinta",
    "聽": "dengar",
    "說": "bicara",
    "講": "cerita",
    "讀": "baca",
    "寫": "tulis",
    "學": "belajar",
    "習": "latih",
    "買": "beli",
    "賣": "jual",
    "開": "buka",
    "關": "tutup",
    "長": "panjang",
    "樂": "gembira",
    "國": "negara",
    "語": "bahasa",
    "漢": "Han",
    "書": "buku",
    "車": "mobil",
    "門": "pintu",
    "電": "listrik",
    "腦": "otak",
    "體": "tubuh",
    "臺": "panggung",
    "灣": "teluk",
    "點": "jam",
    "時": "waktu",
    "間": "ruang",
    "見": "bertemu",
    "東": "timur",
    "風": "angin",
    "雲": "awan",
    "馬": "kuda",
    "鳥": "burung",
    "魚": "ikan",
    "雞": "ayam",
    "龍": "naga",
    "錢": "uang",
    "飯": "nasi",
    "麵": "mi",
    "館": "gedung",
    "圖": "gambar",
    "園": "taman",
    "處": "tempat",
    "應": "harus",
    "當": "jadi",
    "發": "kirim",
    "乾": "kering",
    "難": "sulit",
}

WORD_OVERRIDES = {
    # Greetings & essentials
    "你好": "halo",
    "您好": "halo (sopan)",
    "你们好": "halo semua",
    "大家好": "halo semua",
    "早上好": "selamat pagi",
    "早安": "selamat pagi",
    "中午好": "selamat siang",
    "下午好": "selamat sore",
    "晚上好": "selamat malam",
    "晚安": "selamat tidur",
    "谢谢": "terima kasih",
    "谢谢你": "terima kasih",
    "非常感谢": "terima kasih banyak",
    "不客气": "sama-sama",
    "不用谢": "sama-sama",
    "对不起": "maaf",
    "不好意思": "permisi/maaf",
    "没关系": "tidak apa-apa",
    "没事": "tidak apa-apa",
    "再见": "sampai jumpa",
    "拜拜": "dadah",
    "回头见": "sampai nanti",
    "明天见": "sampai besok",
    "请问": "permisi tanya",
    "请进": "silakan masuk",
    "请坐": "silakan duduk",
    "加油": "semangat!",
    "没问题": "tak masalah",
    "太好了": "bagus sekali",
    "当然": "tentu saja",
    "打招呼": "menyapa",
    "坐飞机": "naik pesawat",
    "坐火车": "naik kereta",
    "坐地铁": "naik MRT",
    "核电站": "PLTN",
    "理所当然": "sewajarnya",
    "好的": "baiklah",
    "是的": "benar",
    "不是": "bukan",
    "没有": "tidak ada",
    "真的": "sungguh",
    "实在": "sungguh",
    "差不多": "kira-kira",
    "没关系": "tak apa-apa",
    "怎么办": "bagaimana ini",
    "为什么": "mengapa",
    "怎么样": "bagaimana",
    "怎么": "bagaimana",
    "什么": "apa",
    "什么时候": "kapan",
    "多少钱": "berapa harga",
    "多少": "berapa",
    "哪里": "di mana",
    "哪儿": "di mana",
    "这里": "di sini",
    "这儿": "di sini",
    "那里": "di sana",
    "那儿": "di sana",
    "我们": "kami/kita",
    "你们": "kalian",
    "他们": "mereka",
    "她们": "mereka",
    "它们": "mereka",
    "大家": "semua orang",
    "自己": "diri sendiri",
    "别人": "orang lain",
    "人们": "orang-orang",
    # Countries, regions, languages, cities
    "中国": "Tiongkok",
    "中国人": "orang Tiongkok",
    "中文": "bhs Mandarin",
    "汉语": "bhs Mandarin",
    "普通话": "bhs Mandarin",
    "汉字": "aksara Hanzi",
    "中国菜": "masakan Tiongkok",
    "印尼": "Indonesia",
    "印度尼西亚": "Indonesia",
    "印尼人": "orang Indonesia",
    "印尼语": "bhs Indonesia",
    "印尼菜": "masakan Indo",
    "雅加达": "Jakarta",
    "巴厘岛": "Bali",
    "泗水": "Surabaya",
    "万隆": "Bandung",
    "棉兰": "Medan",
    "日惹": "Yogyakarta",
    "北京": "Beijing",
    "上海": "Shanghai",
    "广州": "Guangzhou",
    "深圳": "Shenzhen",
    "香港": "Hong Kong",
    "澳门": "Makau",
    "台湾": "Taiwan",
    "台北": "Taipei",
    "新加坡": "Singapura",
    "马来西亚": "Malaysia",
    "泰国": "Thailand",
    "越南": "Vietnam",
    "菲律宾": "Filipina",
    "日本": "Jepang",
    "日语": "bhs Jepang",
    "东京": "Tokyo",
    "韩国": "Korea Selatan",
    "韩语": "bhs Korea",
    "首尔": "Seoul",
    "美国": "Amerika Serikat",
    "英国": "Inggris",
    "英语": "bhs Inggris",
    "英文": "bhs Inggris",
    "法国": "Prancis",
    "德国": "Jerman",
    "俄罗斯": "Rusia",
    "印度": "India",
    "澳大利亚": "Australia",
    "加拿大": "Kanada",
    "欧洲": "Eropa",
    "亚洲": "Asia",
    "东南亚": "Asia Tenggara",
    "世界": "dunia",
    "地球": "bumi",
    # Days, months, time
    "今天": "hari ini",
    "明天": "besok",
    "昨天": "kemarin",
    "后天": "lusa",
    "前天": "kemarin lusa",
    "每天": "setiap hari",
    "天天": "setiap hari",
    "今年": "tahun ini",
    "明年": "tahun depan",
    "去年": "tahun lalu",
    "现在": "sekarang",
    "刚才": "tadi",
    "以后": "nanti",
    "以前": "dulu",
    "以前": "sebelumnya",
    "时候": "saat/waktu",
    "时间": "waktu",
    "小时": "jam",
    "分钟": "menit",
    "上午": "pagi",
    "中午": "siang",
    "下午": "sore",
    "晚上": "malam",
    "早上": "pagi hari",
    "星期一": "Senin",
    "星期二": "Selasa",
    "星期三": "Rabu",
    "星期四": "Kamis",
    "星期五": "Jumat",
    "星期六": "Sabtu",
    "星期天": "Minggu",
    "星期日": "Minggu",
    "周末": "akhir pekan",
    "一月": "Januari",
    "二月": "Februari",
    "三月": "Maret",
    "四月": "April",
    "五月": "Mei",
    "六月": "Juni",
    "七月": "Juli",
    "八月": "Agustus",
    "九月": "September",
    "十月": "Oktober",
    "十一月": "November",
    "十二月": "Desember",
    # High-frequency everyday compounds
    "学习": "belajar",
    "工作": "bekerja",
    "生活": "kehidupan",
    "喜欢": "suka",
    "高兴": "senang",
    "开心": "bahagia",
    "快乐": "gembira",
    "幸福": "bahagia",
    "朋友": "teman",
    "同学": "teman kelas",
    "同事": "rekan kerja",
    "老师": "guru",
    "学生": "siswa",
    "大学生": "mahasiswa",
    "大学": "universitas",
    "学校": "sekolah",
    "医院": "rumah sakit",
    "医生": "dokter",
    "公司": "perusahaan",
    "老板": "bos",
    "警察": "polisi",
    "家庭": "keluarga",
    "家人": "keluarga",
    "父母": "orang tua",
    "爸爸": "ayah",
    "妈妈": "ibu",
    "哥哥": "kakak laki2",
    "姐姐": "kakak prmpn",
    "弟弟": "adik laki2",
    "妹妹": "adik prmpn",
    "孩子": "anak",
    "儿子": "putra",
    "女儿": "putri",
    "丈夫": "suami",
    "妻子": "istri",
    "先生": "Bapak/Tuan",
    "小姐": "Nona",
    "女士": "Ibu/Nyonya",
    "电脑": "komputer",
    "手机": "ponsel",
    "智能手机": "ponsel pintar",
    "电话": "telepon",
    "电视": "televisi",
    "电影": "film",
    "音乐": "musik",
    "网络": "internet",
    "互联网": "internet",
    "人工智能": "AI",
    "软件": "perangkat lunak",
    "硬件": "perangkat keras",
    "信息": "informasi",
    "数据": "data",
    "技术": "teknologi",
    "科技": "iptek",
    "科学": "sains",
    "问题": "masalah",
    "办法": "cara",
    "方法": "metode",
    "意思": "arti/maksud",
    "东西": "barang",
    "事情": "urusan/hal",
    "地方": "tempat",
    "天气": "cuaca",
    "太阳": "matahari",
    "月亮": "bulan",
    "空气": "udara",
    "环境": "lingkungan",
    "飞机": "pesawat",
    "火车": "kereta api",
    "高铁": "kereta cepat",
    "地铁": "MRT/kereta",
    "汽车": "mobil",
    "出租车": "taksi",
    "公交车": "bus kota",
    "自行车": "sepeda",
    "摩托车": "sepeda motor",
    "机场": "bandara",
    "车站": "stasiun",
    "酒店": "hotel",
    "饭店": "restoran",
    "餐厅": "restoran",
    "咖啡": "kopi",
    "咖啡馆": "kafe",
    "奶茶": "teh susu",
    "米饭": "nasi",
    "面条": "mi",
    "面包": "roti",
    "水果": "buah-buahan",
    "苹果": "apel",
    "香蕉": "pisang",
    "西瓜": "semangka",
    "鸡蛋": "telur ayam",
    "牛奶": "susu sapi",
    "牛肉": "daging sapi",
    "鸡肉": "daging ayam",
    "蔬菜": "sayuran",
    "好吃": "enak",
    "好喝": "enak (minum)",
    "好看": "bagus/cantik",
    "好听": "merdu",
    "好玩": "seru",
    "漂亮": "cantik",
    "帅气": "tampan",
    "聪明": "pintar",
    "可爱": "lucu/imut",
    "有趣": "menarik",
    "重要": "penting",
    "简单": "sederhana",
    "容易": "mudah",
    "困难": "sulit",
    "便宜": "murah",
    "方便": "praktis",
    "舒服": "nyaman",
    "健康": "sehat",
    "安全": "aman",
    "危险": "berbahaya",
    "干净": "bersih",
    "安静": "tenang",
    "热闹": "ramai",
    "新鲜": "segar",
    "特别": "khusus/sangat",
    "非常": "sangat",
    "十分": "sangat",
    "比较": "cukup/agak",
    "有点": "agak",
    "一点": "sedikit",
    "一点儿": "sedikit",
    "一些": "beberapa",
    "一起": "bersama",
    "一样": "sama",
    "一直": "terus",
    "一定": "pasti",
    "一般": "umumnya",
    "一共": "total",
    "已经": "sudah",
    "正在": "sedang",
    "刚刚": "baru saja",
    "马上": "segera",
    "立刻": "langsung",
    "突然": "tiba-tiba",
    "终于": "akhirnya",
    "虽然": "meskipun",
    "但是": "tetapi",
    "可是": "namun",
    "不过": "tapi",
    "因为": "karena",
    "所以": "jadi/maka",
    "如果": "jika",
    "要是": "kalau",
    "或者": "atau",
    "还是": "atau/masih",
    "而且": "dan juga",
    "不仅": "tidak hanya",
    "并且": "serta",
    "然后": "lalu",
    "接着": "kemudian",
    "最后": "terakhir",
    "其实": "sebenarnya",
    "原来": "ternyata",
    "以为": "mengira",
    "觉得": "merasa",
    "认为": "berpendapat",
    "知道": "tahu",
    "认识": "kenal",
    "明白": "paham",
    "理解": "memahami",
    "相信": "percaya",
    "希望": "berharap",
    "决定": "memutuskan",
    "准备": "bersiap",
    "开始": "mulai",
    "结束": "selesai",
    "继续": "lanjut",
    "完成": "selesai",
    "成功": "berhasil",
    "失败": "gagal",
    "帮助": "membantu",
    "帮忙": "bantu",
    "照顾": "merawat",
    "保护": "melindungi",
    "支持": "mendukung",
    "反对": "menentang",
    "同意": "setuju",
    "拒绝": "menolak",
    "接受": "menerima",
    "改变": "mengubah",
    "发展": "berkembang",
    "提高": "meningkat",
    "增加": "bertambah",
    "减少": "berkurang",
    "发现": "menemukan",
    "出现": "muncul",
    "发生": "terjadi",
    "参加": "ikut serta",
    "举行": "mengadakan",
    "选择": "memilih",
    "解决": "selesaikan",
    "介绍": "perkenalan",
    "解释": "menjelaskan",
    "讨论": "diskusi",
    "商量": "berunding",
    "联系": "menghubungi",
    "关心": "peduli",
    "担心": "khawatir",
    "注意": "perhatikan",
    "小心": "hati-hati",
    "努力": "giat",
    "坚持": "bertahan",
    "放弃": "menyerah",
    "休息": "istirahat",
    "锻炼": "olahraga",
    "运动": "olahraga",
    "旅游": "wisata",
    "旅行": "perjalanan",
    "购物": "belanja",
    "唱歌": "bernyanyi",
    "跳舞": "menari",
    "游泳": "berenang",
    "跑步": "berlari",
    "散步": "jalan santai",
    "吃饭": "makan",
    "做饭": "memasak",
    "睡觉": "tidur",
    "起床": "bangun tidur",
    "上班": "kerja",
    "下班": "pulang kerja",
    "上课": "masuk kelas",
    "下课": "selesai kelas",
    "回家": "pulang",
    "出国": "ke luar negeri",
    "开车": "menyetir",
    "坐车": "naik mobil",
    "打车": "naik taksi",
    "打电话": "menelepon",
    "发微信": "kirim WeChat",
    "微信": "WeChat",
    "支付宝": "Alipay",
    "照片": "foto",
    "拍照": "berfoto",
    "文化": "budaya",
    "历史": "sejarah",
    "社会": "masyarakat",
    "经济": "ekonomi",
    "教育": "pendidikan",
    "艺术": "seni",
    "语言": "bahasa",
    "新闻": "berita",
    "故事": "cerita",
    "书店": "toko buku",
    "图书馆": "perpustakaan",
    "博物馆": "museum",
    "公园": "taman",
    "超市": "supermarket",
    "商场": "mal",
    "市场": "pasar",
    "银行": "bank",
    "邮局": "kantor pos",
    "天气预报": "prakiraan cuaca",
    "身体": "tubuh",
    "心情": "suasana hati",
    "梦想": "impian",
    "未来": "masa depan",
    "过去": "masa lalu",
    "机会": "kesempatan",
    "经验": "pengalaman",
    "能力": "kemampuan",
    "知识": "pengetahuan",
    "水平": "tingkat",
    "成绩": "nilai/hasil",
    "考试": "ujian",
    "作业": "PR/tugas",
    "礼物": "hadiah",
    "生日": "ulang tahun",
    "生日快乐": "selamat ultah",
    "新年快乐": "selamat thn baru",
    "恭喜发财": "selamat makmur",
    "一路顺风": "selamat jalan",
    "一帆风顺": "lancar jaya",
    "马马虎虎": "biasa saja",
    "莫名其妙": "aneh sekali",
    "画蛇添足": "berlebihan",
    "半途而废": "menyerah tengah",
    "实事求是": "objektif",
    "不可思议": "tak terduga",
    "各种各样的": "berbagai macam",
    "各种各样": "berbagai macam",
    "越来越": "semakin",
    "一边": "sambil",
    "不但": "tidak hanya",
    "不管": "tak peduli",
    "无论": "apa pun",
    "只要": "asalkan",
    "只有": "hanya jika",
    "除了": "selain",
    "关于": "tentang",
    "对于": "terhadap",
    "通过": "melalui",
    "按照": "sesuai",
    "根据": "berdasarkan",
    "为了": "demi",
    "由于": "karena",
    "因此": "oleh krn itu",
    "于是": "lalu",
    "然而": "namun",
    "否则": "jika tidak",
    "尽量": "sebisa mungkin",
    "应该": "seharusnya",
    "必须": "harus",
    "可以": "boleh/bisa",
    "可能": "mungkin",
    "需要": "perlu",
    "愿意": "bersedia",
    "打算": "berencana",
    "能够": "mampu",
    "一个": "sebuah",
    "一下": "sebentar",
    "一会儿": "sebentar",
    "一些": "beberapa",
    "一切": "segalanya",
    "一直": "selalu",
    "这个": "ini",
    "那个": "itu",
    "这些": "ini semua",
    "那些": "itu semua",
    "这样": "begini",
    "那样": "begitu",
    "这么": "sebegini",
    "那么": "sebegitu",
    "非常": "sangat",
    "很多": "banyak",
    "很少": "sedikit",
    "不对": "tidak benar",
    "不错": "lumayan",
    "不用": "tidak perlu",
    "不能": "tidak bisa",
    "不会": "tidak akan",
    "不要": "jangan",
    "不想": "tidak ingin",
    "不知道": "tidak tahu",
    "对不对": "benar tidak?",
    "是不是": "apakah benar?",
    "有没有": "ada tidak?",
    "好不好": "boleh tidak?",
}

# Skip-list for definitions that are dictionary metadata rather than real meanings
BAD_DEF_PREFIXES = (
    "kp:",
    "varian ",
    "variasi ",
    "marga ",
    "nama marga",
    "lihat ",
    "singkatan ",
    "radikal ",
    "taiwan dibaca",
    "juga dibaca",
    "dibaca ",
    "digunakan dalam",
    "digunakan untuk nama",
    "nama tempat",
    "nama kabupaten",
    "nama sungai",
    "nama gunung",
    "nama kuno",
    "kota setingkat",
    "kabupaten ",
    "distrik ",
    "prefektur ",
    "sungai di ",
    "gunung di ",
    "aksara ",
    "bentuk lama",
    "bentuk kuno",
    "bentuk varian",
    "ejaan ",
    "transliterasi",
    "klasifier ",
    "kata penggolong",
    "pengklasifikasi",
    "partikel struktural",
    "partikel penanda",
    "partikel modal",
    "partikel gramatikal",
    "sufiks ",
    "prefiks ",
    "akhiran ",
    "awalan ",
    "kependekan dari",
    "sama dengan ",
    "sinonim dari",
    "identik dengan",
)

CJK_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
PAREN_RE = re.compile(r"\([^)]*\)")
BRACKET_RE = re.compile(r"\[[^\]]*\]")
QUOTE_RE = re.compile(r'["“”\'‘’]')
SPACE_RE = re.compile(r"\s+")

# Allowed Latin/ASCII chars for ruby rendering (Indonesian uses pure ASCII!)
VALID_GLOSS_RE = re.compile(r"^[A-Za-z0-9\s\-/.,?!'()&+%:]+$")


def is_pure_cjk(s: str) -> bool:
    return is_han_word(s)


def normalize_ascii(text: str) -> str:
    """Fold accented Latin chars (rare in Indonesian) to clean ASCII."""
    repl = {
        "é": "e", "è": "e", "ê": "e", "ë": "e",
        "á": "a", "à": "a", "â": "a", "ä": "a", "ā": "a",
        "í": "i", "ì": "i", "î": "i", "ï": "i", "ī": "i",
        "ó": "o", "ò": "o", "ô": "o", "ö": "o", "ō": "o",
        "ú": "u", "ù": "u", "û": "u", "ü": "u", "ū": "u",
        "ñ": "n", "ç": "c",
        "É": "E", "Á": "A", "Í": "I", "Ó": "O", "Ú": "U",
        "–": "-", "—": "-", "−": "-",
    }
    for k, v in repl.items():
        text = text.replace(k, v)
    return text


def clean_single_gloss(raw: str, max_len: int) -> str:
    """Extract a short, clean Indonesian gloss from a raw definition snippet."""
    s = raw.strip()
    if not s:
        return ""
    low = s.lower()
    for pref in BAD_DEF_PREFIXES:
        if low.startswith(pref):
            return ""
    if "kp:" in low:
        s = re.split(r"kp:", s, flags=re.IGNORECASE)[0].strip()

    # Remove parenthetical notes and bracketed pinyin
    s = BRACKET_RE.sub("", s)
    # Remove parentheticals iteratively (handles nested/multiple)
    prev = None
    while prev != s:
        prev = s
        s = PAREN_RE.sub("", s)

    # Remove leading meta prefixes like "(sastra)" already stripped, or "mis. ..."
    s = re.split(r"\bmis\.|\bmisalnya\b|\bseperti dalam\b|\bsecara harfiah\b|\bterutama\b|\byaitu\b", s, flags=re.IGNORECASE)[0]

    # Split on semicolon or slash or comma and pick best short candidate
    parts = re.split(r"[;/]", s)
    candidates = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        # Strip quotes & stray punctuation
        p = QUOTE_RE.sub("", p)
        p = p.replace("~", "").replace("…", "").replace("...", "")
        p = p.strip(" ,.:;-–—!?()[]")
        p = SPACE_RE.sub(" ", p).strip()
        p = normalize_ascii(p)
        if not p or CJK_RE.search(p):
            continue
        plow = p.lower()
        if any(plow.startswith(pref) for pref in BAD_DEF_PREFIXES):
            continue
        if any(bad in plow for bad in ("dibaca", "varian", "marga ", "radikal", "kangxi", "singkatan", "lihat ", "klasifier", "penggolong", "dinasti", "bahasa inggris", "konfusian")):
            continue
        if not VALID_GLOSS_RE.match(p):
            continue
        # If there's a comma with a long explanation after it, trim at comma
        if "," in p and len(p) > max_len:
            p = p.split(",")[0].strip()
        if len(p) >= 2:
            candidates.append(p)

    if not candidates:
        return ""

    # Prefer candidates that fit within max_len; among those, prefer the first
    # concise one (1-2 words, not too long).
    fitting = [c for c in candidates if len(c) <= max_len]
    if fitting:
        # Prefer first fitting candidate, unless a slightly shorter one is much cleaner
        best = fitting[0]
        if len(best) > max_len - 2:
            shorter = [c for c in fitting[:3] if len(c) <= max_len - 3]
            if shorter:
                best = shorter[0]
        return best

    # Otherwise, try trimming a candidate at a natural word boundary if <= 3 words
    shortest = min(candidates, key=len)
    if len(shortest) <= max_len + 4 and len(shortest.split()) <= 3:
        return shortest
    return ""


def pick_best_from_cidict(entries, target_pinyins, char_len: int) -> str:
    """Choose the best concise Indonesian gloss from CC-CIDICT entries."""
    max_len = 13 if char_len == 1 else (19 if char_len == 2 else 25)

    # Rank entries:
    # 1. Matches HSK primary numeric pinyin (case-insensitive) & lowercase preferred
    # 2. Lowercase pinyin entries (common words) before uppercase (proper nouns/surnames)
    target_lower = {p.lower().replace(" ", "") for p in target_pinyins}

    def entry_score(item):
        py, defs = item
        py_clean = py.replace(" ", "")
        is_cap = py[0].isupper() if py else False
        exact_py = py_clean.lower() in target_lower
        all_bad = all(
            any(d.strip().lower().startswith(pref) for pref in BAD_DEF_PREFIXES)
            for d in defs
        )
        return (
            0 if not all_bad else 10,
            0 if exact_py else 2,
            0 if not is_cap else 1,
        )

    ranked = sorted(entries, key=entry_score)

    for py, defs in ranked:
        for d in defs:
            g = clean_single_gloss(d, max_len=max_len)
            if g:
                return g

    # Relaxed pass if strict pass found nothing (e.g., proper nouns or slightly longer defs)
    for py, defs in ranked:
        for d in defs:
            # Handle "Kotamadya X, ..." or "Provinsi X, ..."
            m = re.match(r"^(?:Kotamadya|Provinsi|Kota|Pulau|Negara)\s+([A-Z][A-Za-z\-]+)", d.strip())
            if m:
                return m.group(1)
            g = clean_single_gloss(d, max_len=max_len + 7)
            if g:
                return g

    return ""


def extract_proper_fallback(entries: list[tuple[str, list[str]]], max_len: int = 13) -> str:
    """Fallback for characters whose only CC-CIDICT entry is a surname or place name."""
    for _py, defs in entries:
        for d in defs:
            m = re.match(r"^(?:marga|nama marga)\s+([A-Z][A-Za-z'-]{1,10})\b", d.strip(), flags=re.IGNORECASE)
            if m and len(m.group(1)) <= max_len:
                return m.group(1)
            m2 = re.match(r"^(?:Kotamadya|Provinsi|Kota|Pulau|Negara)\s+([A-Z][A-Za-z'-]{1,11})\b", d.strip())
            if m2 and len(m2.group(1)) <= max_len:
                return m2.group(1)
            m3 = re.match(r"^([A-Z][A-Za-z'-]{1,10}),\s+(?:sebuah|salah satu)\b", d.strip())
            if m3 and len(m3.group(1)) <= max_len:
                return m3.group(1)
    return ""


def main():
    # 1. Load CC-CIDICT (indexing BOTH Simplified AND Traditional headwords!)
    cidict = defaultdict(list)
    simp_to_trads = defaultdict(list)
    char_pairs = defaultdict(list)
    line_re = re.compile(r"^(\S+)\s+(\S+)\s+\[([^\]]+)\]\s+/(.+)/\s*$")
    with open(DATA_DIR / "cidict_raw", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            m = line_re.match(line)
            if m:
                trad, simp, py, defs_raw = m.groups()
                defs = defs_raw.split("/")
                if is_pure_cjk(simp):
                    cidict[simp].append((py, defs))
                if trad != simp and is_pure_cjk(trad):
                    cidict[trad].append((py, defs))
                    if is_pure_cjk(simp) and trad not in simp_to_trads[simp]:
                        simp_to_trads[simp].append(trad)
                    if len(trad) == 1 and len(simp) == 1:
                        if simp not in char_pairs[trad]:
                            char_pairs[trad].append(simp)
                        if trad not in char_pairs[simp]:
                            char_pairs[simp].append(trad)

    # Also load Unihan & CC-CEDICT for bilingual Unihan fallback and variant links
    _unihan_py, unihan_defs, unihan_vars = load_unihan_data()
    cedict_hw, cedict_s2t, cedict_cp = load_cedict_like(CEDICT_PATH)
    cidict_hw, _, _ = load_cedict_like(str(DATA_DIR / "cidict_raw"))
    for k, vlist in cedict_s2t.items():
        for tv in vlist:
            if tv not in simp_to_trads[k]:
                simp_to_trads[k].append(tv)

    def _clean_id_adapter(raw_d: str, max_len: int = 13, is_single: bool = True):
        return clean_single_gloss(raw_d, max_len=max_len) or None

    en_to_id = build_en_to_id_lexicon(cedict_hw, cidict_hw, clean_en_gloss, _clean_id_adapter)

    merged_vars: dict[str, list[str]] = {}
    for ch in ALL_BASIC_CJK_CHARS:
        vlist = list(char_pairs.get(ch, []))
        for cv in cedict_cp.get(ch, []):
            if cv not in vlist:
                vlist.append(cv)
        for uv in unihan_vars.get(ch, []):
            if uv not in vlist:
                vlist.append(uv)
        if vlist:
            merged_vars[ch] = vlist

    # 2. Load HSK complete (for frequency + primary pinyin + curated multi-char word list)
    with open(DATA_DIR / "hsk_complete.json", encoding="utf-8") as f:
        hsk_list = json.load(f)

    hsk_pinyins = defaultdict(list)
    hsk_freq = {}
    hsk_levels = {}
    for item in hsk_list:
        w = item["simplified"]
        hsk_freq[w] = item.get("frequency") or 999999
        hsk_levels[w] = item.get("level", [])
        for form in item.get("forms", []):
            num = form.get("transcriptions", {}).get("numeric", "")
            if num:
                hsk_pinyins[w].append(num)
            trad_f = form.get("traditional", "")
            if trad_f and trad_f != w and is_pure_cjk(trad_f):
                if trad_f not in simp_to_trads[w]:
                    simp_to_trads[w].append(trad_f)
                if num:
                    hsk_pinyins[trad_f].append(num)

    # 3. Load ayoMandarin HSK 1-2 Indonesian + LearnChinese HSK 3.0 Indonesian
    ayo_map = {}
    with open(DATA_DIR / "ayomandarin_hsk12.json", encoding="utf-8") as f:
        ayo_data = json.load(f)
    for row in ayo_data.get("words", []):
        w = row.get("word", "")
        indo = row.get("indonesian", "")
        if w and indo:
            ayo_map[w] = indo

    lc_chars_path = SCRIPTS_DIR.parent / "data_sources" / "lc_chars.json"
    lc_chars_map = {}
    if lc_chars_path.exists():
        lc_chars_raw = json.load(open(lc_chars_path, encoding="utf-8"))
        for k, info in lc_chars_raw.items():
            if is_pure_cjk(k) and len(k) == 1 and info.get("arti"):
                lc_chars_map[k] = info["arti"]

    # 4. Build single-character dictionary across ALL 20,992 Basic CJK characters (+ 〇)
    chars: dict[str, str] = {}

    for ch in ALL_BASIC_CJK_CHARS:
        if ch in CHAR_OVERRIDES:
            chars[ch] = CHAR_OVERRIDES[ch]
            continue

        gloss = ""
        if ch in ayo_map:
            gloss = clean_single_gloss(ayo_map[ch], max_len=13)
        if not gloss and ch in lc_chars_map:
            gloss = clean_single_gloss(lc_chars_map[ch], max_len=13)
        if not gloss and ch in cidict:
            gloss = pick_best_from_cidict(cidict[ch], hsk_pinyins.get(ch, []), char_len=1)
        # Bound-morpheme / cross-reference compound resolution ("digunakan dalam 柠檬", "lihat 尴尬")
        if not gloss and ch in cidict:
            all_defs = [d for _py, ds in cidict[ch] for d in ds]
            for ref_w in extract_referenced_han_targets(all_defs, ch):
                if ref_w in cidict:
                    gloss = pick_best_from_cidict(cidict[ref_w], hsk_pinyins.get(ref_w, []), char_len=1)
                    if gloss:
                        break
        # Parallel CEDICT<->CIDICT bilingual translation of Unihan kDefinition
        if not gloss and ch in unihan_defs:
            en_g = clean_en_gloss(unihan_defs[ch], max_len=14, is_single=True)
            if en_g and en_g.lower() in en_to_id:
                gloss = en_to_id[en_g.lower()]
        # Surname / proper place fallback ("marga Wu" -> "Wu")
        if not gloss and ch in cidict:
            gloss = extract_proper_fallback(cidict[ch], max_len=13)

        if gloss:
            chars[ch] = gloss

    # Inherit across Simplified <-> Traditional / Unihan variants
    for _pass in range(2):
        inherited = 0
        for ch in ALL_BASIC_CJK_CHARS:
            if ch in chars:
                continue
            for vch in merged_vars.get(ch, []):
                if vch in chars:
                    chars[ch] = chars[vch]
                    inherited += 1
                    break
        if inherited == 0:
            break

    # 5. Build multi-character word dictionary (Simplified + Traditional OpenType GSUB ligatures)
    words: dict[str, str] = {}

    BAD_STARTS = set("的了着吗呢吧啊呀嘛啦嗎")
    ALLOWED_ENDING_DE = {"好的", "是的", "真的", "别的", "有的", "目的", "的确", "似的"}
    BLACKLIST_WORDS = {"很好", "不好", "非常好", "太好"}

    def add_word_and_trad(w_simp: str, g: str):
        if 2 <= len(w_simp) <= 5 and is_pure_cjk(w_simp) and w_simp not in BLACKLIST_WORDS:
            if w_simp not in words:
                words[w_simp] = g
            for w_trad in simp_to_trads.get(w_simp, []):
                if (
                    w_trad != w_simp
                    and len(w_trad) == len(w_simp)
                    and is_pure_cjk(w_trad)
                    and w_trad not in words
                    and w_trad not in BLACKLIST_WORDS
                ):
                    words[w_trad] = g

    # First add all curated overrides (+ Traditional counterparts)
    for w, g in WORD_OVERRIDES.items():
        add_word_and_trad(w, g)

    def hsk_priority(w):
        lvls = hsk_levels.get(w, [])
        min_l = 99
        for l in lvls:
            if l.startswith("new-"):
                min_l = min(min_l, int(l.split("-")[1]))
            elif l.startswith("old-"):
                min_l = min(min_l, int(l.split("-")[1]))
        return (min_l, hsk_freq.get(w, 999999), len(w))

    hsk_multi_candidates = [
        item["simplified"]
        for item in hsk_list
        if 2 <= len(item["simplified"]) <= 4 and is_pure_cjk(item["simplified"])
    ]
    hsk_multi_candidates = sorted(set(hsk_multi_candidates), key=hsk_priority)

    for w in hsk_multi_candidates:
        if w in words or w in BLACKLIST_WORDS:
            continue
        if w[0] in BAD_STARTS:
            continue
        if w.endswith("的") and w not in ALLOWED_ENDING_DE:
            continue
        max_len = 19 if len(w) == 2 else 25

        gloss = ""
        if w in ayo_map:
            gloss = clean_single_gloss(ayo_map[w], max_len=max_len)
        if not gloss and w in cidict:
            gloss = pick_best_from_cidict(cidict[w], hsk_pinyins.get(w, []), char_len=len(w))

        if gloss:
            add_word_and_trad(w, gloss)

    # Ensure every character appearing inside `words` has an entry in `chars` if possible
    missing_constituents = set()
    for w in words:
        for ch in w:
            if ch not in chars:
                missing_constituents.add(ch)
                if ch in cidict:
                    for _py, defs in cidict[ch]:
                        for d in defs:
                            g = clean_single_gloss(d, max_len=20)
                            if g:
                                chars[ch] = g
                                break
                        if ch in chars:
                            break

    by_len = defaultdict(int)
    for w in words:
        by_len[len(w)] += 1

    out = {
        "meta": {
            "name": "HanziIndo Vocabulary Dataset",
            "unicode_range": "U+4E00..U+9FFF (+ U+3007)",
            "basic_cjk_font_coverage": 20992,
            "sources": [
                "CC-CIDICT v1.29 (CC BY-SA 4.0, cidict.org)",
                "ayoMandarin HSK 3.0 ID (CC BY-SA 4.0)",
                "complete-hsk-vocabulary (MIT)",
                "Unicode Unihan Database (Unicode License)",
                "HanziIndo Curated Core Overrides",
            ],
            "char_count": len(chars),
            "word_count": len(words),
            "word_lengths": dict(sorted(by_len.items())),
        },
        "chars": dict(sorted(chars.items())),
        "words": dict(sorted(words.items(), key=lambda kv: (-len(kv[0]), kv[0]))),
    }

    out_path = DATA_DIR / "vocab.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f"Saved {out_path}")
    print(f"  Single characters with Indonesian gloss: {len(chars)}")
    print(f"  Multi-character words (ligatures):       {len(words)}")
    print(f"  Word length breakdown:                   {dict(sorted(by_len.items()))}")
    print(f"  Unannotated constituent chars:           {len([c for c in missing_constituents if c not in chars])}")

    test_sentences = [
        "你好，我来自印度尼西亚！",
        "你好，我來自印度尼西亞！我非常喜歡學習中文和電腦科學。",
        "臺灣、香港、新加坡和雅加達都是著名的地方。",
        "赵钱孙李，周吴郑王；柠檬草莓，蝴蝶尴尬。",
    ]

    print("\n=== SAMPLE SENTENCE PREVIEW (Simulated GSUB Longest-Match) ===")
    max_wlen = max(len(w) for w in words)
    for sent in test_sentences:
        tokens = []
        i = 0
        while i < len(sent):
            matched = False
            for L in range(min(max_wlen, len(sent) - i), 1, -1):
                sub = sent[i : i + L]
                if sub in words:
                    tokens.append(f"{sub}[{words[sub]}]")
                    i += L
                    matched = True
                    break
            if not matched:
                ch = sent[i]
                if ch in chars:
                    tokens.append(f"{ch}[{chars[ch]}]")
                else:
                    tokens.append(ch)
                i += 1
        print("  " + " ".join(tokens))


if __name__ == "__main__":
    main()
