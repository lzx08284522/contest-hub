(() => {
  const isFlask = ["/dashboard", "/calendar", "/settings", "/favorites", "/portfolio", "/"].includes(location.pathname) || location.pathname.startsWith("/portfolio/");
  const backend = document.querySelector('meta[name="contest-backend"]')?.content;
  const links = {
    dashboard: isFlask ? "/dashboard" : "dashboard.html",
    explore: isFlask ? "/" : "index.html",
    calendar: isFlask ? "/calendar" : "calendar.html",
    recommend: isFlask ? "/settings" : "settings.html",
    portfolio: isFlask ? "/portfolio" : (backend?.startsWith("https://") ? new URL("/portfolio", backend).href : null),
    favorites: isFlask ? "/favorites" : "favorites.html",
  };

  window.CH_LINKS = links;

  document.addEventListener("DOMContentLoaded", () => {
    const toggle = document.getElementById("sidebarToggle");
    const sidebar = document.getElementById("chSidebar");
    if (toggle && sidebar) {
      toggle.addEventListener("click", () => sidebar.classList.toggle("collapsed"));
    }
    document.querySelectorAll("[data-ch-link]").forEach((el) => {
      const key = el.getAttribute("data-ch-link");
      if (key === "portfolio" && !links[key]) { el.hidden = true; el.removeAttribute("href"); return; }
      if (links[key]) el.setAttribute("href", links[key]);
    });
  });
})();
