"""rules.py 單元測試：驗證高中／高職分類、判斷依據與升學關聯免責聲明。"""

import rules


def test_classify_vocational_with_reason():
    level, reason = rules.classify_with_reason("115學年度全國高級中等學校工業類技藝競賽")
    assert level == "高職"
    assert "技藝競賽" in reason


def test_classify_general_with_reason():
    level, reason = rules.classify_with_reason("全國高中學科能力競賽數學科")
    assert level == "高中"
    assert "高中" in reason


def test_classify_both_for_gaozhongzhi_keyword():
    level, reason = rules.classify_with_reason("全國高中職科展暨創意競賽")
    assert level == "高中高職皆可"
    assert "高中職" in reason


def test_classify_both_for_apcs():
    level, reason = rules.classify_with_reason("「2027年01月10日檢測」即將開放報名 國立臺灣師範大學（APCS 執行單位）")
    assert level == "高中高職皆可"
    assert "APCS" in reason


def test_classify_unclassified():
    level, reason = rules.classify_with_reason("校外社區繪畫比賽")
    assert level == "未分類"
    assert "未命中" in reason


def test_classify_category():
    assert rules.classify_category("第57屆全國技能競賽") == "技藝/技能"
    assert rules.classify_category("第66屆全國科展") == "科學展覽"
    assert rules.classify_category("APCS 程式設計檢測") == "程式/資訊"
    assert rules.classify_category("全國專題實作及創意競賽") == "專題/創意"
    assert rules.classify_category("閱讀心得寫作活動") == "一般競賽"


def test_admission_notes_always_has_disclaimer():
    for text in [
        "全國技能競賽",
        "全國中小學科學展覽會",
        "APCS 大學程式設計先修檢測",
        "完全無關的文字",
    ]:
        note = rules.admission_notes(text)
        assert rules.DISCLAIMER in note
        assert "保證" not in note
