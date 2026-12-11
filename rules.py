"""高中／高職分類、競賽相關性過濾、電子科標籤、同競賽合併與升學關聯規則。

說明：
1. 本模組使用關鍵字規則進行初步分類，並記錄「判斷依據」方便除錯與人工覆核。
2. 所有關鍵字清單集中於此檔，方便日後自行調整與擴充。
3. 升學關聯說明僅供整理參考，實際採計資格與加分規定一律以當年度官方簡章為準。
"""

import json
import re
from datetime import date
from difflib import SequenceMatcher

DISCLAIMER = "僅供參考，請以當年度簡章為準"
VALID_LEVELS = ("國中", "高中", "高職")

# ---- 1. 學制分類規則 ----
JUNIOR = [
    "國中",
    "國民中學",
    "國高中",
    "國中小",
    "國中組",
    "青少年組",
    "貓咪盃",
    "TRML國中",
    "JHMC",
    "IJSO",
    "JHBL",
]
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
    "智慧鐵人",
    "資安技能金盾獎",
    "資訊應用服務創新競賽",
    "全國學生音樂比賽",
    "全國學生美術比賽",
    "全國學生舞蹈比賽",
    "全國學生創意戲劇比賽",
    "英文單字比賽",
]

VOCATIONAL = [
    "高職",
    "技術型高中",
    "技術型高級中等學校",
    "技藝競賽",
    "技能競賽",
    "技能檢定",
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
    "技術創造力",
]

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

# ---- 2. 競賽類別與電子科相關規則 ----
CATEGORY_RULES = [
    ("技藝/技能", ["技藝競賽", "技能競賽", "全國技能", "技職", "技術創造力"]),
    ("科學展覽", ["科展", "科學展覽", "科學人才培育", "科學探究", "旺宏科學獎", "奧林匹亞", "TRML"]),
    ("程式/資訊", ["APCS", "程式", "資訊", "資安", "AI", "無人機", "機器人", "Bebras", "TOI", "WRO", "FRC", "TIRT"]),
    ("專題/創意", ["專題", "創意", "發明", "實作", "創造力", "智慧鐵人", "黑客松", "電子設計"]),
    ("檢測/證照", ["技能檢定", "技術士", "全民英檢", "GEPT", "TOEIC", "多益", "檢定"]),
]

# 與電子科、電機與電子群、物聯網、嵌入式、程式設計相關的判斷關鍵字
ELECTRONICS_KEYWORDS = [
    "電子",
    "電機",
    "控制",
    "單晶片",
    "mcu",
    "物聯網",
    "iot",
    "嵌入式",
    "arduino",
    "esp32",
    "機器人",
    "機器手臂",
    "工業類",
    "數位電子",
    "工業電子",
    "室內配線",
    "程式",
    "apcs",
    "資訊",
    "資安",
    "ai",
    "人工智慧",
    "智慧晶片",
    "自動控制",
    "無人機",
    "智慧鐵人",
    "運算思維",
    "技術創造力",
]

# ---- 3. 競賽相關性過濾規則（排除系統維護、招標、裁判遴選與純新聞雜訊） ----
RELEVANT_KEYWORDS = [
    "競賽",
    "比賽",
    "大賽",
    "選拔",
    "徵件",
    "甄選",
    "報名",
    "檢測",
    "奧林匹亞",
    "科展",
    "黑客松",
    "簡章",
    "實施計畫",
    "計畫公告",
    "挑戰賽",
    "科學獎",
    "發明展",
    "時程",
]

# 明確無關高職/高中參賽的行政、維護、人員招募雜訊
HARD_NOISE_KEYWORDS = [
    "暫停服務",
    "機房設備",
    "裁判長遴選",
    "委託辦理",
    "受託廠商",
    "勞務採購",
    "採購公告",
    "招標",
    "公開徵求",
    "總分區間人數比例更正",
    "防毒守門員",
    "學校午餐",
    "性別主流化",
    "反賄選",
    "遺失物",
    "特教鑑定",
    "就學輔導會委員名單",
    "代理教師",
    "職缺",
    "關主招募",
    "關主錄取",
    "工作人員錄取",
    "複查作業",
    "獎座複刻",
    "獎勵金",
    "授證",
    "說明會",
    "研習",
    "工作坊",
]

