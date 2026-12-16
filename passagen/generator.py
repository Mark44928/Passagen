"""Extremely customizable password generation for Passagen (stdlib only).

Modes: random characters, passphrase (diceware-style), pronounceable syllables.
Options: per-set toggles + minimums, ambiguous/similar exclusion, custom
allowed/forbidden chars, max-consecutive, grouping separators, passphrase
case/number/symbol, and entropy estimation.
"""

from __future__ import annotations

import math
import secrets
import string

AMBIGUOUS = "Il1O0o"
SIMILAR = "iIlL1oO0"
SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?"
VOWELS = "aeiou"
CONSONANTS = "bcdfghjklmnpqrstvwxyz"

# Bound on the rejection sampler per password. Tight minimum-count constraints
# can make the per-attempt success probability vanishingly small (an unbounded
# loop would hang forever); beyond this cap the constraints are reported as
# too restrictive instead. 50k attempts still cover realistic cases such as
# min_digits=8 out of length=16.
_MAX_SAMPLE_ATTEMPTS = 50_000

WORDLIST = (
    "correct horse battery staple happy penguin tux kernel matrix pixel cloud "
    "forest river stone wind fire earth water light dark star moon sun tree "
    "book page code data byte bit node link path root user admin guest "
    "apple orange lemon melon peach berry grape cherry plum pear fig date "
    "cat dog bird fish bear wolf fox deer mouse rabbit turtle snake "
    "red blue green gold silver bronze copper iron steel wood glass"
).split()


def _build_pool(
    upper, lower, digits, symbols, exclude_ambiguous, exclude_similar, custom_allowed, forbid
) -> str:
    sets = []
    if lower:
        sets.append(string.ascii_lowercase)
    if upper:
        sets.append(string.ascii_uppercase)
    if digits:
        sets.append(string.digits)
    if symbols:
        sets.append(SYMBOLS)
    if custom_allowed:
        sets.append(custom_allowed)
    chars = "".join(sets)
    if exclude_ambiguous:
        chars = "".join(c for c in chars if c not in AMBIGUOUS)
    if exclude_similar:
        chars = "".join(c for c in chars if c not in SIMILAR)
    if forbid:
        chars = "".join(c for c in chars if c not in forbid)
    # Overlapping sets (e.g. custom characters that are already present in an
    # enabled set) would otherwise bias sampling towards the duplicated
    # characters and inflate the entropy estimate.
    return "".join(dict.fromkeys(chars))


def _apply_grouping(chars: str, separator: str, group_size: int) -> str:
    if not separator or group_size <= 0:
        return chars
    return separator.join(chars[i : i + group_size] for i in range(0, len(chars), group_size))


def generate(
    length: int = 16,
    upper: bool = True,
    lower: bool = True,
    digits: bool = True,
    symbols: bool = True,
    exclude_ambiguous: bool = True,
    exclude_similar: bool = False,
    min_digits: int = 0,
    min_symbols: int = 0,
    custom_allowed: str = "",
    forbid: str = "",
    max_consecutive: int = 0,
    separator: str = "",
    group_size: int = 0,
    count: int = 1,
) -> list[str] | str:
    if length < 1:
        raise ValueError("length must be at least 1")
    if count < 1:
        raise ValueError("count must be at least 1")
    pool = _build_pool(upper, lower, digits, symbols, exclude_ambiguous, exclude_similar, custom_allowed, forbid)
    if not pool:
        raise ValueError(
            "empty character pool: enable at least one character set "
            "(upper/lower/digits/symbols) or add characters with custom "
            "(and check forbid/exclusions)"
        )
    # Fail fast on constraints the pool can never satisfy — the rejection
    # sampling loop below would otherwise spin forever.
    if min_digits > 0 and not any(c in string.digits for c in pool):
        raise ValueError(
            "min-digits cannot be satisfied: the character pool contains no digits"
        )
    if min_symbols > 0 and not any(c in SYMBOLS for c in pool):
        raise ValueError(
            "min-symbols cannot be satisfied: the character pool contains no symbols"
        )
    if min_digits + min_symbols > length:
        raise ValueError(
            "min-digits + min-symbols exceed the password length"
        )
    if max_consecutive == 1:
        raise ValueError(
            "max-consecutive 1 is unsatisfiable: every password contains runs "
            "of at least one character (use 2 to forbid adjacent repeats)"
        )
    if max_consecutive > 1 and len(set(pool)) < 2 and length >= max_consecutive:
        raise ValueError(
            "max-consecutive cannot be satisfied: the character pool has "
            "fewer than two distinct characters"
        )
    results = []
    for _ in range(count):
        for _attempt in range(_MAX_SAMPLE_ATTEMPTS):
            chars = [secrets.choice(pool) for _ in range(length)]
            if max_consecutive > 0:
                ok = all(
                    sum(1 for k in range(max(0, i - max_consecutive + 1), i + 1) if chars[k] == chars[i]) < max_consecutive
                    for i in range(len(chars))
                )
                if not ok:
                    continue
            if min_digits > 0 and sum(c in string.digits for c in chars) < min_digits:
                continue
            if min_symbols > 0 and sum(c in SYMBOLS for c in chars) < min_symbols:
                continue
            results.append(_apply_grouping("".join(chars), separator, group_size))
            break
        else:
            raise ValueError(
                "could not sample a password matching the constraints within "
                f"{_MAX_SAMPLE_ATTEMPTS} attempts; relax min-digits, "
                "min-symbols or max-consecutive"
            )
    return results if count > 1 else results[0]


