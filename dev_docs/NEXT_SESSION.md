# Contest Hub — 下次續接指引 (NEXT_SESSION.md)

## 下一步要執行的具體任務
1. 執行 **Stage J：UI 與系統整合**：
   - 建立 PWA `docs/manifest.json` 與 `docs/sw.js`（排除快取敏感照片、心得與私人 PDF）
   - 在 `docs/index.html` 加入深色/淺色模式切換與統一導覽連結（行事曆、個人設定、PWA 註冊）
   - 在 `app.py` 新增受權限與頻率限制的手動更新端點 `/api/admin/refresh`
   - 新增 `tests/test_ui_integration.py` 並執行 `pytest -v`

## 上一次執行的指令
- `.venv\bin\python.exe -m pytest -v`

## 上一次測試結果
- 50 passed in 5.81s

## 尚未修復的錯誤
- 無

## 需要注意的程式碼位置
- `.gitignore`：確保 `.env`、上傳照片與私人 PDF 不會被提交至 Git。
- `requirements.txt`：後續新增套件時同步更新。
