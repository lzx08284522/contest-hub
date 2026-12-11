# Contest Hub — 下次續接指引 (NEXT_SESSION.md)

## 下一步要執行的具體任務
1. 執行 **Stage I：AI 學習歷程 PDF 產生器 (`portfolio/` + `/portfolio`)**：
   - 建立 `portfolio/` 模組（`image_analyzer.py`、`content_generator.py`、`layout_engine.py`、`image_optimizer.py`、`pdf_renderer.py`、`pdf_optimizer.py`）
   - 建立 3 種版型模板（科技工程風、極簡風、正式學術風）
   - 新增 Flask `/portfolio` 路由、上傳/預覽/下載與暫存檔清理
   - 新增 `tests/test_portfolio.py` 並執行 `pytest -v`

## 上一次執行的指令
- `.venv\bin\python.exe -m pytest -v`

## 上一次測試結果
- 48 passed in 4.40s

## 尚未修復的錯誤
- 無

## 需要注意的程式碼位置
- `.gitignore`：確保 `.env`、上傳照片與私人 PDF 不會被提交至 Git。
- `requirements.txt`：後續新增套件時同步更新。
