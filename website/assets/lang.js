// Sends a first-time visitor to their browser's language, once. Nothing is sent anywhere:
// the only stored value is the language folder, so a language chosen from the menu is never
// overridden. build_site.py replaces CONFIG with the folders, the browser language prefixes
// and the documentation pages each language has.
(function () {
  "use strict";
  var KEY = "euterpes-lang";
  var CONFIG = {"prefixes": {"": ["en"], "ar": ["ar"], "de": ["de"], "es": ["es"], "fr": ["fr"], "it": ["it"], "ja": ["ja"], "ko": ["ko"], "pt-br": ["pt"], "ru": ["ru"], "zh-cn": ["zh"]}, "docs": {"": ["android", "architecture", "code-review", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"], "ar": ["android", "architecture", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"], "de": ["android", "architecture", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"], "es": ["android", "architecture", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"], "fr": ["android", "architecture", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"], "it": ["android", "architecture", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"], "ja": ["android", "architecture", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"], "ko": ["android", "architecture", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"], "pt-br": ["android", "architecture", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"], "ru": ["android", "architecture", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"], "zh-cn": ["android", "architecture", "command-line", "composition", "development", "faq", "getting-started", "import-export", "index", "keyboard-shortcuts", "library", "lilypond", "options", "playback", "practice", "privacy", "recording", "score-text", "soundfonts", "tuner", "tutorial", "writing"]}};
  var FOLDERS = Object.keys(CONFIG.prefixes).filter(Boolean).join("|");

  function currentFolder(path) {
    var m = path.match(new RegExp("/(" + FOLDERS + ")(?:/|$)"));
    return m ? m[1] : "";
  }

  function targetPath(path, folder) {
    var docsRe = new RegExp("^(.*?)(?:/(" + FOLDERS + "))?/docs/(?:([a-z0-9-]+)\\.html)?$", "i");
    var m = path.match(docsRe);
    if (m) {
      var stem = m[3] || "index";
      var have = CONFIG.docs[folder] || [];
      var page = have.indexOf(stem) === -1 ? "index" : stem;
      return m[1] + (folder ? "/" + folder : "") + "/docs/" + page + ".html";
    }
    var homeRe = new RegExp("^(.*?)(?:/(" + FOLDERS + "))?/(?:index\\.html)?$", "i");
    var hm = path.match(homeRe);
    if (hm) return hm[1] + (folder ? "/" + folder + "/" : "/");
    return null;
  }

  function detect() {
    var prefs = navigator.languages && navigator.languages.length
      ? navigator.languages
      : [navigator.language || "en"];
    for (var i = 0; i < prefs.length; i++) {
      var primary = String(prefs[i]).split("-")[0].toLowerCase();
      for (var folder in CONFIG.prefixes) {
        if (CONFIG.prefixes[folder].indexOf(primary) !== -1) return folder;
      }
    }
    return "";
  }

  try {
    // One slash at a time: "//host/docs/" must never become a protocol-relative redirect.
    var path = location.pathname.replace(/\/{2,}/g, "/");
    var here = currentFolder(path);
    var stored = localStorage.getItem(KEY);
    if (stored === null) {
      var want = detect();
      if (want !== here) {
        var dest = targetPath(path, want);
        if (dest && dest !== path) {
          localStorage.setItem(KEY, want);
          location.replace(dest + location.search + location.hash);
          return;
        }
      }
      localStorage.setItem(KEY, here);
    } else if (stored !== here) {
      localStorage.setItem(KEY, here);
    }
  } catch (e) {
    /* Storage blocked (private browsing): no redirect. */
  }
})();
