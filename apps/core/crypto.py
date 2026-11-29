"""Symmetric AES/Fernet encryption helpers for confidential station and medical data."""

from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


def _get_fernet() -> Fernet:
    """Derive a deterministic Fernet key from FIELD_ENCRYPTION_KEY or SECRET_KEY."""
    configured = getattr(settings, "FIELD_ENCRYPTION_KEY", "") or ""
    if configured:
        raw_key = configured.encode("utf-8")
    else:
        raw_key = settings.SECRET_KEY.encode("utf-8")
    digest = hashlib.sha256(raw_key).digest()
    fernet_key = base64.urlsafe_b64encode(digest)
    return Fernet(fernet_key)


def encrypt_value(plaintext: str) -> str:
    """Encrypt plaintext into a prefixed base64 token."""
    if not plaintext:
        return ""
    if plaintext.startswith("enc::"):
        return plaintext
    token = _get_fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")
    return f"enc::{token}"


def decrypt_value(ciphertext: str) -> str:
    """Decrypt a prefixed token back into plaintext (graceful on legacy unencrypted text)."""
    if not ciphertext:
        return ""
    if not ciphertext.startswith("enc::"):
        return ciphertext
    token = ciphertext[5:].encode("ascii")
    try:
        return _get_fernet().decrypt(token).decode("utf-8")
    except InvalidToken:
        return "[ENCRYPTED — KEY MISMATCH]"
