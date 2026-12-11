# Contest Hub — 下次續接指引 (NEXT_SESSION.md)

## 下一步要執行的具體任務
1. 執行 **Stage F：AI 主動搜尋全台競賽 (`discovery/`)**：
   - `discovery/query_builder.py`
   - `discovery/search_provider.py`
   - `discovery/source_registry.py`
   - `discovery/source_validator.py`
   - `discovery/discover.py`
   - `tests/test_discovery.py`

## 上一次執行的指令
- `.venv\bin\python.exe -m pytest -v`

## 上一次測試結果
- 37 passed in 1.37s

## 尚未修復的錯誤
- 無

## 需要注意的程式碼位置
- `.gitignore`：確保 `.env`、上傳照片與私人 PDF 不會被提交至 Git。
- `requirements.txt`：後續新增套件時同步更新。