def passphrase(
    words: int = 4,
    separator: str = "-",
    capitalize: bool = False,
    include_number: bool = False,
    append_symbol: bool = False,
    wordlist: list[str] | None = None,
) -> str:
    if words < 1:
        raise ValueError("words must be at least 1")
    wl = wordlist or WORDLIST
    picked = [secrets.choice(wl) for _ in range(words)]
    if capitalize:
        picked = [w.capitalize() for w in picked]
    if include_number:
        i = secrets.randbelow(len(picked))
        picked[i] = picked[i] + str(secrets.randbelow(10))
    out = separator.join(picked)
    if append_symbol:
        out += secrets.choice(SYMBOLS)
    return out


def pronounceable(length: int = 14, upper: bool = True, digits: bool = True, symbols: bool = True) -> str:
    if length < 1:
        raise ValueError("length must be at least 1")
    out = []
    while len(out) < length:
        out.append(secrets.choice(CONSONANTS))
        out.append(secrets.choice(VOWELS))
    s = "".join(out[:length])
    if upper:
        s = s.capitalize()
    if digits:
        s += str(secrets.randbelow(10))
    if symbols:
        s += secrets.choice(SYMBOLS)
    return s


def pronounceable_entropy(length: int, digits: bool = True, symbols: bool = True) -> float:
    """Entropy of a pronounceable password: syllable pairs, plus digit/symbol tails.

    capitalize() is deterministic and contributes no entropy.
    """
    pairs, rem = divmod(length, 2)
    bits = pairs * math.log2(len(CONSONANTS) * len(VOWELS))
    if rem:
        bits += math.log2(len(CONSONANTS))
    if digits:
        bits += math.log2(10)
    if symbols:
        bits += math.log2(len(SYMBOLS))
    return bits


def entropy_bits(
    length: int = 16,
    upper: bool = True,
    lower: bool = True,
    digits: bool = True,
    symbols: bool = True,
    exclude_ambiguous: bool = True,
    exclude_similar: bool = False,
    custom_allowed: str = "",
    forbid: str = "",
) -> float:
    pool = _build_pool(upper, lower, digits, symbols, exclude_ambiguous, exclude_similar, custom_allowed, forbid)
    if not pool:
        raise ValueError(
            "empty character pool: enable at least one character set "
            "(upper/lower/digits/symbols) or add characters with custom "
            "(and check forbid/exclusions)"
        )
    return length * math.log2(len(pool))


def passphrase_entropy(
    words: int,
    wordlist: list[str] | None = None,
    include_number: bool = False,
    append_symbol: bool = False,
) -> float:
    """Entropy of a passphrase; counts the appended digit/symbol when used."""
    wl = wordlist or WORDLIST
    bits = words * math.log2(len(wl))
    if include_number:
        bits += math.log2(10)
    if append_symbol:
        bits += math.log2(len(SYMBOLS))
    return bits


def strength_label(bits: float) -> str:
    """Map an entropy value (in bits) to a human-readable strength label."""
    if bits < 45:
        return "very weak"
    if bits < 60:
        return "weak"
    if bits < 80:
        return "fair"
    if bits < 128:
        return "strong"
    return "very strong"