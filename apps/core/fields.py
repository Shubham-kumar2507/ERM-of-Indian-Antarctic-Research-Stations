"""Custom encrypted Django model fields for sensitive medical and PII data."""

from __future__ import annotations

from typing import Any

from django.db import models

from .crypto import decrypt_value, encrypt_value


class EncryptedTextField(models.TextField):
    """TextField transparently encrypted at rest using Fernet (AES-128-CBC + HMAC-SHA256)."""

    def get_prep_value(self, value: Any) -> Any:
        if value is None:
            return value
        return encrypt_value(str(value))

    def from_db_value(self, value: Any, expression: Any, connection: Any) -> Any:
        if value is None:
            return value
        return decrypt_value(str(value))

    def to_python(self, value: Any) -> Any:
        if value is None:
            return value
        return decrypt_value(str(value))


class EncryptedCharField(models.CharField):
    """CharField transparently encrypted at rest (stores base64 token in DB)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("max_length", 255)
        super().__init__(*args, **kwargs)

    def get_prep_value(self, value: Any) -> Any:
        if value is None:
            return value
        return encrypt_value(str(value))

    def from_db_value(self, value: Any, expression: Any, connection: Any) -> Any:
        if value is None:
            return value
        return decrypt_value(str(value))

    def to_python(self, value: Any) -> Any:
        if value is None:
            return value
        return decrypt_value(str(value))
