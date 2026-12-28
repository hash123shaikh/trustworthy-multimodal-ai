// Runs before the first paint, so the page never flashes the wrong colours.
let saved = null;
try { saved = localStorage.getItem("theme"); } catch { /* storage may be blocked */ }
document.documentElement.dataset.theme = saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
