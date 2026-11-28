"""Vault storage and crypto for Passagen (stdlib only)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets

PBKDF2_ITERATIONS = 200_000
KEY_LEN = 32


def _derive_key(master: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", master.encode("utf-8"), salt, PBKDF2_ITERATIONS, KEY_LEN)


def _keystream_xor(key: bytes, nonce: bytes, data: bytes) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < len(data):
        block = hashlib.sha256(key + nonce + counter.to_bytes(8, "big")).digest()
        out.extend(block)
        counter += 1
    return bytes(a ^ b for a, b in zip(data, bytes(out)))


def encrypt(master: str, plaintext: str) -> dict:
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(16)
    key = _derive_key(master, salt)
    ct = _keystream_xor(key, nonce, plaintext.encode("utf-8"))
    mac = hmac.new(key, nonce + ct, hashlib.sha256).hexdigest()
    return {
        "v": 1,
        "salt": base64.b64encode(salt).decode(),
        "nonce": base64.b64encode(nonce).decode(),
        "ct": base64.b64encode(ct).decode(),
        "mac": mac,
    }


def decrypt(master: str, blob: dict) -> str:
    salt = base64.b64decode(blob["salt"])
    nonce = base64.b64decode(blob["nonce"])
    ct = base64.b64decode(blob["ct"])
    key = _derive_key(master, salt)
    expected = hmac.new(key, nonce + ct, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, blob["mac"]):
        raise ValueError("wrong master password or corrupted vault")
    return _keystream_xor(key, nonce, ct).decode("utf-8")


class Vault:
    def __init__(self, path: str):
        self.path = path
        self._data: dict | None = None
        self._master: str | None = None

    def exists(self) -> bool:
        return os.path.isfile(self.path)

    def unlock(self, master: str) -> None:
        with open(self.path, encoding="utf-8") as fh:
            blob = json.load(fh)
        self._data = json.loads(decrypt(master, blob))
        self._master = master

    def create(self, master: str) -> None:
        self._data = {"entries": []}
        self._master = master
        self.save()

    def save(self) -> None:
        if self._data is None or self._master is None:
            raise RuntimeError("vault is locked")
        blob = encrypt(self._master, json.dumps(self._data))
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(blob, fh)
        os.replace(tmp, self.path)

    @property
    def entries(self) -> list[dict]:
        return self._data["entries"]

    def add(self, entry: dict) -> None:
        self.entries.append(entry)
        self.save()

    def update(self, index: int, entry: dict) -> None:
        self.entries[index] = entry
        self.save()

    def delete(self, index: int) -> None:
        del self.entries[index]
        self.save()

    def find(self, title: str) -> int | None:
        for i, e in enumerate(self.entries):
            if e["title"].lower() == title.lower():
                return i
        return None