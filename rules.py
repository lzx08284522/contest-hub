"""高中／高職分類、競賽類別與升學關聯規則。

說明：
1. 本模組使用關鍵字規則進行初步分類，並記錄「判斷依據」方便除錯與人工覆核。
2. 升學關聯說明僅供整理參考，實際採計資格與加分規定一律以當年度官方簡章為準。
"""

DISCLAIMER = "僅供參考，請以當年度簡章為準"

# 明確同時開放高中與高職參加的關鍵字
# 注意：「高中職」字串本身包含「高中」，因此需優先歸類為共通關鍵字
BOTH_KEYWORDS = [
    "高中職",
    "高中、高職",
    "高中及高職",
    "高中與高職",
    "高中高職",
    "普通型與技術型",
    "APCS",
    "大學程式設計先修檢測",
    "臺灣國際科學展覽",
    "臺灣國際科展",
]

# 偏向高職（技術型高中）之競賽關鍵字
VOCATIONAL = [
    "高職",
    "技術型高中",
    "技術型高級中等學校",
    "技藝競賽",
    "技能競賽",
    "技能國手",
    "全國技能",
    "分區技能競賽",
    "身心障礙者技能競賽",
    "技職",
    "專題競賽",
    "專題實作",
    "群科",
    "職業學校",
    "技優",
    "四技二專",
    "工業類",
    "商業類",
    "農業類",
    "家事類",
    "海事水產",
]

# 偏向高中（普通型高中）之競賽關鍵字
GENERAL = [
    "高中",
    "普通型高中",
    "普通型高級中等學校",
    "科展",
    "科學展覽",
    "科學人才培育",
    "學科能力",
    "奧林匹亞",
    "資訊學科",
    "小論文",
    "個人申請",
    "分科測驗",
]

# 競賽類別標籤規則（依序比對，命中第一個符合的分類）
CATEGORY_RULES = [
    ("技藝/技能", ["技藝競賽", "技能競賽", "全國技能", "技能", "技職", "裁判長"]),
    ("科學展覽", ["科展", "科學展覽", "科學人才培育"]),
    ("程式/資訊", ["APCS", "程式", "資訊", "奧林匹亞", "AI", "無人機", "機器人"]),
    ("專題/創意", ["專題", "創意", "發明", "實作", "創造力"]),
]

# (關鍵字清單, 可能關聯的升學管道/用途說明) —— 禁止寫成確定保證
ADMISSION_RULES = [
    (
        ["技藝競賽", "技能競賽", "全國技能", "身心障礙者技能競賽"],
        "高職：可能關聯四技二專「技優甄審／技優保送」，實際資格需符合得獎名次、職類與當年度簡章規定",
    ),
    (
        ["APCS", "程式設計先修檢測"],
        "高中／高職：可能作為大學「APCS 組」或資訊相關校系甄選參採，亦可列入學習歷程參考",
    ),
    (
        ["科展", "科學展覽", "科學人才培育"],
        "可能用於個人申請、四技二專甄選備審或特殊選才之研究成果佐證",
    ),
    (
        ["專題", "創意", "發明", "機器人", "程式", "資訊", "實作"],
        "可作為學習歷程「多元表現」或「專題實作」之競賽紀錄參考",
    ),
    (
        ["奧林匹亞", "國際"],
        "具指標性之競賽經歷，部分校系於特殊選才或書面審查時可能會納入參考",
    ),
]


def _matched_keywords(text: str, keywords: list[str]) -> list[str]:
    """找出文字中所有命中的關鍵字（大小寫不敏感，保留原始關鍵字順序）。"""
    lower_text = (text or "").lower()
    return [kw for kw in keywords if kw.lower() in lower_text]


def classify_with_reason(text: str) -> tuple[str, str]:
    """判斷競賽適用學制（高中/高職/高中高職皆可/未分類），並回傳判斷依據。"""
    source_text = text or ""
    b_hits = _matched_keywords(source_text, BOTH_KEYWORDS)

    # 若文本只出現「高中職」，先移除「高中職」再檢查純「高中」關鍵字，避免誤判
    text_for_vg = source_text.replace("高中職", " ")
    v_hits = _matched_keywords(text_for_vg, VOCATIONAL)
    g_hits = _matched_keywords(text_for_vg, GENERAL)

    if b_hits or (v_hits and g_hits):
        reasons = []
        if b_hits:
            reasons.append(f"命中共通關鍵字（{'、'.join(b_hits)}）")
        if v_hits:
            reasons.append(f"命中高職關鍵字（{'、'.join(v_hits)}）")
        if g_hits:
            reasons.append(f"命中高中關鍵字（{'、'.join(g_hits)}）")
        return "高中高職皆可", "；".join(reasons)

    if v_hits:
        return "高職", f"命中高職關鍵字（{'、'.join(v_hits)}）"

    if g_hits:
        return "高中", f"命中高中關鍵字（{'、'.join(g_hits)}）"

    return "未分類", "未命中任何高中／高職關鍵字，預設為未分類"


def classify_level(text: str) -> str:
    """相容舊介面：只回傳學制分類名稱。"""
    level, _ = classify_with_reason(text)
    return level


def classify_category(text: str) -> str:
    """依標題與摘要推論競賽類別標籤，供列表篩選與標籤顯示使用。"""
    source_text = text or ""
    for category, kws in CATEGORY_RULES:
        if _matched_keywords(source_text, kws):
            return category
    return "一般競賽"


def admission_notes(text: str) -> str:
    """產生升學關聯說明，並一律附加「僅供參考，請以當年度簡章為準」提醒。"""
    source_text = text or ""
    notes = [
        note
        for kws, note in ADMISSION_RULES
        if _matched_keywords(source_text, kws)
    ]
    body = "；".join(notes) if notes else "升學關聯性待確認，請依主辦單位與招生委員會公告為準"
    return f"{body}（{DISCLAIMER}）"