# 賽後結果／花絮類公告（若標題同時出現「報名」或「簡章」則仍保留）
POST_EVENT_NOISE_KEYWORDS = [
    "英雄榜",
    "得獎名單",
    "獲獎名單",
    "獲獎隊伍",
    "晉級名單",
    "錄取名單",
    "凱旋歸國",
    "熱鬧開幕",
    "正式揭幕",
    "獎項出爐",
    "獎項揭曉",
    "活動花絮",
    "活動照片",
    "宣傳影片",
    "奪銀",
    "奪大獎",
    "奪金",
    "勇奪",
    "圓滿落幕",
    "企業贊助致謝",
    "參賽通知",
    "試場",
    "選手專區",
    "期末報告作者注意事項",
    "取消辦理國手選拔",
]

# ---- 4. 升學關聯說明 ----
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
        ["科展", "科學展覽", "科學人才培育", "科學探究", "旺宏科學獎"],
        "可能用於個人申請、四技二專甄選備審或特殊選才之研究成果佐證",
    ),
    (
        ["專題", "創意", "發明", "機器人", "程式", "資訊", "實作", "智慧鐵人", "資安"],
        "可作為學習歷程「多元表現」或「專題實作」之競賽紀錄參考",
    ),
    (
        ["奧林匹亞", "國際"],
        "具指標性之競賽經歷，部分校系於特殊選才或書面審查時可能會納入參考",
    ),
    (
        ["美術", "音樂", "舞蹈", "戲劇", "語文", "小論文", "閱讀心得", "英文單字", "英檢", "多益"],
        "可作為學習歷程「多元表現」或相關藝文／語文／語言能力佐證",
    ),
]


def _matched_keywords(text: str, keywords: list[str]) -> list[str]:
    """找出文字中所有命中的關鍵字（大小寫不敏感，保留原始順序）。"""
    lower_text = (text or "").lower()
    return [kw for kw in keywords if kw.lower() in lower_text]


def derive_level_from_levels(levels: list[str] | tuple[str, ...]) -> str:
    """由多選學制陣列推導相容舊版的單一學制字串。"""
    clean = [lv for lv in VALID_LEVELS if lv in (levels or [])]
    if not clean:
        return "未分類"
    if len(clean) == 1:
        return clean[0]
    if set(clean) == {"高中", "高職"}:
        return "高中高職皆可"
    if "國中" in clean:
        return "跨學制"
    return "未分類"


def parse_levels_value(raw) -> list[str]:
    """將 '|' 分隔字串、JSON 字串、list 或舊版 level 字串解析為標準學制陣列。"""
    if isinstance(raw, (list, tuple)):
        items = [str(x).strip() for x in raw]
        return [lv for lv in VALID_LEVELS if lv in items]
    text = str(raw or "").strip()
    if not text:
        return []
    if text.startswith("["):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [lv for lv in VALID_LEVELS if lv in [str(x).strip() for x in parsed]]
        except json.JSONDecodeError:
            pass
    if text == "高中高職皆可":
        return ["高中", "高職"]
    if text in VALID_LEVELS:
        return [text]
    if "|" in text or "、" in text or "," in text:
        parts = [p.strip() for p in re.split(r"[|、,]", text)]
        return [lv for lv in VALID_LEVELS if lv in parts]
    return []


