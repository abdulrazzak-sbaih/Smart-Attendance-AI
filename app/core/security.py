"""Argon2id hashing and bounded validation. No password or token logging."""

import re
from datetime import UTC, datetime

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from argon2.low_level import Type

from app.core.errors import ServiceError

HASHER = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4, type=Type.ID)


def utcnow() -> datetime:
    """SQLite stores UTC as naive datetimes; the UI labels audit times as UTC."""
    return datetime.now(UTC).replace(tzinfo=None)


def hash_password(password: str) -> str:
    if not isinstance(password, str) or not 12 <= len(password) <= 128 or not password.strip():
        raise ServiceError("password_length")
    return HASHER.hash(password)


def verify_password(encoded: str, password: str) -> bool:
    if not isinstance(password, str) or len(password) > 128:
        return False
    try:
        return HASHER.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False


def username_key(value: str) -> str:
    if not isinstance(value, str):
        raise ServiceError("username_format")
    value = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,63}", value):
        raise ServiceError("username_format")
    return value


def required(value: str, maximum: int = 160) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
        raise ServiceError("invalid_input")
    return value.strip()


def year(value: int) -> int:
    if type(value) is not int or not 1 <= value <= 8:
        raise ServiceError("invalid_year")
    return value


def email_or_none(value: str | None) -> str | None:
    if value is not None and not isinstance(value, str):
        raise ServiceError("invalid_email")
    if not value or not value.strip():
        return None
    value = value.strip()
    if len(value) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
        raise ServiceError("invalid_email")
    return value
