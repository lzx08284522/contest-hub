(() => {
  const isFlask = location.port === "5000" || location.pathname.startsWith("/dashboard") || location.pathname.startsWith("/calendar") || location.pathname.startsWith("/settings") || location.pathname.startsWith("/favorites") || location.pathname.startsWith("/portfolio");
  const links = {
    dashboard: isFlask ? "/dashboard" : "dashboard.html",
    explore: isFlask ? "/" : "index.html",
    calendar: isFlask ? "/calendar" : "calendar.html",
    recommend: isFlask ? "/settings" : "settings.html",
    portfolio: isFlask ? "/portfolio" : "http://127.0.0.1:5000/portfolio",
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
      if (links[key]) el.setAttribute("href", links[key]);
    });
  });
})();
