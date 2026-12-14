(() => {
  const STORAGE_KEY = "contest_hub_user_profile_v1";
  let contests = [];

  const esc = (s) => String(s || "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));

  function loadProfile() {
    try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}"); } catch { return {}; }
  }

  function saveProfile(p) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(p));
  }

  function renderRecommendations(profile) {
    const box = document.getElementById("recommendList");
    const today = new Date().toLocaleDateString("sv-SE", {timeZone:"Asia/Taipei"});
    const interests = (profile.interests || "").split(/[,，]/).map((s) => s.trim()).filter(Boolean);

    const scored = [];
    for (const c of contests) {
      if (c.deadline && c.deadline < today) continue;
      let score = 0;
      const reasons = [];
      const lv = profile.level || "";
      const levels = Array.isArray(c.levels) ? c.levels : [];
      if (lv && levels.length && !levels.includes(lv)) continue;
      if (lv && (levels.includes(lv) || (c.level || "").includes(lv))) {
        score += 40;
        reasons.push(`符合你的學制（${lv}）`);
      }
      const eligibility = c.eligibility || "";
      if (profile.grade) {
        const grades = eligibility.match(/[一二三]年級/g) || [];
        if (grades.includes(profile.grade)) {
          score += 10;
          reasons.push("資格原文提及" + profile.grade + "，仍請查閱限制");
        } else {
          reasons.push("請確認" + profile.grade + "是否符合資格：" + (eligibility || "尚未取得年級限制"));
        }
      }
      const blob = `${c.title || ""} ${c.category || ""} ${c.summary || ""}`;
      if (profile.department && (blob.includes(profile.department) || (["電子科", "電機科", "資訊科"].includes(profile.department) && c.electronics_related === "是"))) {
        score += 30;
        reasons.push(`與你的科別（${profile.department}）高度相關`);
      }
      if (profile.target_major && blob.includes(profile.target_major)) {
        score += 20;
        reasons.push(`有助於目標科系（${profile.target_major}）準備`);
      }
      for (const kw of interests) {
        if (blob.toLowerCase().includes(kw.toLowerCase())) {
          score += 15;
          reasons.push(`符合你的興趣「${kw}」`);
          break;
        }
      }
      if (c.deadline && c.deadline >= today) {
        score += 20;
        reasons.push(`尚未截止，開放時間請查官網（截止日 ${c.deadline}）`);
      }
      if (score > 0 && reasons.length) scored.push({ score, c, reasons });
    }

    scored.sort((a, b) => Number(!!b.c.deadline) - Number(!!a.c.deadline) || b.score - a.score);
    const top = scored.slice(0, 10);
    if (!top.length) {
      box.innerHTML = `<div class="alert alert-info">請在左側填寫你的學制、科別或興趣，系統將為你推薦適合的競賽並說明理由。</div>`;
      return;
    }
    box.innerHTML = top.map(({ c, reasons }) => `
      <div class="card">
        <div class="card-body">
          <h3 class="h6 card-title mb-1">${esc(c.title)}</h3>
          <div class="small text-muted mb-2">${esc(c.level || "未分類")} · ${esc(c.category || "一般競賽")} · 截止：${esc(c.deadline || "待公告")}</div>
          <ul class="small mb-2">${reasons.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
          <a class="btn btn-sm btn-outline-primary" href="${esc(/^https?:[/][/]/i.test(c.url) ? c.url : "#")}" target="_blank" rel="noopener">查看官方資訊</a>
          <button type="button" class="btn btn-sm btn-outline-primary" data-save="${esc(c.url)}" data-title="${esc(c.title)}" data-deadline="${esc(c.deadline)}">收藏</button>
          ${c.deadline ? '<button type="button" class="btn btn-sm btn-primary" data-ics>加入行事曆 (.ics)</button>' : ''}
        </div>
      </div>`).join("");
    box.querySelectorAll("[data-save]").forEach(window.bindFavorite);
    Array.from(box.children).forEach((card, i) => {
      const button = card.querySelector("[data-ics]");
      if (button) button.onclick = () => window.downloadContestIcs(top[i].c);
    });
  }

  const p = loadProfile();
  document.getElementById("pLevel").value = p.level || "";
  document.getElementById("pGrade").value = p.grade || "";
  document.getElementById("pDept").value = p.department || "";
  document.getElementById("pMajor").value = p.target_major || "";
  document.getElementById("pInterests").value = p.interests || "";
  document.getElementById("pRegion").value = p.region || "";

  document.getElementById("profileForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const updated = {
      level: document.getElementById("pLevel").value,
      grade: document.getElementById("pGrade").value,
      department: document.getElementById("pDept").value.trim(),
      target_major: document.getElementById("pMajor").value.trim(),
      interests: document.getElementById("pInterests").value.trim(),
      region: document.getElementById("pRegion").value.trim(),
    };
    saveProfile(updated);
    renderRecommendations(updated);
  });

  fetch("data/contests.json")
    .then((r) => r.json())
    .then((json) => { contests = json.items || []; renderRecommendations(loadProfile()); })
    .catch(() => { document.getElementById("recommendList").innerHTML = `<div class="alert alert-warning">無法載入競賽資料。</div>`; });
})();
