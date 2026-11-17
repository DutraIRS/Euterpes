(() => {
  const selector = document.querySelector("#theme-selector");
  if (!selector) return;

  const key = "euterpes-theme";
  const saved = localStorage.getItem(key) || "system";
  selector.value = saved;

  const apply = (theme) => {
    if (theme === "system") document.documentElement.removeAttribute("data-theme");
    else document.documentElement.dataset.theme = theme;
  };

  apply(saved);
  selector.addEventListener("change", () => {
    localStorage.setItem(key, selector.value);
    apply(selector.value);
  });
})();
