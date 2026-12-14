(() => {
  const DEFS = [
    ["registration_start", "#0d6efd", "報名開始"], ["deadline", "#dc3545", "報名截止"],
    ["submission_deadline", "#ffc107", "作品繳交"], ["competition_date", "#198754", "正式比賽"],
    ["preliminary_date", "#6f42c1", "初賽"], ["semifinal_date", "#6f42c1", "複賽"], ["final_date", "#6f42c1", "決賽"],
  ];
  let allEvents = [], view = "month", anchor = new Date();
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s || "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));

  function toEvents(items) {
    const out = [];
    for (const c of items) {
      for (const [f, color, label] of DEFS) {
        const dt = c[f];
        if (!dt || typeof dt !== "string" || dt.length < 10) continue;
        out.push({
          date: dt.slice(0, 10), title: c.title || "", label, color,
          level: c.level || "未分類", levels: Array.isArray(c.levels) ? c.levels : [],
          category: c.category || "一般競賽", organizer: c.organizer || "",
          summary: c.summary || "", url: c.registration_url || c.url || "#",
        });
      }
    }
    return out.sort((a, b) => a.date.localeCompare(b.date));
  }

  function filtered() {
    const lv = $("calLevel").value, cat = $("calCategory").value, kw = $("calKeyword").value.trim().toLowerCase();
    return allEvents.filter((e) => {
      if (lv && !(e.levels.length ? e.levels.includes(lv) : e.level.includes(lv))) return false;
      if (cat && e.category !== cat) return false;
      if (kw && !`${e.title} ${e.organizer} ${e.summary}`.toLowerCase().includes(kw)) return false;
      return true;
    });
  }

  function openModal(ev) {
    $("modalTitle").textContent = `[${ev.label}] ${ev.title}`;
    $("modalBody").innerHTML = `<p><strong>日期：</strong>${esc(ev.date)}</p><p><strong>學制/類別：</strong>${esc(ev.level)} / ${esc(ev.category)}</p><p><strong>主辦：</strong>${esc(ev.organizer || "未提供")}</p><p class="small text-muted">${esc(ev.summary || "請見官方簡章。")}</p>`;
    $("modalLink").href = ev.url;
    if (window.bootstrap) bootstrap.Modal.getOrCreateInstance($("eventModal")).show();
    else {
      const modal = $("eventModal");
      modal.style.display = "block";
      modal.querySelectorAll("[data-bs-dismiss]").forEach(b => b.onclick = () => modal.style.display = "none");
      modal.scrollIntoView();
    }
  }

  function render() {
    const evs = filtered(), box = $("calendarContainer"), titleEl = $("calendarTitle");
    const y = anchor.getFullYear(), m = anchor.getMonth();
    const bind = () => box.querySelectorAll("[data-i]").forEach((el) => el.addEventListener("click", () => openModal(evs[Number(el.dataset.i)])));

    if (view === "list") {
      titleEl.textContent = `全部已確認行程（共 ${evs.length} 筆）`;
      box.innerHTML = evs.length
        ? `<div class="list-group">${evs.map((e, i) => `<button type="button" class="list-group-item list-group-item-action d-flex justify-content-between" data-i="${i}"><span><span class="badge me-2" style="background:${e.color}">${esc(e.label)}</span>${esc(e.title)}</span><span class="small text-muted">${esc(e.date)}</span></button>`).join("")}</div>`
        : `<div class="alert alert-info">目前沒有符合條件的已確認行程。</div>`;
      return bind();
    }

    if (view === "week") {
      const start = new Date(anchor); start.setDate(start.getDate() - start.getDay());
      const days = Array.from({ length: 7 }, (_, i) => { const d = new Date(start); d.setDate(start.getDate() + i); return d.toLocaleDateString("sv-SE"); });
      titleEl.textContent = `週檢視：${days[0]} ～ ${days[6]}`;
      box.innerHTML = `<div class="row g-2">${days.map((ds) => {
        const items = evs.map((e, i) => [e, i]).filter(([e]) => e.date === ds);
        return `<div class="col-md"><div class="card h-100"><div class="card-header small fw-bold">${ds}</div><div class="card-body p-2 d-flex flex-column gap-1">${items.map(([e, i]) => `<button class="btn btn-sm text-start text-white" style="background:${e.color}" data-i="${i}">${esc(e.title)}</button>`).join("") || '<span class="text-muted small">無</span>'}</div></div></div>`;
      }).join("")}</div>`;
      return bind();
    }

    titleEl.textContent = `${y} 年 ${m + 1} 月`;
    const first = new Date(y, m, 1).getDay(), total = new Date(y, m + 1, 0).getDate();
    let html = `<div class="table-responsive"><table class="table table-bordered bg-white"><thead><tr class="text-center"><th>日</th><th>一</th><th>二</th><th>三</th><th>四</th><th>五</th><th>六</th></tr></thead><tbody><tr>`;
    for (let i = 0; i < first; i++) html += `<td class="bg-light"></td>`;
    for (let d = 1; d <= total; d++) {
      if ((first + d - 1) % 7 === 0 && d !== 1) html += `</tr><tr>`;
      const ds = `${y}-${String(m + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
      const items = evs.map((e, i) => [e, i]).filter(([e]) => e.date === ds);
      html += `<td style="min-width:110px;height:90px;vertical-align:top"><div class="small fw-bold mb-1">${d}</div>${items.map(([e, i]) => `<div class="badge d-block text-truncate mb-1 text-start" style="background:${e.color};cursor:pointer" data-i="${i}">${esc(e.title)}</div>`).join("")}</td>`;
    }
    box.innerHTML = html + `</tr></tbody></table></div>`;
    bind();
  }

  document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll("[data-view]").forEach((x) => x.classList.remove("active"));
    b.classList.add("active"); view = b.dataset.view; render();
  }));
  ["calLevel", "calCategory", "calKeyword"].forEach((id) => $(id).addEventListener("input", render));
  function move(n) {
    if (view === "week") anchor.setDate(anchor.getDate() + 7*n);
    else anchor.setMonth(anchor.getMonth() + n, 1);
    render();
  }
  $("prevBtn").addEventListener("click", () => move(-1));
  $("nextBtn").addEventListener("click", () => move(1));
  $("todayBtn").addEventListener("click", () => { anchor = new Date(); render(); });
  fetch("data/contests.json").then((r) => r.json()).then((j) => { allEvents = toEvents(j.items || []); render(); });
})();
