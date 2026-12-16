/*
 * Passagen — pure JavaScript port of passagen/generator.py.
 *
 * ZERO dependencies, ZERO DOM access: this file is a faithful port of the
 * Python generator so the CLI and the in-browser edition stay in parity.
 * Constants, validation order, error messages, sampling semantics and
 * entropy formulas mirror passagen/generator.py exactly (it is ground
 * truth — re-read it when editing this file).
 *
 * Randomness comes from the Web Crypto CSPRNG (crypto.getRandomValues,
 * which is NOT secure-context-restricted, so the generator works from
 * file:// and plain http). Unbiased integers use rejection sampling —
 * never a Math-based PRNG, never float-division mapping.
 *
 * Dual export: attaches window.Passagen for the browser and ends with a
 * CommonJS guard so node tests can load it via createRequire.
 */
(function () {
  "use strict";

  // ------------------------------------------------------------------
  // Constants — byte-identical to passagen/generator.py.
  // ------------------------------------------------------------------

  var AMBIGUOUS = "Il1O0o";
  var SIMILAR = "iIlL1oO0";
  var SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?";
  var VOWELS = "aeiou";
  var CONSONANTS = "bcdfghjklmnpqrstvwxyz";

  // string.ascii_lowercase / string.ascii_uppercase / string.digits.
  var LOWERCASE = "abcdefghijklmnopqrstuvwxyz";
  var UPPERCASE = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
  var DIGITS = "0123456789";

  // Bound on the rejection sampler per password (Python: _MAX_SAMPLE_ATTEMPTS).
  var MAX_SAMPLE_ATTEMPTS = 50000;

  // The diceware wordlist — copied programmatically from generator.py.
  var WORDLIST = [
    "correct", "horse", "battery", "staple", "happy", "penguin", "tux",
    "kernel", "matrix", "pixel", "cloud", "forest", "river", "stone", "wind",
    "fire", "earth", "water", "light", "dark", "star", "moon", "sun", "tree",
    "book", "page", "code", "data", "byte", "bit", "node", "link", "path",
    "root", "user", "admin", "guest", "apple", "orange", "lemon", "melon",
    "peach", "berry", "grape", "cherry", "plum", "pear", "fig", "date",
    "cat", "dog", "bird", "fish", "bear", "wolf", "fox", "deer", "mouse",
    "rabbit", "turtle", "snake", "red", "blue", "green", "gold", "silver",
    "bronze", "copper", "iron", "steel", "wood", "glass"
  ];

  // ------------------------------------------------------------------
  // Error messages — byte-identical to the Python ValueError texts.
  // ------------------------------------------------------------------

  var MSG_LENGTH = "length must be at least 1";
  var MSG_COUNT = "count must be at least 1";
  var MSG_WORDS = "words must be at least 1";
  var MSG_EMPTY_POOL =
    "empty character pool: enable at least one character set " +
    "(upper/lower/digits/symbols) or add characters with custom " +
    "(and check forbid/exclusions)";
  var MSG_MIN_DIGITS_NO_DIGITS =
    "min-digits cannot be satisfied: the character pool contains no digits";
  var MSG_MIN_SYMBOLS_NO_SYMBOLS =
    "min-symbols cannot be satisfied: the character pool contains no symbols";
  var MSG_MINS_EXCEED = "min-digits + min-symbols exceed the password length";
  var MSG_MC_ONE =
    "max-consecutive 1 is unsatisfiable: every password contains runs " +
    "of at least one character (use 2 to forbid adjacent repeats)";
  var MSG_MC_TOO_FEW =
    "max-consecutive cannot be satisfied: the character pool has " +
    "fewer than two distinct characters";
  var MSG_SAMPLE_CAP =
    "could not sample a password matching the constraints within " +
    MAX_SAMPLE_ATTEMPTS +
    " attempts; relax min-digits, " +
    "min-symbols or max-consecutive";

  // ------------------------------------------------------------------
  // CSPRNG helpers — unbiased rejection sampling over getRandomValues.
  // ------------------------------------------------------------------

  /* Uniform integer in [0, max) via rejection sampling over 32-bit
   * crypto.getRandomValues output: values >= limit (the largest multiple
   * of max that fits in 32 bits) are redrawn, so every outcome has
   * exactly equal probability — no modulo bias. */
  function randomInt(max) {
    if (!Number.isInteger(max) || max < 1) {
      throw new Error("randomInt requires an integer >= 1");
    }
    var buf = new Uint32Array(1);
    var limit = Math.floor(2 ** 32 / max) * max;
    var x;
    do {
      crypto.getRandomValues(buf);
      x = buf[0];
    } while (x >= limit);
    return x % max;
  }

  /* Uniform index into a sequence of length n (secrets.randbelow parity). */
  function randomIndex(n) {
    return randomInt(n);
  }

  /* Uniform choice from a string or array (secrets.choice parity). */
  function choice(seq) {
    return seq[randomIndex(seq.length)];
  }

  /* Python str.capitalize() semantics: first char upper, REST lower. */
  function capitalizeWord(word) {
    if (!word) {
      return word;
    }
    return word[0].toUpperCase() + word.slice(1).toLowerCase();
  }

  // ------------------------------------------------------------------
  // Pool building — mirrors _build_pool(): set order lower, upper, digits,
  // symbols, custom; exclusion order ambiguous, similar, forbid;
  // order-preserving dedupe (Python dict.fromkeys ≡ JS [...new Set()]).
  // ------------------------------------------------------------------

  function buildPool(options) {
    var opts = options || {};
    var sets = [];
    if (opts.lower) sets.push(LOWERCASE);
    if (opts.upper) sets.push(UPPERCASE);
    if (opts.digits) sets.push(DIGITS);
    if (opts.symbols) sets.push(SYMBOLS);
    if (opts.customAllowed) sets.push(opts.customAllowed);
    var chars = sets.join("");
    if (opts.excludeAmbiguous) {
      chars = chars
        .split("")
        .filter(function (c) { return AMBIGUOUS.indexOf(c) === -1; })
        .join("");
    }
    if (opts.excludeSimilar) {
      chars = chars
        .split("")
        .filter(function (c) { return SIMILAR.indexOf(c) === -1; })
        .join("");
    }
    if (opts.forbid) {
      chars = chars
        .split("")
        .filter(function (c) { return opts.forbid.indexOf(c) === -1; })
        .join("");
    }
    // Overlapping sets (e.g. custom characters already present in an
    // enabled set) would otherwise bias sampling towards duplicated
    // characters and inflate the entropy estimate.
    return Array.from(new Set(chars.split(""))).join("");
  }

  // ------------------------------------------------------------------
  // Grouping — mirrors _apply_grouping(): separator or group_size <= 0
  // is a no-op.
  // ------------------------------------------------------------------

  function applyGrouping(chars, separator, groupSize) {
    if (!separator || groupSize <= 0) {
      return chars;
    }
    var groups = [];
    for (var i = 0; i < chars.length; i += groupSize) {
      groups.push(chars.slice(i, i + groupSize));
    }
    return groups.join(separator);
  }

  // ------------------------------------------------------------------
  // generate() — mirrors generator.generate(): same defaults, same
  // validation order and messages, whole-sample rejection retry capped
  // at MAX_SAMPLE_ATTEMPTS, same str-vs-list return shape.
  // ------------------------------------------------------------------

  function generate(options) {
    var opts = options || {};
    var length = opts.length === undefined ? 16 : opts.length;
    var upper = opts.upper === undefined ? true : opts.upper;
    var lower = opts.lower === undefined ? true : opts.lower;
    var digits = opts.digits === undefined ? true : opts.digits;
    var symbols = opts.symbols === undefined ? true : opts.symbols;
    var excludeAmbiguous =
      opts.excludeAmbiguous === undefined ? true : opts.excludeAmbiguous;
    var excludeSimilar =
      opts.excludeSimilar === undefined ? false : opts.excludeSimilar;
    var minDigits = opts.minDigits === undefined ? 0 : opts.minDigits;
    var minSymbols = opts.minSymbols === undefined ? 0 : opts.minSymbols;
    var customAllowed = opts.customAllowed === undefined ? "" : opts.customAllowed;
    var forbid = opts.forbid === undefined ? "" : opts.forbid;
    var maxConsecutive =
      opts.maxConsecutive === undefined ? 0 : opts.maxConsecutive;
    var separator = opts.separator === undefined ? "" : opts.separator;
    var groupSize = opts.groupSize === undefined ? 0 : opts.groupSize;
    var count = opts.count === undefined ? 1 : opts.count;

    if (length < 1) {
      throw new Error(MSG_LENGTH);
    }
    if (count < 1) {
      throw new Error(MSG_COUNT);
    }
    var pool = buildPool({
      upper: upper,
      lower: lower,
      digits: digits,
      symbols: symbols,
      excludeAmbiguous: excludeAmbiguous,
      excludeSimilar: excludeSimilar,
      customAllowed: customAllowed,
      forbid: forbid,
    });
    if (!pool) {
      throw new Error(MSG_EMPTY_POOL);
    }
    // Fail fast on constraints the pool can never satisfy — the rejection
    // sampling loop below would otherwise spin forever.
    if (minDigits > 0 && !pool.split("").some(function (c) { return DIGITS.indexOf(c) !== -1; })) {
      throw new Error(MSG_MIN_DIGITS_NO_DIGITS);
    }
    if (minSymbols > 0 && !pool.split("").some(function (c) { return SYMBOLS.indexOf(c) !== -1; })) {
      throw new Error(MSG_MIN_SYMBOLS_NO_SYMBOLS);
    }
    if (minDigits + minSymbols > length) {
      throw new Error(MSG_MINS_EXCEED);
    }
    if (maxConsecutive === 1) {
      throw new Error(MSG_MC_ONE);
    }
    if (maxConsecutive > 1 && new Set(pool.split("")).size < 2 && length >= maxConsecutive) {
      throw new Error(MSG_MC_TOO_FEW);
    }
    var results = [];
    for (var n = 0; n < count; n++) {
      var sampled = false;
      for (var attempt = 0; attempt < MAX_SAMPLE_ATTEMPTS; attempt++) {
        var chars = [];
        for (var i = 0; i < length; i++) {
          chars.push(pool[randomIndex(pool.length)]);
        }
        if (maxConsecutive > 0) {
          // Window-count check mirroring generator.py verbatim: for each
          // position, the number of identical chars within the trailing
          // max_consecutive window must stay below max_consecutive.
          var ok = true;
          for (var j = 0; j < chars.length && ok; j++) {
            var start = Math.max(0, j - maxConsecutive + 1);
            var run = 0;
            for (var k = start; k <= j; k++) {
              if (chars[k] === chars[j]) run++;
            }
            if (!(run < maxConsecutive)) ok = false;
          }
          if (!ok) continue;
        }
        if (minDigits > 0) {
          var digitCount = 0;
          for (var d = 0; d < chars.length; d++) {
            if (DIGITS.indexOf(chars[d]) !== -1) digitCount++;
          }
          if (digitCount < minDigits) continue;
        }
        if (minSymbols > 0) {
          var symbolCount = 0;
          for (var s = 0; s < chars.length; s++) {
            if (SYMBOLS.indexOf(chars[s]) !== -1) symbolCount++;
          }
          if (symbolCount < minSymbols) continue;
        }
        results.push(applyGrouping(chars.join(""), separator, groupSize));
        sampled = true;
        break;
      }
      if (!sampled) {
        throw new Error(MSG_SAMPLE_CAP);
      }
    }
    return count > 1 ? results : results[0];
  }

  // ------------------------------------------------------------------
  // passphrase() — mirrors generator.passphrase().
  // ------------------------------------------------------------------

  function passphrase(options) {
    var opts = options || {};
    var words = opts.words === undefined ? 4 : opts.words;
    var separator = opts.separator === undefined ? "-" : opts.separator;
    var capitalize = opts.capitalize === undefined ? false : opts.capitalize;
    var includeNumber = opts.includeNumber === undefined ? false : opts.includeNumber;
    var appendSymbol = opts.appendSymbol === undefined ? false : opts.appendSymbol;
    var wordlist = opts.wordlist || WORDLIST;
    if (words < 1) {
      throw new Error(MSG_WORDS);
    }
    var picked = [];
    for (var i = 0; i < words; i++) {
      picked.push(choice(wordlist));
    }
    if (capitalize) {
      for (var c = 0; c < picked.length; c++) {
        picked[c] = capitalizeWord(picked[c]);
      }
    }
    if (includeNumber) {
      var idx = randomInt(picked.length);
      picked[idx] = picked[idx] + String(randomInt(10));
    }
    var out = picked.join(separator);
    if (appendSymbol) {
      out += choice(SYMBOLS);
    }
    return out;
  }

  // ------------------------------------------------------------------
  // pronounceable() — mirrors generator.pronounceable(), including the
  // quirk: C/V pairs are TRUNCATED to length, THEN digit/symbol tails
  // are appended, so output length is length..length+2.
  // ------------------------------------------------------------------

  function pronounceable(options) {
    var opts = options || {};
    var length = opts.length === undefined ? 14 : opts.length;
    var upper = opts.upper === undefined ? true : opts.upper;
    var digits = opts.digits === undefined ? true : opts.digits;
    var symbols = opts.symbols === undefined ? true : opts.symbols;
    if (length < 1) {
      throw new Error(MSG_LENGTH);
    }
    var out = [];
    while (out.length < length) {
      out.push(choice(CONSONANTS));
      out.push(choice(VOWELS));
    }
    var s = out.slice(0, length).join("");
    if (upper) {
      s = capitalizeWord(s);
    }
    if (digits) {
      s += String(randomInt(10));
    }
    if (symbols) {
      s += choice(SYMBOLS);
    }
    return s;
  }

  // ------------------------------------------------------------------
  // Entropy + strength — mirrors generator.entropy_bits /
  // passphrase_entropy / pronounceable_entropy / strength_label.
  // capitalize() is deterministic and contributes no entropy.
  // ------------------------------------------------------------------

  function entropyBits(options) {
    var opts = options || {};
    var length = opts.length === undefined ? 16 : opts.length;
    var pool = buildPool({
      upper: opts.upper === undefined ? true : opts.upper,
      lower: opts.lower === undefined ? true : opts.lower,
      digits: opts.digits === undefined ? true : opts.digits,
      symbols: opts.symbols === undefined ? true : opts.symbols,
      excludeAmbiguous:
        opts.excludeAmbiguous === undefined ? true : opts.excludeAmbiguous,
      excludeSimilar:
        opts.excludeSimilar === undefined ? false : opts.excludeSimilar,
      customAllowed: opts.customAllowed === undefined ? "" : opts.customAllowed,
      forbid: opts.forbid === undefined ? "" : opts.forbid,
    });
    if (!pool) {
      throw new Error(MSG_EMPTY_POOL);
    }
    return length * Math.log2(pool.length);
  }

  function passphraseEntropy(options) {
    var opts = options || {};
    var words = opts.words;
    var wordlist = opts.wordlist || WORDLIST;
    var includeNumber = opts.includeNumber === undefined ? false : opts.includeNumber;
    var appendSymbol = opts.appendSymbol === undefined ? false : opts.appendSymbol;
    var bits = words * Math.log2(wordlist.length);
    if (includeNumber) {
      bits += Math.log2(10);
    }
    if (appendSymbol) {
      bits += Math.log2(SYMBOLS.length);
    }
    return bits;
  }

  function pronounceableEntropy(length, digits, symbols) {
    if (digits === undefined) digits = true;
    if (symbols === undefined) symbols = true;
    var pairs = Math.floor(length / 2);
    var rem = length % 2;
    var bits = pairs * Math.log2(CONSONANTS.length * VOWELS.length);
    if (rem) {
      bits += Math.log2(CONSONANTS.length);
    }
    if (digits) {
      bits += Math.log2(10);
    }
    if (symbols) {
      bits += Math.log2(SYMBOLS.length);
    }
    return bits;
  }

  function strengthLabel(bits) {
    if (bits < 45) return "very weak";
    if (bits < 60) return "weak";
    if (bits < 80) return "fair";
    if (bits < 128) return "strong";
    return "very strong";
  }

  // ------------------------------------------------------------------
  // Dual export: browser global + CommonJS guard for the node tests.
  // ------------------------------------------------------------------

  var Passagen = {
    AMBIGUOUS: AMBIGUOUS,
    SIMILAR: SIMILAR,
    SYMBOLS: SYMBOLS,
    VOWELS: VOWELS,
    CONSONANTS: CONSONANTS,
    LOWERCASE: LOWERCASE,
    UPPERCASE: UPPERCASE,
    DIGITS: DIGITS,
    WORDLIST: WORDLIST,
    MAX_SAMPLE_ATTEMPTS: MAX_SAMPLE_ATTEMPTS,
    randomInt: randomInt,
    randomIndex: randomIndex,
    choice: choice,
    capitalizeWord: capitalizeWord,
    buildPool: buildPool,
    applyGrouping: applyGrouping,
    generate: generate,
    passphrase: passphrase,
    pronounceable: pronounceable,
    entropyBits: entropyBits,
    passphraseEntropy: passphraseEntropy,
    pronounceableEntropy: pronounceableEntropy,
    strengthLabel: strengthLabel,
  };

  if (typeof window !== "undefined") {
    window.Passagen = Passagen;
  }
  if (typeof module !== "undefined" && module.exports) {
    module.exports = Passagen;
  }
})();