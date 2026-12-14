/* 全國高中職升學競賽整合網站（靜態前端腳本）
 * 注意：為防止 XSS，所有來自外部網站的資料一律使用 textContent 與安全網址檢查，
 * 不使用 innerHTML 直接插入未跳脫的內容。
 */

(function () {
  "use strict";

  const DATA_URL = "data/contests.json";
  const DISCLAIMER = "僅供參考，請以當年度簡章為準";

  const CATEGORY_BADGES = {
    "技藝/技能": "text-bg-primary",
    "科學展覽": "text-bg-info",
    "程式/資訊": "text-bg-dark",
    "專題/創意": "text-bg-success",
    "檢測/證照": "bg-indigo text-bg-primary",
    "一般競賽": "text-bg-secondary",
  };

  const LEVEL_BADGES = {
    "國中": "bg-info-subtle text-info-emphasis border border-info-subtle",
    "高職": "bg-warning-subtle text-warning-emphasis border border-warning-subtle",
    "高中": "bg-primary-subtle text-primary-emphasis border border-primary-subtle",
    "高中高職皆可": "bg-success-subtle text-success-emphasis border border-success-subtle",
    "跨學制": "bg-success-subtle text-success-emphasis border border-success-subtle",
    "未分類": "bg-light text-secondary border",
  };

  function getItemLevels(item) {
    if (Array.isArray(item.levels) && item.levels.length > 0) {
      return item.levels;
    }
    if (item.level === "高中高職皆可") return ["高中", "高職"];
    if (item.level === "國中" || item.level === "高中" || item.level === "高職") {
      return [item.level];
    }
    return [];
  }

  const STATUS_BADGES = {
    "報名中": "text-bg-success",
    "待公告": "bg-light text-secondary border",
    "已截止": "text-bg-secondary",
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function isSafeHttpUrl(rawUrl) {
    try {
      const parsed = new URL(String(rawUrl));
      return parsed.protocol === "http:" || parsed.protocol === "https:";
    } catch (_err) {
      return false;
    }
  }

  function getTodayIso() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
  }

  function calcDaysLeft(deadlineStr) {
    if (!deadlineStr || !/^\d{4}-\d{2}-\d{2}$/.test(deadlineStr)) return null;
    const todayIso = getTodayIso();
    const [ty, tm, td] = todayIso.split("-").map(Number);
    const [dy, dm, dd] = deadlineStr.split("-").map(Number);
    const todayUtc = Date.UTC(ty, tm - 1, td);
    const dlUtc = Date.UTC(dy, dm - 1, dd);
    return Math.round((dlUtc - todayUtc) / 86400000);
  }

  function resolveStatus(item) {
    const days = calcDaysLeft(item.deadline);
    if (days !== null) {
      return days >= 0 ? "報名中" : "已截止";
    }
    if (item.status === "報名中" || item.status === "已截止" || item.status === "待公告") {
      return item.status;
    }
    return "待公告";
  }

  function getDeadlineBadgeInfo(item) {
    const days = calcDaysLeft(item.deadline);
    if (days === null) {
      return { text: "待公告", cls: STATUS_BADGES["待公告"], days: null };
    }
    if (days > 7) {
      return { text: `尚未截止｜剩餘 ${days} 天`, cls: "text-bg-success", days };
    }
    if (days > 0) {
      return { text: `尚未截止｜倒數 ${days} 天`, cls: "text-bg-warning", days };
    }
    if (days === 0) {
      return { text: "今天截止", cls: "text-bg-danger", days };
    }
    return { text: `已截止 ${Math.abs(days)} 天`, cls: "text-bg-secondary", days };
  }

  function formatGeneratedAt(isoStr) {
    if (!isoStr) return "未記錄";
    const dt = new Date(isoStr);
    if (Number.isNaN(dt.getTime())) return isoStr;
    return dt.toLocaleString("zh-TW", {
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    });
  }

  function buildErrorAlert(message) {
    const box = el("div", "alert alert-danger border-0 shadow-sm");
    box.setAttribute("role", "alert");
    box.appendChild(el("strong", "d-block mb-1", "無法載入競賽資料"));
    box.appendChild(el("p", "mb-1", message));
    box.appendChild(
      el(
        "p",
        "small mb-0 text-muted",
        "提示：若您在本機測試，請勿直接雙擊 HTML（file://），請在專案資料夾執行 python -m http.server --directory docs 8000 後開啟 http://127.0.0.1:8000。"
      )
    );
    return box;
  }

  async function fetchContestsData() {
    const resp = await fetch(DATA_URL, { cache: "no-store" });
    if (!resp.ok) {
      throw new Error(`伺服器回應 HTTP ${resp.status}`);
    }
    const data = await resp.json();
    if (!data || !Array.isArray(data.items)) {
      throw new Error("contests.json 格式不正確");
    }
    return data;
  }

  function createBadgesRow(item) {
    const wrap = el("div", "d-flex flex-wrap gap-1 badge-group");
    const category = item.category || "一般競賽";
    const level = item.level || "未分類";
    const dlInfo = getDeadlineBadgeInfo(item);

    wrap.appendChild(
      el("span", `badge ${CATEGORY_BADGES[category] || "text-bg-secondary"}`, category)
    );
    const itemLevels = getItemLevels(item);
    if (itemLevels.length > 0) {
      itemLevels.forEach((lv) => {
        wrap.appendChild(
          el("span", `badge ${LEVEL_BADGES[lv] || "bg-light text-secondary border"}`, lv)
        );
      });
    } else {
      wrap.appendChild(
        el("span", `badge ${LEVEL_BADGES[level] || "bg-light text-secondary border"}`, level)
      );
    }
    if (item.electronics_related === "是") {
      wrap.appendChild(
        el(
          "span",
          "badge bg-info-subtle text-info-emphasis border border-info-subtle",
          "電子科相關"
        )
      );
    }
    wrap.appendChild(el("span", `badge ${dlInfo.cls}`, dlInfo.text));
    return wrap;
  }

  function createAdmissionText(admissionStr) {
    const text = admissionStr || "升學關聯性待確認，請依主辦單位與招生委員會公告為準";
    if (text.includes(DISCLAIMER)) return text;
    return `${text}（${DISCLAIMER}）`;
  }

  function buildSingleIcsContent(item) {
    if (!item.deadline || !/^\d{4}-\d{2}-\d{2}$/.test(item.deadline)) {
      return null;
    }
    const [y, m, d] = item.deadline.split("-").map(Number);
    const startStr = `${y}${String(m).padStart(2, "0")}${String(d).padStart(2, "0")}`;
    const endDate = new Date(Date.UTC(y, m - 1, d + 1));
    const endStr = `${endDate.getUTCFullYear()}${String(endDate.getUTCMonth() + 1).padStart(2, "0")}${String(endDate.getUTCDate()).padStart(2, "0")}`;

    const esc = (s) =>
      String(s || "")
        .replace(/\\/g, "\\\\")
        .replace(/\r?\n/g, "\\n")
        .replace(/,/g, "\\,")
        .replace(/;/g, "\\;");

    const nowStamp = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z";
    const safeUrl = isSafeHttpUrl(item.url) ? item.url : "";
    const desc = [
      `主辦單位：${item.organizer || "未標註"}`,
      `適用學制：${item.level || "未分類"}（${item.category || "一般競賽"}）`,
      `升學關聯：${createAdmissionText(item.admission)}`,
      safeUrl ? `原始連結：${safeUrl}` : "",
    ]
      .filter(Boolean)
      .join("\n");

    const lines = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//ContestHub//Static Web//ZH",
      "CALSCALE:GREGORIAN",
      "BEGIN:VEVENT",
      `UID:contest-item-${item.id || startStr}@contest-hub`,
      `DTSTAMP:${nowStamp}`,
      `DTSTART;VALUE=DATE:${startStr}`,
      `DTEND;VALUE=DATE:${endStr}`,
      `SUMMARY:${esc("[截止] " + (item.title || "競賽截止"))}`,
      `DESCRIPTION:${esc(desc)}`,
      safeUrl ? `URL:${esc(safeUrl)}` : "",
      "BEGIN:VALARM",
      "ACTION:DISPLAY",
      `DESCRIPTION:${esc((item.title || "競賽") + " 將於 7 天後截止")}`,
      "TRIGGER:-P7D",
      "END:VALARM",
      "BEGIN:VALARM",
      "ACTION:DISPLAY",
      `DESCRIPTION:${esc((item.title || "競賽") + " 將於明天截止")}`,
      "TRIGGER:-P1D",
      "END:VALARM",
      "END:VEVENT",
      "END:VCALENDAR",
    ].filter(Boolean);

    return lines.join("\r\n") + "\r\n";
  }

  function downloadSingleIcs(item) {
    const content = buildSingleIcsContent(item);
    if (!content) return;
    const blob = new Blob([content], { type: "text/calendar;charset=utf-8" });
    const blobUrl = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = blobUrl;
    link.download = `contest-${item.id || "event"}.ics`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(blobUrl), 1000);
  }

  function statusOrderWeight(st) {
    if (st === "報名中") return 0;
    if (st === "待公告") return 1;
    return 2; // 已截止
  }

  // ---- 列表頁邏輯 ----
  async function initIndexPage() {
    const statusArea = document.getElementById("statusArea");
    const listEl = document.getElementById("contestList");
    const totalEl = document.getElementById("totalCount");
    const openEl = document.getElementById("openCount");
    const pendingEl = document.getElementById("pendingCount");
    const countEl = document.getElementById("resultCount");
    const genEl = document.getElementById("generatedAt");

    const levelEl = document.getElementById("levelFilter");
    const categoryEl = document.getElementById("categoryFilter");
    const statusFilterEl = document.getElementById("statusFilter");
    const sortEl = document.getElementById("sortSelect");
    const searchEl = document.getElementById("searchInput");
    const upcomingEl = document.getElementById("upcomingOnly");
    const electronicsEl = document.getElementById("electronicsOnly");
    const resetEl = document.getElementById("resetBtn");

    let allItems = [];
    try {
      const data = await fetchContestsData();
      allItems = data.items.map((it) => Object.assign({}, it, { _status: resolveStatus(it) }));
      genEl.textContent = formatGeneratedAt(data.generated_at);
      statusArea.replaceChildren();
    } catch (err) {
      genEl.textContent = "載入失敗";
      statusArea.replaceChildren(buildErrorAlert(err.message));
      return;
    }

    // 頂部統計：共幾筆、報名中幾筆、待公告幾筆
    totalEl.textContent = String(allItems.length);
    openEl.textContent = String(allItems.filter((it) => it._status === "報名中").length);
    pendingEl.textContent = String(allItems.filter((it) => it._status === "待公告").length);

    // 動態填入類別選項
    const categories = Array.from(
      new Set(allItems.map((it) => it.category || "一般競賽"))
    ).sort();
    categories.forEach((cat) => {
      const opt = el("option", "", cat);
      opt.value = cat;
      categoryEl.appendChild(opt);
    });

    const tabButtons = document.querySelectorAll("#levelTabs [data-level]");
    const tabCountAll = document.getElementById("tabCountAll");
    const tabCountJunior = document.getElementById("tabCountJunior");
    const tabCountSenior = document.getElementById("tabCountSenior");
    const tabCountVocational = document.getElementById("tabCountVocational");
    if (tabCountAll) {
      const openAll = allItems.filter((it) => it._status === "報名中").length;
      tabCountAll.textContent = `${allItems.length}（尚未截止 ${openAll}）`;
    }
    if (tabCountJunior) {
      const jrItems = allItems.filter((it) => getItemLevels(it).includes("國中"));
      const openJr = jrItems.filter((it) => it._status === "報名中").length;
      tabCountJunior.textContent = `${jrItems.length}（尚未截止 ${openJr}）`;
    }
    if (tabCountSenior) {
      const srItems = allItems.filter((it) => getItemLevels(it).includes("高中"));
      const openSr = srItems.filter((it) => it._status === "報名中").length;
      tabCountSenior.textContent = `${srItems.length}（尚未截止 ${openSr}）`;
    }
    if (tabCountVocational) {
      const vocItems = allItems.filter((it) => getItemLevels(it).includes("高職"));
      const openVoc = vocItems.filter((it) => it._status === "報名中").length;
      tabCountVocational.textContent = `${vocItems.length}（尚未截止 ${openVoc}）`;
    }

    function syncLevelTabs() {
      const current = levelEl.value;
      tabButtons.forEach((btn) => {
        const isActive = (btn.dataset.level || "") === current;
        btn.classList.toggle("active", isActive);
      });
    }

    tabButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        levelEl.value = btn.dataset.level || "";
        syncLevelTabs();
        renderList();
      });
    });

    function renderList() {
      const lv = levelEl.value;
      const cat = categoryEl.value;
      const st = statusFilterEl.value;
      const sort = sortEl.value;
      const q = searchEl.value.trim().toLowerCase();
      const onlyOpen = upcomingEl.checked;
      const onlyElectronics = electronicsEl.checked;

      let filtered = allItems.filter((item) => {
        if (lv) {
          const itemLevels = getItemLevels(item);
          if (!itemLevels.includes(lv) && item.level !== lv) return false;
        }
        if (cat && (item.category || "一般競賽") !== cat) return false;
        if (st && item._status !== st) return false;
        if (onlyOpen && item._status !== "報名中") return false;
        if (onlyElectronics && item.electronics_related !== "是") return false;
        if (q) {
          const hay = `${item.title || ""} ${item.organizer || ""} ${item.summary || ""} ${item.eligibility || ""}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      filtered = filtered.slice().sort((a, b) => {
        if (sort === "deadline_desc") {
          if (!a.deadline && !b.deadline) return (a.id || 0) - (b.id || 0);
          if (!a.deadline) return 1;
          if (!b.deadline) return -1;
          return b.deadline.localeCompare(a.deadline);
        }
        if (sort === "newest") {
          const pa = a.published_at || "";
          const pb = b.published_at || "";
          if (pa !== pb) return pb.localeCompare(pa);
          return (b.id || 0) - (a.id || 0);
        }
        // 預設：報名中（依截止日由近到遠）→ 待公告 → 已截止
        const wa = statusOrderWeight(a._status);
        const wb = statusOrderWeight(b._status);
        if (wa !== wb) return wa - wb;
        if (a.deadline && b.deadline) {
          return a._status === "已截止"
            ? b.deadline.localeCompare(a.deadline)
            : a.deadline.localeCompare(b.deadline);
        }
        return (b.published_at || "").localeCompare(a.published_at || "") || (a.id || 0) - (b.id || 0);
      });

      countEl.textContent = String(filtered.length);
      listEl.replaceChildren();

      if (filtered.length === 0) {
        const empty = el("div", "card card-body border-0 shadow-sm text-center py-5");
        empty.appendChild(el("p", "text-muted mb-2", "目前沒有符合篩選條件的競賽資料。"));
        const btn = el("button", "btn btn-sm btn-outline-secondary mx-auto", "清除篩選條件");
        btn.type = "button";
        btn.addEventListener("click", () => resetEl.click());
        empty.appendChild(btn);
        listEl.appendChild(empty);
        return;
      }

      const frag = document.createDocumentFragment();
      filtered.forEach((item) => {
        const card = el("article", "card contest-card mb-3 border-0 shadow-sm");
        const body = el("div", "card-body");

        const header = el(
          "div",
          "d-flex flex-column flex-md-row justify-content-between align-items-start gap-2 mb-2"
        );
        const h2 = el("h2", "h5 mb-0");
        const titleLink = el("a", "text-decoration-none link-dark fw-semibold", item.title || "未命名競賽");
        titleLink.href = `contest.html?id=${encodeURIComponent(item.id)}`;
        h2.appendChild(titleLink);
        header.appendChild(h2);
        header.appendChild(createBadgesRow(item));
        body.appendChild(header);

        const meta = el("div", "text-muted small d-flex flex-wrap gap-3 mb-2");
        meta.appendChild(el("span", "", `主辦：${item.organizer || "未標註"}`));

        const dlWrap = el("span");
        dlWrap.appendChild(document.createTextNode("截止日："));
        dlWrap.appendChild(el("strong", "", item.deadline || "待公告"));
        meta.appendChild(dlWrap);

        if (item.typical_month) {
          meta.appendChild(el("span", "", `常見時程：${item.typical_month}`));
        }
        if (item.published_at) {
          meta.appendChild(el("span", "", `公告日：${item.published_at}`));
        }
        body.appendChild(meta);

        if (item._status === "待公告") {
          body.appendChild(
            el("p", "small text-primary mb-2", "官網尚未公告當年度日期，請定期查看官網。")
          );
        } else if (item.deadline && item.deadline_source === "auto") {
          body.appendChild(
            el("p", "small text-warning-emphasis mb-2", "※ 截止日為自動擷取，請以官網為準")
          );
        }

        if (item.summary) {
          body.appendChild(el("p", "small text-secondary summary-text mb-2", item.summary));
        }

        const admP = el("p", "small mb-2");
        admP.appendChild(el("strong", "", "升學關聯："));
        admP.appendChild(document.createTextNode(createAdmissionText(item.admission)));
        body.appendChild(admP);

        const actions = el("div", "d-flex flex-wrap gap-2");
        const detailBtn = el("a", "btn btn-sm btn-outline-primary", "查看詳細內容");
        detailBtn.href = `contest.html?id=${encodeURIComponent(item.id)}`;
        actions.appendChild(detailBtn);

        if (isSafeHttpUrl(item.url)) {
          const extBtn = el("a", "btn btn-sm btn-outline-secondary", "前往官網連結 ↗");
          extBtn.href = item.url;
          extBtn.target = "_blank";
          extBtn.rel = "noopener noreferrer";
          actions.appendChild(extBtn);
          const save = el("button", "btn btn-sm btn-outline-primary", "收藏");
          Object.assign(save.dataset, {save:item.url, title:item.title, deadline:item.deadline || ""});
          window.bindFavorite(save);
          actions.appendChild(save);
        }

        body.appendChild(actions);
        card.appendChild(body);
        frag.appendChild(card);
      });

      listEl.appendChild(frag);
    }

    [levelEl, categoryEl, statusFilterEl, sortEl, upcomingEl, electronicsEl].forEach((node) => {
      node.addEventListener("change", () => {
        syncLevelTabs();
        renderList();
      });
    });
    searchEl.addEventListener("input", renderList);
    resetEl.addEventListener("click", () => {
      levelEl.value = "";
      categoryEl.value = "";
      statusFilterEl.value = "";
      sortEl.value = "deadline_asc";
      searchEl.value = "";
      upcomingEl.checked = false;
      electronicsEl.checked = false;
      syncLevelTabs();
      renderList();
    });

    // 訂閱日曆一鍵複製網址
    document.querySelectorAll(".copy-ics-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const rel = btn.getAttribute("data-ics");
        if (!rel) return;
        const absUrl = new URL(rel, window.location.href).href;
        try {
          await navigator.clipboard.writeText(absUrl);
          const orig = btn.textContent;
          btn.textContent = "已複製！";
          setTimeout(() => {
            btn.textContent = orig;
          }, 1500);
        } catch (_err) {
          window.prompt("請手動複製訂閱網址：", absUrl);
        }
      });
    });

    // 資料新鮮度狀態載入
    loadFreshnessStatus();

    syncLevelTabs();
    renderList();
  }

  async function loadFreshnessStatus() {
    const listNode = document.getElementById("freshnessList");
    const updatedNode = document.getElementById("statusUpdatedAt");
    if (!listNode) return;
    try {
      const resp = await fetch("data/status.json", { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const statusData = await resp.json();
      if (updatedNode) {
        updatedNode.textContent = `最近檢查：${formatGeneratedAt(statusData.updated_at)}`;
      }
      const sources = Array.isArray(statusData.sources) ? statusData.sources : [];
      if (sources.length === 0) {
        listNode.textContent = "尚無來源狀態紀錄。";
        return;
      }
      const nowMs = Date.now();
      const threeDaysMs = 3 * 86400000;
      const ul = el("ul", "list-unstyled mb-0 row g-2");
      sources.forEach((src) => {
        const li = el("li", "col-12 col-md-6");
        const box = el("div", "border rounded px-2 py-1 bg-light d-flex justify-content-between align-items-center gap-2");
        const left = el("div", "text-truncate");
        left.appendChild(el("span", "fw-semibold", src.name || "未命名來源"));
        const lastOkMs = src.last_success_at ? Date.parse(src.last_success_at) : NaN;
        const isStale = Number.isNaN(lastOkMs) || (nowMs - lastOkMs) > threeDaysMs;
        const badgeCls = src.last_result === "success" && !isStale
          ? "badge text-bg-success"
          : isStale
            ? "badge text-bg-warning"
            : "badge text-bg-danger";
        const badgeTxt = src.last_result === "success" && !isStale
          ? `正常（${src.item_count || 0} 筆）`
          : isStale
            ? "超過 3 天未成功"
            : "最近失敗";
        box.appendChild(left);
        box.appendChild(el("span", badgeCls, badgeTxt));
        li.appendChild(box);
        ul.appendChild(li);
      });
      listNode.replaceChildren(ul);
    } catch (_err) {
      if (updatedNode) updatedNode.textContent = "尚無紀錄";
      listNode.textContent = "尚未產生 data/status.json（將於下次爬蟲執行後顯示）。";
    }
  }

  // ---- 詳細頁邏輯 ----
  async function initDetailPage() {
    const container = document.getElementById("detailContainer");
    const genEl = document.getElementById("generatedAt");
    const params = new URLSearchParams(window.location.search);
    const idParam = params.get("id");

    let data;
    try {
      data = await fetchContestsData();
      genEl.textContent = formatGeneratedAt(data.generated_at);
    } catch (err) {
      genEl.textContent = "載入失敗";
      container.replaceChildren(buildErrorAlert(err.message));
      return;
    }

    const item = data.items.find((it) => String(it.id) === String(idParam));
    if (!item) {
      const notFound = el("div", "card card-body border-0 shadow-sm text-center py-5");
      notFound.appendChild(el("h1", "h4 mb-2", "找不到指定的競賽資料"));
      notFound.appendChild(el("p", "text-muted mb-3", "網址參數缺少或資料編號不存在。"));
      const back = el("a", "btn btn-primary btn-sm mx-auto", "回到競賽列表");
      back.href = "index.html";
      notFound.appendChild(back);
      container.replaceChildren(notFound);
      return;
    }

    item._status = resolveStatus(item);
    document.title = `${item.title} - 全國高中職升學競賽整合網站`;

    const card = el("div", "card border-0 shadow-sm");
    const body = el("div", "card-body p-3 p-md-4");

    const badges = createBadgesRow(item);
    badges.classList.add("mb-3");
    body.appendChild(badges);

    body.appendChild(el("h1", "h4 mb-3", item.title));

    const infoGrid = el("div", "row g-2 small text-muted bg-light rounded p-3 mb-3");
    const fields = [
      ["主辦單位", item.organizer || "未標註"],
      ["資料來源", item.source || "未記錄"],
      [
        "報名／競賽截止日",
        item.deadline
          ? `${item.deadline}${item.deadline_source === "auto" ? "（截止日為自動擷取，請以官網為準）" : item.deadline_source === "manual" ? "（人工整理）" : ""}`
          : "官網尚未公告當年度日期，請定期查看",
      ],
      ["官方公告日", item.published_at || "未記錄"],
      ["常見舉辦／報名月份", item.typical_month || "視當年度簡章而定"],
      ["參賽對象", item.eligibility || item.level || "請見官方簡章"],
      ["適用地區／免試區域備註", item.region_note || "全國／依各區當年度簡章為準"],
    ];
    fields.forEach(([label, val]) => {
      const col = el("div", "col-12 col-md-6");
      col.appendChild(el("strong", "", `${label}：`));
      col.appendChild(document.createTextNode(val));
      infoGrid.appendChild(col);
    });
    body.appendChild(infoGrid);

    const summarySec = el("div", "mb-4");
    summarySec.appendChild(el("h2", "h6 fw-bold", "競賽摘要"));
    summarySec.appendChild(
      el(
        "p",
        "mb-0 text-body summary-text",
        item.summary || "（尚無摘要，請點選下方原始連結查看官方簡章）"
      )
    );
    body.appendChild(summarySec);

    const admBox = el("div", "alert alert-warning border-0 mb-4");
    admBox.setAttribute("role", "note");
    admBox.appendChild(el("h2", "h6 fw-bold mb-2", "升學關聯說明"));
    const itemLevels = getItemLevels(item);
    let hasSegmented = false;
    if (itemLevels.includes("國中") && item.admission_junior) {
      const pJr = el("p", "mb-1");
      pJr.appendChild(el("strong", "", "【國中升學方向】"));
      pJr.appendChild(document.createTextNode(createAdmissionText(item.admission_junior)));
      admBox.appendChild(pJr);
      hasSegmented = true;
    }
    if ((itemLevels.includes("高中") || itemLevels.includes("高職")) && item.admission_senior) {
      const pSr = el("p", "mb-1");
      pSr.appendChild(el("strong", "", "【高中／高職升學方向】"));
      pSr.appendChild(document.createTextNode(createAdmissionText(item.admission_senior)));
      admBox.appendChild(pSr);
      hasSegmented = true;
    }
    if (!hasSegmented) {
      admBox.appendChild(el("p", "mb-1", createAdmissionText(item.admission)));
    }
    admBox.appendChild(el("div", "small text-danger fw-semibold", DISCLAIMER));
    body.appendChild(admBox);

    const reasonBox = el("div", "bg-light rounded p-3 mb-4 small");
    reasonBox.appendChild(el("strong", "d-block mb-1", "系統分類判斷依據（除錯資訊）："));
    reasonBox.appendChild(el("span", "text-muted", item.level_reason || "無記錄"));
    body.appendChild(reasonBox);

    const actions = el("div", "d-flex flex-wrap gap-2");
    if (isSafeHttpUrl(item.url)) {
      const extBtn = el("a", "btn btn-primary", "前往官方原始網頁 ↗");
      extBtn.href = item.url;
      extBtn.target = "_blank";
      extBtn.rel = "noopener noreferrer";
      actions.appendChild(extBtn);
    }

    if (item.deadline && /^\d{4}-\d{2}-\d{2}$/.test(item.deadline)) {
      const calBtn = el("button", "btn btn-outline-success", "📅 加入日曆 (.ics)");
      calBtn.type = "button";
      calBtn.addEventListener("click", () => downloadSingleIcs(item));
      actions.appendChild(calBtn);
    } else {
      const calBtn = el("button", "btn btn-outline-secondary", "尚無截止日，無法加入日曆");
      calBtn.type = "button";
      calBtn.disabled = true;
      actions.appendChild(calBtn);
    }

    const backBtn = el("a", "btn btn-outline-secondary", "回到列表");
    backBtn.href = "index.html";
    actions.appendChild(backBtn);

    body.appendChild(actions);
    card.appendChild(body);
    container.replaceChildren(card);
  }

  document.addEventListener("DOMContentLoaded", () => {
    const page = document.body.dataset.page;
    if (page === "index") {
      initIndexPage();
    } else if (page === "detail") {
      initDetailPage();
    }
  });
})();
