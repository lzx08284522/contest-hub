"""rules.py 單元測試：驗證高中／高職分類、相關性過濾、同競賽合併、狀態計算與免責聲明。"""

from datetime import date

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


def test_is_relevant_announcement_filters_noise():
    assert rules.is_relevant_announcement("【報名訊息】第57屆全國技能競賽北中南區分區技能競賽開始報名")[0] is True
    assert rules.is_relevant_announcement("24屆(2027)智慧鐵人創意競賽開始報名")[0] is True

    # 雜訊與賽後名單應被過濾
    assert rules.is_relevant_announcement("因應機房設備更新，官網暫停服務。")[0] is False
    assert rules.is_relevant_announcement("【公開徵求】全國技能競賽裁判長遴選報名")[0] is False
    assert rules.is_relevant_announcement("【甄選公告】勞動部委託辦理「116年度技能競賽有關工作」案")[0] is False
    assert rules.is_relevant_announcement("【英雄榜】第56屆全國技能競賽英雄榜")[0] is False
    assert rules.is_relevant_announcement("國教署表揚學校午餐輔導團")[0] is False


def test_compute_status_and_electronics_related():
    today = date(2026, 12, 8)
    assert rules.compute_status("2027-01-14", today=today) == "報名中"
    assert rules.compute_status("2026-12-08", today=today) == "報名中"
    assert rules.compute_status("2026-12-07", today=today) == "已截止"
    assert rules.compute_status(None, today=today) == "待公告"

    assert rules.is_electronics_related("全國工業電子技藝競賽與物聯網實作") == "是"
    assert rules.is_electronics_related("全國學生美術比賽書法類") == "否"


def test_are_similar_contests_same_vs_different_edition():
    assert rules.are_similar_contests(
        "【簡章公告】116年第57屆全國技能競賽分區技能競賽簡章",
        "【報名訊息】第57屆全國技能競賽北中南區分區技能競賽115年11月24日上午9時開始報名",
    ) is True
    # 不同屆別不應合併
    assert rules.are_similar_contests(
        "【簡章公告】115年第56屆全國技能競賽分區技能競賽簡章",
        "【簡章公告】116年第57屆全國技能競賽分區技能競賽簡章",
    ) is False

