/*
 * Passagen — UI wiring for the HTML edition (js/app.js).
 *
 * Classic script (no ES modules): runs after js/passagen.js and uses the
 * window.Passagen pure port. No dependencies, no network at runtime.
 *
 * Invariants:
 * - Generated passwords are never logged, stored, or persisted; only
 *   generator OPTIONS go to localStorage (mirroring passagen/config.py,
 *   which stores generator options only — never secrets).
 * - Clipboard writes happen only inside explicit button click handlers,
 *   with a three-tier fallback (async Clipboard API -> legacy execCommand
 *   copy -> manual-copy guidance with the text left selected).
 * - Validation messages mirror the CLI (passagen/__main__.py _check) and
 *   the generator (passagen/generator.py) exactly.
 */
(function () {
  "use strict";

  var PASSAGEN = window.Passagen;

  // ------------------------------------------------------------------
  // localStorage helpers — every access is guarded (private mode,
  // restricted file:// contexts) so the page keeps working without
  // persistence.
  // ------------------------------------------------------------------

  function lsGet(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (e) {
      return null;
    }
  }

  function lsSet(key, value) {
    try {
      window.localStorage.setItem(key, value);
      return true;
    } catch (e) {
      return false;
    }
  }

  function lsRemove(key) {
    try {
      window.localStorage.removeItem(key);
    } catch (e) {
      /* persistence unavailable — nothing to clean up */
    }
  }

  var DEFAULTS_KEY = "passagen.html.defaults";
  var THEME_KEY = "passagen.html.theme";

  // ------------------------------------------------------------------
  // Option schema — generator options ONLY (never secrets). Each entry
  // maps a stored key to its input element, its type and the built-in
  // CLI-default value. Types mirror passagen/__main__.py _BOOL_OPTS /
  // _INT_OPTS discipline: wrong-typed stored values are ignored.
  // ------------------------------------------------------------------

  var OPTION_SCHEMA = [
    { key: "length", kind: "int", id: "s-length", fallback: 16 },
    { key: "words", kind: "int", id: "p-words", fallback: 4 },
    { key: "count", kind: "int", id: "s-count", fallback: 1 },
    { key: "upper", kind: "bool", id: "s-upper", fallback: true },
    { key: "lower", kind: "bool", id: "s-lower", fallback: true },
    { key: "digits", kind: "bool", id: "s-digits", fallback: true },
    { key: "symbols", kind: "bool", id: "s-symbols", fallback: true },
    { key: "excludeAmbiguous", kind: "bool", id: "s-excl-amb", fallback: true },
    { key: "excludeSimilar", kind: "bool", id: "s-excl-sim", fallback: false },
    { key: "minDigits", kind: "int", id: "s-min-digits", fallback: 0 },
    { key: "minSymbols", kind: "int", id: "s-min-symbols", fallback: 0 },
    { key: "maxConsecutive", kind: "int", id: "s-mc", fallback: 0 },
    { key: "groupSize", kind: "int", id: "s-group", fallback: 0 },
    { key: "customAllowed", kind: "str", id: "s-custom", fallback: "" },
    { key: "forbid", kind: "str", id: "s-forbid", fallback: "" },
    { key: "separator", kind: "str", id: "s-separator", fallback: "" },
    { key: "phraseSeparator", kind: "str", id: "p-separator", fallback: "-" },
    { key: "capitalize", kind: "bool", id: "p-capitalize", fallback: false },
    { key: "appendNumber", kind: "bool", id: "p-number", fallback: false },
    { key: "appendSymbol", kind: "bool", id: "p-symbol", fallback: false },
    { key: "pronLength", kind: "int", id: "q-length", fallback: 14 },
    { key: "pronUpper", kind: "bool", id: "q-upper", fallback: true },
    { key: "pronDigits", kind: "bool", id: "q-digits", fallback: true },
    { key: "pronSymbols", kind: "bool", id: "q-symbols", fallback: true },
  ];

  var THEME_NAMES = ["paper", "greenit", "bluney", "yellen", "dracula", "nord", "mono"];

  // ------------------------------------------------------------------
  // Element cache + small helpers.
  // ------------------------------------------------------------------

  var els = {};

  function $(id) {
    return document.getElementById(id);
  }

  function cacheElements() {
    var ids = [
      "theme-select",
      "tab-strong", "tab-passphrase", "tab-pronounceable",
      "panel-strong", "panel-passphrase", "panel-pronounceable",
      "s-length", "s-length-range", "s-upper", "s-lower", "s-digits", "s-symbols",
      "s-excl-amb", "s-excl-sim", "s-min-digits", "s-min-symbols", "s-custom",
      "s-forbid", "s-mc", "s-count", "s-separator", "s-group",
      "s-generate", "s-error", "s-output", "s-meter", "s-meter-fill", "s-entropy",
      "p-words", "p-separator", "p-capitalize", "p-number", "p-symbol",
      "p-generate", "p-error", "p-output", "p-meter", "p-meter-fill", "p-entropy",
      "q-length", "q-length-range", "q-upper", "q-digits", "q-symbols",
      "q-generate", "q-error", "q-output", "q-meter", "q-meter-fill", "q-entropy",
      "save-defaults", "reset-defaults", "defaults-feedback", "copy-feedback",
    ];
    for (var i = 0; i < ids.length; i++) {
      els[ids[i]] = $(ids[i]);
    }
  }

  /* Parse a number input the way the CLI's argparse would reject junk:
   * empty means "unset" (0), non-integers become NaN so the range checks
   * below report them with the CLI's wording. */
  function intVal(el) {
    var raw = el.value.trim();
    if (raw === "") return 0;
    var n = Number(raw);
    return Number.isInteger(n) ? n : NaN;
  }

  function boolVal(el) {
    return el.checked === true;
  }

  function strVal(el) {
    return el.value;
  }

  function readOption(entry) {
    var el = els[entry.id];
    if (!el) return entry.fallback;
    if (entry.kind === "int") return intVal(el);
    if (entry.kind === "bool") return boolVal(el);
    return strVal(el);
  }

  function writeOption(entry, value) {
    var el = els[entry.id];
    if (!el) return;
    if (entry.kind === "bool") {
      el.checked = value === true;
    } else if (entry.kind === "int") {
      el.value = String(value);
    } else {
      el.value = String(value);
    }
  }

  // ------------------------------------------------------------------
  // CLI-style validation — mirrors passagen/__main__.py _check() in the
  // exact order and with the exact user-facing messages.
  // ------------------------------------------------------------------

  function validateCliValues(vals) {
    var length = vals.length;
    var words = vals.words;
    var count = vals.count;
    var minDigits = vals.minDigits;
    var minSymbols = vals.minSymbols;
    var maxConsecutive = vals.maxConsecutive;
    var group = vals.groupSize;
    var separator = vals.separator;
    var checks = [
      [!(length >= 1 && length <= 256), "--length must be between 1 and 256"],
      [!(words >= 1 && words <= 20), "--words must be between 1 and 20"],
      [!(count >= 1 && count <= 100), "--count must be between 1 and 100"],
      [!(minDigits >= 0 && minDigits <= length), "--min-digits must be between 0 and --length"],
      [!(minSymbols >= 0 && minSymbols <= length), "--min-symbols must be between 0 and --length"],
      [minDigits + minSymbols > length, "--min-digits + --min-symbols cannot exceed --length"],
      [maxConsecutive < 0, "--max-consecutive must be >= 0"],
      [maxConsecutive === 1, "--max-consecutive 1 is unsatisfiable (use 2 to forbid adjacent repeats)"],
      [group < 0, "--group must be >= 0"],
      [group > 0 && !separator, "--group requires --separator"],
    ];
    for (var i = 0; i < checks.length; i++) {
      if (checks[i][0]) throw new Error(checks[i][1]);
    }
  }

  function currentVals() {
    var vals = {};
    for (var i = 0; i < OPTION_SCHEMA.length; i++) {
      vals[OPTION_SCHEMA[i].key] = readOption(OPTION_SCHEMA[i]);
    }
    return vals;
  }

  // ------------------------------------------------------------------
  // Tabs — roving tabindex, arrow/Home/End keys, aria-selected.
  // ------------------------------------------------------------------

  var TAB_IDS = ["tab-strong", "tab-passphrase", "tab-pronounceable"];
  var PANEL_IDS = ["panel-strong", "panel-passphrase", "panel-pronounceable"];

  function selectTab(index) {
    for (var i = 0; i < TAB_IDS.length; i++) {
      var tab = els[TAB_IDS[i]];
      var panel = els[PANEL_IDS[i]];
      var selected = i === index;
      tab.setAttribute("aria-selected", selected ? "true" : "false");
      tab.tabIndex = selected ? 0 : -1;
      if (selected) {
        panel.removeAttribute("hidden");
      } else {
        panel.setAttribute("hidden", "");
      }
    }
  }

  function wireTabs() {
    var tablist = els["tab-strong"].parentNode;
    for (var i = 0; i < TAB_IDS.length; i++) {
      (function (index) {
        els[TAB_IDS[index]].addEventListener("click", function () {
          selectTab(index);
        });
      })(i);
    }
    tablist.addEventListener("keydown", function (ev) {
      var current = -1;
      for (var i = 0; i < TAB_IDS.length; i++) {
        if (els[TAB_IDS[i]] === document.activeElement) current = i;
      }
      if (current === -1) return;
      var next = null;
      if (ev.key === "ArrowRight") next = (current + 1) % TAB_IDS.length;
      else if (ev.key === "ArrowLeft") next = (current - 1 + TAB_IDS.length) % TAB_IDS.length;
      else if (ev.key === "Home") next = 0;
      else if (ev.key === "End") next = TAB_IDS.length - 1;
      if (next !== null) {
        ev.preventDefault();
        selectTab(next);
        els[TAB_IDS[next]].focus();
      }
    });
  }

  // ------------------------------------------------------------------
  // Clipboard — three tiers, only ever called from button click handlers.
  // ------------------------------------------------------------------

  function isMac() {
    var platform = navigator.platform || "";
    var ua = navigator.userAgent || "";
    return /Mac|iPhone|iPad|iPod/i.test(platform + " " + ua);
  }

  /* Tier 2: synchronous legacy copy via an offscreen textarea. The
   * textarea must stay rendered (opacity 0, NOT display:none) for
   * select()/execCommand to work. */
  function legacyCopy(text) {
    var prevFocus = document.activeElement;
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "0";
    ta.style.left = "0";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    try {
      ta.select();
      if (typeof ta.setSelectionRange === "function") {
        ta.setSelectionRange(0, text.length);
      }
      return document.execCommand("copy") === true;
    } finally {
      if (ta.parentNode) ta.parentNode.removeChild(ta);
      if (prevFocus && typeof prevFocus.focus === "function") {
        try {
          prevFocus.focus({ preventScroll: true });
        } catch (e) {
          prevFocus.focus();
        }
      }
    }
  }

  /* Tier 1 + 2; returns true when the text reached the clipboard. Every
   * path settles exactly once; a throwing legacyCopy degrades to false
   * instead of hanging the promise. */
  function copyText(text) {
    return new Promise(function (resolve) {
      var settled = false;
      function finish(ok) {
        if (settled) return;
        settled = true;
        resolve(ok === true);
      }
      function tryLegacy() {
        var ok = false;
        try {
          ok = legacyCopy(text);
        } catch (e) {
          ok = false;
        }
        finish(ok);
      }
      var api = null;
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          api = navigator.clipboard.writeText.bind(navigator.clipboard);
        }
      } catch (e) {
        api = null;
      }
      if (!api) {
        tryLegacy();
        return;
      }
      try {
        api(text).then(function () { finish(true); }, tryLegacy);
      } catch (e) {
        tryLegacy();
      }
    });
  }

  /* Tier 3 guidance: leave the generated text selected so the user can
   * press Ctrl+C / Cmd+C themselves. */
  function selectElementText(el) {
    try {
      var range = document.createRange();
      range.selectNodeContents(el);
      var sel = window.getSelection();
      if (sel) {
        sel.removeAllRanges();
        sel.addRange(range);
      }
    } catch (e) {
      /* best effort only */
    }
  }

  var feedbackTimers = {};

  function setFeedback(el, message, failed) {
    if (!el) return;
    if (feedbackTimers[el.id]) {
      window.clearTimeout(feedbackTimers[el.id]);
      delete feedbackTimers[el.id];
    }
    el.textContent = message;
    el.classList.toggle("fail", failed === true);
    if (message !== "") {
      feedbackTimers[el.id] = window.setTimeout(function () {
        el.textContent = "";
        el.classList.remove("fail");
        delete feedbackTimers[el.id];
      }, 4000);
    }
  }

  function handleCopy(text, textEl) {
    copyText(text).then(function (ok) {
      if (ok) {
        setFeedback(els["copy-feedback"], "Copied to clipboard.", false);
      } else {
        setFeedback(
          els["copy-feedback"],
          "Copy blocked by the browser — the text is selected, press " +
            (isMac() ? "⌘C" : "Ctrl+C") +
            ".",
          true
        );
        if (textEl) selectElementText(textEl);
      }
    });
  }

  // ------------------------------------------------------------------
  // Output rendering — monospace rows, per-row Copy, Copy-all for
  // batches (mirrors generate()'s str-vs-list return shape).
  // ------------------------------------------------------------------

  function renderPasswords(outputEl, list) {
    outputEl.replaceChildren();
    var pwEls = [];
    for (var i = 0; i < list.length; i++) {
      (function (pw) {
        var row = document.createElement("div");
        row.className = "output-row";
        var span = document.createElement("span");
        span.className = "pw";
        span.textContent = pw;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "btn secondary small";
        btn.textContent = "Copy";
        btn.addEventListener("click", function () {
          handleCopy(pw, span);
        });
        row.appendChild(span);
        row.appendChild(btn);
        outputEl.appendChild(row);
        pwEls.push(span);
      })(list[i]);
    }
    if (list.length > 1) {
      var allRow = document.createElement("div");
      allRow.className = "actions";
      var allBtn = document.createElement("button");
      allBtn.type = "button";
      allBtn.className = "btn secondary small";
      allBtn.textContent = "Copy all";
      allBtn.addEventListener("click", function () {
        handleCopy(list.join("\n"), pwEls[0]);
      });
      allRow.appendChild(allBtn);
      outputEl.appendChild(allRow);
    }
    return pwEls;
  }

  function renderSingle(outputEl, value) {
    renderPasswords(outputEl, [value]);
  }

  // ------------------------------------------------------------------
  // Entropy meter — label text mirrors the CLI's _entropy_line format
  // ("entropy: {bits:.1f} bits ({label})"); colors reuse the label
  // thresholds (see css/styles.css .meter[data-strength=...]).
  // ------------------------------------------------------------------

  function updateMeter(meterEl, fillEl, labelEl, bits) {
    var label = PASSAGEN.strengthLabel(bits);
    meterEl.setAttribute("data-strength", label);
    var pct = (bits / 160) * 100;
    if (pct < 2) pct = 2;
    if (pct > 100) pct = 100;
    fillEl.style.width = pct.toFixed(1) + "%";
    var strength = document.createElement("span");
    strength.className = "strength";
    strength.setAttribute("data-strength", label);
    strength.textContent = label;
    labelEl.replaceChildren(
      document.createTextNode("entropy: " + bits.toFixed(1) + " bits ("),
      strength,
      document.createTextNode(")")
    );
  }

  function clearMeter(meterEl, fillEl, labelEl) {
    meterEl.removeAttribute("data-strength");
    fillEl.style.width = "0";
    labelEl.replaceChildren();
  }

  // ------------------------------------------------------------------
  // Generation handlers.
  // ------------------------------------------------------------------

  function strongGenerate() {
    var errorEl = els["s-error"];
    errorEl.textContent = "";
    var vals;
    try {
      vals = currentVals();
      validateCliValues(vals);
    } catch (e) {
      errorEl.textContent = e.message;
      return;
    }
    var genOpts = {
      length: vals.length,
      upper: vals.upper,
      lower: vals.lower,
      digits: vals.digits,
      symbols: vals.symbols,
      excludeAmbiguous: vals.excludeAmbiguous,
      excludeSimilar: vals.excludeSimilar,
      minDigits: vals.minDigits,
      minSymbols: vals.minSymbols,
      customAllowed: vals.customAllowed,
      forbid: vals.forbid,
      maxConsecutive: vals.maxConsecutive,
      separator: vals.separator,
      groupSize: vals.groupSize,
      count: vals.count,
    };
    var result;
    try {
      result = PASSAGEN.generate(genOpts);
    } catch (e) {
      errorEl.textContent = e.message;
      return;
    }
    // Mirror generate()'s return shape: a string for count == 1, a list
    // for batches.
    var list = Array.isArray(result) ? result : [result];
    renderPasswords(els["s-output"], list);
    var bits = PASSAGEN.entropyBits({
      length: vals.length,
      upper: vals.upper,
      lower: vals.lower,
      digits: vals.digits,
      symbols: vals.symbols,
      excludeAmbiguous: vals.excludeAmbiguous,
      excludeSimilar: vals.excludeSimilar,
      customAllowed: vals.customAllowed,
      forbid: vals.forbid,
    });
    updateMeter(els["s-meter"], els["s-meter-fill"], els["s-entropy"], bits);
  }

  function passphraseGenerate() {
    var errorEl = els["p-error"];
    errorEl.textContent = "";
    var vals;
    try {
      vals = currentVals();
      validateCliValues(vals);
    } catch (e) {
      errorEl.textContent = e.message;
      return;
    }
    var result;
    try {
      result = PASSAGEN.passphrase({
        words: vals.words,
        // CLI semantics: an empty separator falls back to "-"
        separator: vals.phraseSeparator || "-",
        capitalize: vals.capitalize,
        includeNumber: vals.appendNumber,
        appendSymbol: vals.appendSymbol,
      });
    } catch (e) {
      errorEl.textContent = e.message;
      return;
    }
    renderSingle(els["p-output"], result);
    var bits = PASSAGEN.passphraseEntropy({
      words: vals.words,
      includeNumber: vals.appendNumber,
      appendSymbol: vals.appendSymbol,
    });
    updateMeter(els["p-meter"], els["p-meter-fill"], els["p-entropy"], bits);
  }

  function pronounceableGenerate() {
    var errorEl = els["q-error"];
    errorEl.textContent = "";
    var vals;
    try {
      vals = currentVals();
      validateCliValues(vals);
    } catch (e) {
      errorEl.textContent = e.message;
      return;
    }
    var result;
    try {
      result = PASSAGEN.pronounceable({
        length: vals.pronLength,
        upper: vals.pronUpper,
        digits: vals.pronDigits,
        symbols: vals.pronSymbols,
      });
    } catch (e) {
      errorEl.textContent = e.message;
      return;
    }
    renderSingle(els["q-output"], result);
    var bits = PASSAGEN.pronounceableEntropy(
      vals.pronLength,
      vals.pronDigits,
      vals.pronSymbols
    );
    updateMeter(els["q-meter"], els["q-meter-fill"], els["q-entropy"], bits);
  }

  // ------------------------------------------------------------------
  // Saved defaults — generator options ONLY, never generated passwords.
  // Corrupt/invalid JSON or a non-object payload is ignored and the
  // built-in defaults apply (mirroring passagen/config.py load_config).
  // ------------------------------------------------------------------

  function saveDefaults() {
    var payload = {};
    var vals = currentVals();
    for (var i = 0; i < OPTION_SCHEMA.length; i++) {
      var entry = OPTION_SCHEMA[i];
      var value = vals[entry.key];
      // save_config() parity: keep only JSON-serialisable scalars.
      if (
        typeof value === "string" ||
        typeof value === "boolean" ||
        (typeof value === "number" && Number.isFinite(value))
      ) {
        payload[entry.key] = value;
      }
    }
    var ok = lsSet(DEFAULTS_KEY, JSON.stringify(payload));
    setFeedback(
      els["defaults-feedback"],
      ok
        ? "Defaults saved — generator options only, never passwords."
        : "Defaults could not be saved (storage unavailable).",
      !ok
    );
  }

  function applyDefaults(values) {
    for (var i = 0; i < OPTION_SCHEMA.length; i++) {
      var entry = OPTION_SCHEMA[i];
      var value = values[entry.key];
      if (value === undefined) {
        writeOption(entry, entry.fallback);
        continue;
      }
      // Type discipline (mirrors __main__.py _BOOL_OPTS/_INT_OPTS checks):
      // wrong-typed stored values are ignored in favour of the default.
      if (entry.kind === "bool" && typeof value === "boolean") {
        writeOption(entry, value);
      } else if (
        entry.kind === "int" &&
        typeof value === "number" &&
        Number.isFinite(value)
      ) {
        writeOption(entry, value);
      } else if (entry.kind === "str" && typeof value === "string") {
        writeOption(entry, value);
      } else {
        writeOption(entry, entry.fallback);
      }
    }
    syncRangePairs();
  }

  function loadSavedDefaults() {
    var data = {};
    var raw = lsGet(DEFAULTS_KEY);
    if (raw !== null && raw !== "") {
      try {
        var parsed = JSON.parse(raw);
        if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
          data = parsed;
        }
        // corrupt JSON or non-object payload → {} (config.py parity)
      } catch (e) {
        data = {};
      }
    }
    applyDefaults(data);
  }

  function resetDefaults() {
    lsRemove(DEFAULTS_KEY);
    var values = {};
    for (var i = 0; i < OPTION_SCHEMA.length; i++) {
      values[OPTION_SCHEMA[i].key] = OPTION_SCHEMA[i].fallback;
    }
    applyDefaults(values);
    setFeedback(els["defaults-feedback"], "Reset to CLI defaults.", false);
  }

  // ------------------------------------------------------------------
  // Theme picker — persists independently of the generator defaults.
  // ------------------------------------------------------------------

  function applyTheme(name) {
    if (THEME_NAMES.indexOf(name) === -1) name = "paper";
    if (name === "paper") {
      document.documentElement.removeAttribute("data-theme");
    } else {
      document.documentElement.setAttribute("data-theme", name);
    }
    if (els["theme-select"]) els["theme-select"].value = name;
  }

  function loadSavedTheme() {
    var raw = lsGet(THEME_KEY);
    if (raw === null) return "paper";
    try {
      var parsed = JSON.parse(raw);
      if (typeof parsed === "string" && THEME_NAMES.indexOf(parsed) !== -1) {
        return parsed;
      }
    } catch (e) {
      /* corrupt → default */
    }
    return "paper";
  }

  function wireTheme() {
    els["theme-select"].addEventListener("change", function () {
      var name = els["theme-select"].value;
      applyTheme(name);
      lsSet(THEME_KEY, JSON.stringify(name));
    });
  }

  // ------------------------------------------------------------------
  // Range/number pair syncing (length controls).
  // ------------------------------------------------------------------

  function syncRangePair(numberEl, rangeEl) {
    function fromNumber() {
      var n = intVal(numberEl);
      if (Number.isInteger(n) && n >= Number(rangeEl.min) && n <= Number(rangeEl.max)) {
        rangeEl.value = String(n);
      }
    }
    function fromRange() {
      numberEl.value = rangeEl.value;
    }
    numberEl.addEventListener("input", fromNumber);
    numberEl.addEventListener("change", fromNumber);
    rangeEl.addEventListener("input", fromRange);
  }

  function syncRangePairs() {
    // Re-sync both pairs after defaults are applied.
    syncOnePair("s-length", "s-length-range");
    syncOnePair("q-length", "q-length-range");
  }

  function syncOnePair(numberId, rangeId) {
    var numberEl = els[numberId];
    var rangeEl = els[rangeId];
    var n = intVal(numberEl);
    if (
      Number.isInteger(n) &&
      n >= Number(rangeEl.min) &&
      n <= Number(rangeEl.max)
    ) {
      rangeEl.value = String(n);
    }
  }

  // ------------------------------------------------------------------
  // Enter key inside an input triggers the active panel's Generate.
  // ------------------------------------------------------------------

  function wireEnterToGenerate() {
    var panelButtons = {
      "panel-strong": "s-generate",
      "panel-passphrase": "p-generate",
      "panel-pronounceable": "q-generate",
    };
    document.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter") return;
      var target = ev.target;
      if (!target || !target.tagName) return;
      var tag = target.tagName.toLowerCase();
      if (tag !== "input" && tag !== "select") return;
      if (target.type === "checkbox" || target.type === "range") return;
      for (var panelId in panelButtons) {
        if (!Object.prototype.hasOwnProperty.call(panelButtons, panelId)) continue;
        var panel = els[panelId];
        if (panel && panel.contains(target)) {
          ev.preventDefault();
          els[panelButtons[panelId]].click();
          return;
        }
      }
    });
  }

  // ------------------------------------------------------------------
  // Init.
  // ------------------------------------------------------------------

  function init() {
    cacheElements();
    wireTabs();
    wireTheme();
    wireEnterToGenerate();
    syncRangePair(els["s-length"], els["s-length-range"]);
    syncRangePair(els["q-length"], els["q-length-range"]);

    els["s-generate"].addEventListener("click", strongGenerate);
    els["p-generate"].addEventListener("click", passphraseGenerate);
    els["q-generate"].addEventListener("click", pronounceableGenerate);
    els["save-defaults"].addEventListener("click", saveDefaults);
    els["reset-defaults"].addEventListener("click", resetDefaults);

    loadSavedDefaults();
    applyTheme(loadSavedTheme());
    clearMeter(els["s-meter"], els["s-meter-fill"], els["s-entropy"]);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();