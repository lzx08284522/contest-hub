(() => {
  const THEME_KEY = "contest_hub_theme";
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-bs-theme", theme);
    localStorage.setItem(THEME_KEY, theme);
    const btn = document.getElementById("themeToggleBtn");
    if (btn) btn.textContent = theme === "dark" ? "☀️ 淺色" : "🌙 深色";
  }

  const saved = localStorage.getItem(THEME_KEY) || "light";
  applyTheme(saved);

  document.addEventListener("DOMContentLoaded", () => {
    const btn = document.getElementById("themeToggleBtn");
    if (btn) {
      btn.addEventListener("click", () => {
        const next = document.documentElement.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
        applyTheme(next);
      });
    }
    if ("serviceWorker" in navigator && (location.pathname.endsWith(".html") || location.pathname.endsWith("/"))) {
      navigator.serviceWorker.register("sw.js").catch(() => {});
    }
  });
})();