def classify_levels_with_reason(text: str) -> tuple[list[str], str]:
    """判斷競賽適用學制陣列（可含 國中／高中／高職），並回傳判斷依據。"""
    source_text = text or ""

    # 若明確只出現國小（不含國中／高中／高職／青少年組），不歸類為目標學制
    if "國小" in source_text and not any(
        k in source_text for k in ["國中", "國中小", "高中", "高職", "高級中等", "中等學校", "青少年組"]
    ):
        return [], "僅命中國小關鍵字，非國中／高中／高職目標學制"

    b_hits = _matched_keywords(source_text, BOTH_KEYWORDS)
    # 避免「全國高中」「全國高級中等」誤命中「國中」子字串
    text_for_junior = (
        source_text.replace("全國高中", " ")
        .replace("全國高級中等", " ")
        .replace("全國高職", " ")
    )
    j_hits = _matched_keywords(text_for_junior, JUNIOR)

    # 若文本只出現「高中職」，先移除「高中職」再檢查純「高中」關鍵字，避免誤判
    text_for_vg = source_text.replace("高中職", " ")
    v_hits = _matched_keywords(text_for_vg, VOCATIONAL)
    g_hits = _matched_keywords(text_for_vg, GENERAL)

    # 「國中技藝競賽」明確屬國中，不因「技藝競賽」被誤歸為高職
    if "國中技藝" in source_text and "高職" not in source_text and "高級中等" not in source_text:
        v_hits = [k for k in v_hits if k != "技藝競賽"]

    levels: list[str] = []
    reasons: list[str] = []

    if j_hits:
        levels.append("國中")
        reasons.append(f"命中國中關鍵字（{'、'.join(j_hits)}）")
    if b_hits or (v_hits and g_hits):
        if "高中" not in levels:
            levels.append("高中")
        if "高職" not in levels:
            levels.append("高職")
        if b_hits:
            reasons.append(f"命中共通關鍵字（{'、'.join(b_hits)}）")
        if v_hits:
            reasons.append(f"命中高職關鍵字（{'、'.join(v_hits)}）")
        if g_hits:
            reasons.append(f"命中高中關鍵字（{'、'.join(g_hits)}）")
    else:
        if g_hits and "高中" not in levels:
            levels.append("高中")
            reasons.append(f"命中高中關鍵字（{'、'.join(g_hits)}）")
        if v_hits and "高職" not in levels:
            levels.append("高職")
            reasons.append(f"命中高職關鍵字（{'、'.join(v_hits)}）")

    # 保持固定順序：國中、高中、高職
    ordered_levels = [lv for lv in VALID_LEVELS if lv in levels]
    if not ordered_levels:
        return [], "未命中任何國中／高中／高職關鍵字，預設為未分類"
    return ordered_levels, "；".join(reasons)


def classify_with_reason(text: str) -> tuple[str, str]:
    """判斷競賽適用學制（國中/高中/高職/高中高職皆可/跨學制/未分類），並回傳判斷依據。"""
    levels, reason = classify_levels_with_reason(text)
    return derive_level_from_levels(levels), reason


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


def is_electronics_related(text: str) -> str:
    """判斷競賽是否與電子科、電機與電子群、物聯網、嵌入式或程式相關（回傳 '是' 或 '否'）。"""
    return "是" if _matched_keywords(text, ELECTRONICS_KEYWORDS) else "否"


def admission_notes_by_level(text: str, levels: list[str] | None = None) -> dict[str, str]:
    """依適用學制分別產生「國中」與「高中／高職」升學關聯說明。"""
    source_text = text or ""
    target_levels = levels or []
    result = {"junior": "", "senior": ""}

    if "國中" in target_levels or (not target_levels and any(k in source_text for k in JUNIOR)):
        if any(k in source_text for k in ["技藝", "技能", "青少年組"]):
            junior_body = "國中：可能關聯各區免試入學超額比序、技藝優良甄審或特色招生等高中職入學管道，請查詢各區當年度簡章"
        else:
            junior_body = "國中：可能關聯各區免試入學超額比序多元學習表現或特色招生等高中職入學管道，請查詢各區當年度簡章"
        result["junior"] = f"{junior_body}（{DISCLAIMER}）"

    if any(lv in target_levels for lv in ("高中", "高職")) or not target_levels or "國中" not in target_levels:
        notes = [
            note
            for kws, note in ADMISSION_RULES
            if _matched_keywords(source_text, kws)
        ]
        senior_body = "；".join(notes) if notes else "升學關聯性待確認，請依主辦單位與招生委員會公告為準"
        result["senior"] = f"{senior_body}（{DISCLAIMER}）"

    return result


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


