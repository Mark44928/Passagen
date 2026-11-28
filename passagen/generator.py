"""Password generation with options."""

from __future__ import annotations

import secrets
import string

AMBIGUOUS = "Il1O0o"


def generate(length: int = 16, digits: bool = True, symbols: bool = True, exclude_ambiguous: bool = True) -> str:
    pools = [string.ascii_lowercase, string.ascii_uppercase]
    if digits:
        pools.append(string.digits)
    if symbols:
        pools.append("!@#$%^&*()-_=+[]{};:,.?")
    if exclude_ambiguous:
        pools = ["".join(c for c in p if c not in AMBIGUOUS) for p in pools]
    pools = [p for p in pools if p]
    if not pools:
        pools = [string.ascii_lowercase]
    all_chars = "".join(pools)
    while True:
        pw = [secrets.choice(all_chars) for _ in range(length)]
        if all(any(c in p for c in pw) for p in pools):
            return "".join(pw)


def passphrase(words: int = 4, separator: str = "-") -> str:
    wordlist = (
        "correct horse battery staple happy penguin tux kernel matrix pixel cloud "
        "forest river stone wind fire earth water light dark star moon sun tree "
        "book page code data byte bit node link path root user admin guest"
    ).split()
    return separator.join(secrets.choice(wordlist) for _ in range(words))