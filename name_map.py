"""中文角色名 → 日文/英文名映射"""
CHAR_NAME_MAP = {
    # 原神
    "可莉": "Klee",
    "派蒙": "Paimon",
    "芙宁娜": "Furina",
    # 小林家的龙女仆
    "康娜卡姆依": "Kanna Kamui",
    "康娜": "Kanna Kamui",
    # 狂赌之渊
    "蛇喰梦子": "Mary Saotome",
    # 孤独摇滚
    "伊地知虹夏": "Nijika Ijichi",
    # BanG Dream
    "椎名立希": "Shiina Taki",
    "宇田川亚子": "宇田川亜子",
    # Love Live
    "南小鸟": "Umi Sonoda",
    "小泉花阳": "Hanayo Koizumi",
    # 轻音少女
    "田井中律": "Ritsu Tainaka",
    # 约会大作战
    "鸢一折纸": "Origami Tobiichi",
    # 命运石之门
    "牧濑红莉栖": "Makise Kurisu",
    # Fate
    "玛修·基列莱特": "Mash Kyrielight",
    "玛修": "Mash Kyrielight",
    # Re:0
    "爱蜜莉雅": "Emilia",
    # 魔法少女小圆
    "鹿目圆": "Madoka Kaname",
    # 五等分的新娘
    "中野五月": "Itsuki Nakano",
    # 境界的彼方
    "栗山未来": "Mirai Kuriyama",
    # 偶像大师
    "三浦梓": "Azusa Miura",
    # ATRI
    "亚托莉": "Atri",
    # 樱之诗
    "夏目蓝": "Ayana Natsume",
    # 契约之吻
    "木更": "Sonia",
    # 少女☆歌剧
    "天堂真矢": "Mahiru Tsuyuzaki",
    # VOCALOID
    "洛天依": "Luo Tianyi",
    # 公主连结
    "凯露": "Karyl",
    # 金牌得主
    "结束祈": "Inori Yukisaki",
    # 魔女的夜宴
    "因幡巡": "Meguru Inaba",
    # Lain
    "岩仓铃音": "Lain Iwakura",
    # Vtuber
    "东雪莲": "East Snow Lotus",
    # 特别的她
    "春原晴子": "Haruhara Haruko",
}

# 额外搜索词（当直接搜名字找不到时，用作品名+角色特征搜索）
EXTRA_SEARCH = {
    "蛇喰梦子": ["Mary Saotome Kakegurui"],
    "伊地知虹夏": ["Ijichi Nijika Bocchi"],
    "康娜卡姆依": ["Kanna Kobayashi Dragon Maid"],
}
