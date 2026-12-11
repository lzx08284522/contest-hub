# Contest Hub — 官方資料來源清單 (SOURCES.md)

## 既有固定爬蟲來源 (`crawler.py`)
1. 勞動部技能檢定中心－競賽最新消息 (`wdasec.gov.tw`) — 合規（無 robots.txt，政府資料開放宣告）
2. 全國高級中等學校技藝競賽－工業類／商業類 (`sci-me.k12ea.gov.tw`) — 合規（robots.txt 允許）
3. 國立臺灣科學教育館－科展資訊管理系統 (`twsf.ntsec.gov.tw`) — 合規（政府資料開放宣告）
4. APCS 大學程式設計先修檢測 (`apcs.csie.ntnu.edu.tw`) — 合規（robots.txt 允許 `/index.php/news/`）
5. 智慧鐵人創意競賽 (`ironman.creativity.edu.tw`) — 合規（robots.txt 允許）
6. 資安技能金盾獎 (`csc.nics.nat.gov.tw`) — 合規
7. 全國學生音樂比賽 (`web.arte.gov.tw/music/`) — 合規
8. 全國學生美術比賽 (`web.arte.gov.tw/NSAC/`) — 合規
9. 教育部國教署即時新聞 (`www.k12ea.gov.tw`) — 合規（遵守 `Crawl-delay: 120`）

## 改用目錄/人工追蹤來源 (`data/catalog.csv` / `data/manual.csv`)
- 中學生網站 (`shs.edu.tw`)：`robots.txt` 禁止爬取 (`Disallow: /`)，不爬取。
- 技術型高中群科課程推動工作圈 (`vtedu.k12ea.gov.tw`)：前端 JS 動態載入，以目錄/人工追蹤。

## Stage F 動態探索來源
- 待 Stage F 建立 `discovery/source_registry.py` 後持續更新。
