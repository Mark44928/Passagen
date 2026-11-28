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

WORDLIST = (
    "correct horse battery staple happy penguin tux kernel matrix pixel cloud "
    "forest river stone wind fire earth water light dark star moon sun tree "
    "book page code data byte bit node link path root user admin guest "
    "apple orange lemon melon peach berry grape cherry plum pear fig date "
    "cat dog bird fish bear wolf fox deer mouse rabbit turtle snake "
    "red blue green gold silver bronze copper iron steel stone wood glass"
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
    return chars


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
    pool = _build_pool(upper, lower, digits, symbols, exclude_ambiguous, exclude_similar, custom_allowed, forbid)
    if not pool:
        pool = string.ascii_lowercase
    results = []
    for _ in range(count):
        while True:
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
    return results if count > 1 else results[0]


def passphrase(
    words: int = 4,
    separator: str = "-",
    capitalize: bool = False,
    include_number: bool = False,
    append_symbol: bool = False,
    wordlist: list[str] | None = None,
) -> str:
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
        pool = string.ascii_lowercase
    return length * math.log2(len(pool))


def passphrase_entropy(words: int, wordlist: list[str] | None = None) -> float:
    wl = wordlist or WORDLIST
    return words * math.log2(len(wl))