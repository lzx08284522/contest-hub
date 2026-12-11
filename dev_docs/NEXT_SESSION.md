# Contest Hub — 下次續接指引 (NEXT_SESSION.md)

## 下一步要執行的具體任務
1. 執行 **Stage G：AI 競賽資料分析 (`parsers/` + `db.py` Migration)**：
   - 擴充 `db.py` Migration（保留現有資料，新增多階段日期、資格、費用、升學等級 A/B/C/D、驗證狀態等欄位）
   - 建立 `parsers/html_parser.py`、`parsers/pdf_parser.py`、`parsers/contest_analyzer.py`
   - 新增 `tests/test_parsers.py` 並執行 `pytest -v`

## 上一次執行的指令
- `.venv\bin\python.exe -m pytest -v`

## 上一次測試結果
- 40 passed in 1.47s

## 尚未修復的錯誤
- 無

## 需要注意的程式碼位置
- `.gitignore`：確保 `.env`、上傳照片與私人 PDF 不會被提交至 Git。
- `requirements.txt`：後續新增套件時同步更新。
