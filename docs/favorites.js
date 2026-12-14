(() => {
  const KEY = "contest_hub_favorites_v1";
  const STATUSES = ["已收藏", "有興趣", "準備報名", "已報名", "已完成"];

  function loadFavs() {
    try { return JSON.parse(localStorage.getItem(KEY) || "{}"); } catch { return {}; }
  }
  function saveFavs(map) { localStorage.setItem(KEY, JSON.stringify(map)); }

  window.CH_FAVORITES = {
    STATUSES,
    load: loadFavs,
    set(id, status, meta) {
      const m = loadFavs();
      m[String(id)] = { ...(meta || {}), status: status || "已收藏", updated_at: new Date().toISOString().slice(0, 10),  };
      saveFavs(m);
    },
    remove(id) {
      const m = loadFavs();
      delete m[String(id)];
      saveFavs(m);
    },
  };

  const esc = (s) => String(s || "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function renderFavoritesPage() {
    const box = document.getElementById("favoritesContainer");
    if (!box) return;
    const favs = loadFavs();
    const entries = Object.entries(favs);
    if (!entries.length) {
      box.innerHTML = `<div class="alert alert-info">尚未收藏任何競賽。請前往「競賽探索」點擊收藏按鈕即可追蹤報名進度（僅存於本機 LocalStorage）。</div>`;
      return;
    }
    box.innerHTML = entries.map(([id, item]) => `
      <div class="ch-card p-3 d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <div class="fw-semibold">${esc(item.title || `競賽 #${id}`)}</div>
          <div class="small text-muted">截止日：${esc(item.deadline || "待公告")} ｜ 更新：${esc(item.updated_at || "")}</div>
        </div>
        <div class="d-flex align-items-center gap-2">
          <select class="form-select form-select-sm" data-fav-status="${esc(id)}" style="width:auto">
            ${STATUSES.map((st) => `<option value="${st}" ${item.status === st ? "selected" : ""}>${st}</option>`).join("")}
          </select>
          ${/^https?:[/][/]/i.test(item.url) ? `<a class="btn btn-sm btn-outline-primary" href="${esc(item.url)}" target="_blank" rel="noopener">官方連結</a>` : ""}
          <button class="btn btn-sm btn-outline-danger" data-fav-del="${esc(id)}">移除</button>
        </div>
      </div>`).join("");

    box.querySelectorAll("[data-fav-status]").forEach((sel) => {
      sel.addEventListener("change", () => {
        const id = sel.getAttribute("data-fav-status");
        const cur = loadFavs()[id] || {};
        window.CH_FAVORITES.set(id, sel.value, cur);
      });
    });
    box.querySelectorAll("[data-fav-del]").forEach((btn) => {
      btn.addEventListener("click", () => {
        window.CH_FAVORITES.remove(btn.getAttribute("data-fav-del"));
        renderFavoritesPage();
      });
    });
  }

  window.bindFavorite = (btn) => {
    const {save:url,title,deadline} = btn.dataset;
    const paint = () => {
      const active = !!loadFavs()[url];
      btn.textContent = active ? "取消收藏" : "收藏";
      btn.setAttribute("aria-pressed", String(active));
    };
    paint();
    btn.onclick = () => {
      if (loadFavs()[url]) window.CH_FAVORITES.remove(url);
      else window.CH_FAVORITES.set(url, "已收藏", {title, deadline, url});
      paint();
    };
  };
  document.addEventListener("DOMContentLoaded", () => {
    renderFavoritesPage();
    document.querySelectorAll("[data-save]").forEach(window.bindFavorite);
  });
})();
