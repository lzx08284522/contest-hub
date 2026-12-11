# Contest Hub — 下次續接指引 (NEXT_SESSION.md)

## 下一步要執行的具體任務
1. 執行 **Stage H：行事曆及個人化推薦**：
   - 建立網站內建行事曆頁面（`docs/calendar.html` + `docs/calendar.js`：月/週/列表檢視、5 色事件標記、篩選、詳細資料）
   - 建立個人化設定與推薦頁面（`docs/settings.html` + `docs/recommend.js`：LocalStorage 保存設定、推薦理由）
   - 新增 `tests/test_calendar_recommend.py` 並執行 `pytest -v`

## 上一次執行的指令
- `.venv\bin\python.exe -m pytest -v`

## 上一次測試結果
- 46 passed in 3.54s

## 尚未修復的錯誤
- 無

## 需要注意的程式碼位置
- `.gitignore`：確保 `.env`、上傳照片與私人 PDF 不會被提交至 Git。
- `requirements.txt`：後續新增套件時同步更新。
