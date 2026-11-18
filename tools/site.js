// Colour theme: follows the system until the visitor chooses, then remembers the choice
// in this browser only. Nothing is sent anywhere.
(function () {
  "use strict";
  var KEY = "euterpes-theme";
  var ORDER = ["system", "light", "dark"];
  var root = document.documentElement;

  function read() {
    try {
      var saved = localStorage.getItem(KEY);
      return ORDER.indexOf(saved) === -1 ? "system" : saved;
    } catch (e) {
      return "system";
    }
  }

  function apply(theme) {
    if (theme === "system") root.removeAttribute("data-theme");
    else root.setAttribute("data-theme", theme);
  }

  function label(button, theme) {
    var text = button.getAttribute("data-label") + ": " + button.getAttribute("data-" + theme);
    button.setAttribute("aria-label", text);
    button.setAttribute("title", text);
  }

  var theme = read();
  apply(theme);

  document.addEventListener("DOMContentLoaded", function () {
    var button = document.getElementById("theme-toggle");
    if (!button) return;
    label(button, theme);
    button.addEventListener("click", function () {
      theme = ORDER[(ORDER.indexOf(theme) + 1) % ORDER.length];
      apply(theme);
      label(button, theme);
      try {
        localStorage.setItem(KEY, theme);
      } catch (e) {
        /* Storage blocked: the choice lasts until the page is closed. */
      }
    });
  });
})();