def compute_status(deadline: str | None, today: date | None = None) -> str:
    """依截止日期計算競賽狀態：報名中 / 已截止 / 待公告。"""
    if not deadline:
        return "待公告"
    try:
        dl = date.fromisoformat(deadline)
    except ValueError:
        return "待公告"
    today = today or date.today()
    return "報名中" if dl >= today else "已截止"


def is_relevant_announcement(title: str, summary: str = "") -> tuple[bool, str]:
    """過濾爬蟲抓到的公告是否為有效高中職競賽／檢測公告。

    回傳 (是否保留, 過濾說明)，方便除錯與後續調整關鍵字。
    """
    clean_title = (title or "").strip()
    if not clean_title:
        return False, "標題為空"

    # 若明確只針對國小／大專組／社會組（且未提及國中／高中／高職／青少年組），排除
    if ("國小" in clean_title or "大專組" in clean_title or "社會組" in clean_title) and not any(
        k in clean_title for k in ["國中", "國中小", "高中", "高職", "高級中等", "中等學校", "青少年組", "青年組"]
    ):
        return False, "非國中／高中職參賽對象（僅針對國小/大專組/社會組）"

    hard_hits = _matched_keywords(clean_title, HARD_NOISE_KEYWORDS)
    if hard_hits:
        return False, f"排除非競賽行政/維護雜訊（{'、'.join(hard_hits)}）"

    post_hits = _matched_keywords(clean_title, POST_EVENT_NOISE_KEYWORDS)
    if post_hits and not any(k in clean_title for k in ["報名", "簡章", "實施計畫"]):
        return False, f"排除賽後結果/花絮公告（{'、'.join(post_hits)}）"

    check_text = f"{clean_title} {summary or ''}"
    rel_hits = _matched_keywords(check_text, RELEVANT_KEYWORDS)
    if not rel_hits:
        return False, "未命中任何競賽相關關鍵字"

    return True, f"命中競賽關鍵字（{'、'.join(rel_hits)}）"


def normalize_contest_key(title: str) -> str:
    """將公告標題正規化為「競賽核心名稱」，供合併同一競賽的多則公告。"""
    s = (title or "").strip()
    # 去掉前綴標籤如【簡章公告】、【報名訊息】
    s = re.sub(r"【[^】]{1,20}】", " ", s)
    # 去掉開頭或中間的單純年度詞（保留第XX屆）
    s = re.sub(r"(?:1\d{2}|20\d{2})\s*年度?", " ", s)
    # 去掉常見公告動作詞尾與日期描述，保留屆別以便區分不同屆
    s = re.sub(
        r"(?:\d{2,4}[-/.年]\d{1,2}[-/.月]\d{1,2}日?|\d{1,2}月\d{1,2}日).*$",
        "",
        s,
    )
    for phrase in [
        "北中南區",
        "開始報名",
        "即將開放報名",
        "開放報名",
        "報名訊息",
        "簡章公告",
        "實施計畫",
        "計畫公告",
        "補充規定事項公告",
        "國內學生報名作業注意事項",
        "請至文件下載區下載",
        "辦理時程及地點公告",
        "決賽報名系統開放時間",
        "公告",
        "簡章",
        "計畫",
    ]:
        s = s.replace(phrase, " ")
    s = re.sub(r"[^\w\u4e00-\u9fff]+", "", s)
    return s.lower()


def are_similar_contests(title_a: str, title_b: str, threshold: float = 0.78) -> bool:
    """判斷兩則公告標題是否屬於同一競賽（同一屆）的重複或延伸公告。"""
    ka = normalize_contest_key(title_a)
    kb = normalize_contest_key(title_b)
    if not ka or not kb:
        return False
    if ka == kb:
        return True
    # 若屆別或全部數字明顯不同（例如第56屆 vs 第57屆、第1頁 vs 第2頁），不應合併
    nums_a = re.findall(r"\d+", ka)
    nums_b = re.findall(r"\d+", kb)
    if nums_a != nums_b:
        return False
    return SequenceMatcher(None, ka, kb).ratio() >= threshold
