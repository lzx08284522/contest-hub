# 116 學年度招生覆蓋 2026-12-15

四技二專特殊選才僅收技職特才及實驗教育組。以下為 PDF 頁次，印刷頁及名額見 /api/v1/admissions。上傳時間不能用來判斷是否仍可報名。

- [技專聯招會分則](https://www.jctv.ntut.edu.tw/downloads/116/s42/116_s42_general_regulations2.pdf) 已核對雲科資工 7、北科電子 44、北科資工 45、虎科光電 96、虎科資工 97、虎科電子 99、澎科資工 113。
- [淡江特殊選才](https://adms.az.tku.edu.tw/File/Userfiles/0000000093/files/116特殊選才招生簡章(FINAL).pdf#page=20) 僅資訊工程學系一般組。全英語學士班未列入。
- 上述以外校系及組別皆未收錄，包含臺大、清大、臺科大各系。四技二專甄選入學、技優甄審、大學申請入學各 0 組。未建立全國分母，不能換算全國百分比。

在根目錄執行 python -m discovery.admissions 會檢查 robots 並讀取聯招 PDF，也可傳入已下載的同版 PDF。首輪 287 個符合特定表格格式的候選頁面，輸出 .ai_cache/trace-watch/admission-review.json。只解析書審 100% 且欄位可辨識的表格，欄位空白保持未知。變更年度前需調整來源、民國年與版面，核對印刷頁、志願代碼、資格原文及評分再納入 s42.json。未自動發布。

既有 workflow 每日 UTC 23 時執行輪替爬蟲及 discovery.trace_watch。獨立 health.json 和 review.json 在 .ai_cache/trace-watch 下。本機需開機並執行才會更新。CI 尚未部署，若無歷史快照只能比對內建證據和固定摘要。
