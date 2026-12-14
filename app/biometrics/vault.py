"""One random AES-256-GCM key per enrollment, wrapped for the current Windows user."""

import ctypes
import json
import os
from ctypes import wintypes

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.errors import ServiceError


class _Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]


def _dpapi(data: bytes, *, protect: bool) -> bytes:
    if os.name != "nt":
        raise ServiceError("bio_key_error")
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    free = ctypes.WinDLL("kernel32", use_last_error=True).LocalFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = ctypes.c_void_p
    operation = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    operation.argtypes = [
        ctypes.POINTER(_Blob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_Blob),
    ]
    operation.restype = wintypes.BOOL
    buffer = ctypes.create_string_buffer(data)
    source = _Blob(len(data), ctypes.addressof(buffer))
    output = _Blob()
    try:
        # CRYPTPROTECT_UI_FORBIDDEN only. Never use CRYPTPROTECT_LOCAL_MACHINE.
        if not operation(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(output)):
            raise ServiceError("bio_key_error")
        return ctypes.string_at(output.data, output.size)
    finally:
        ctypes.memset(buffer, 0, len(data))
        if output.data:
            ctypes.memset(output.data, 0, output.size)
            free(output.data)


def _context(row):
    return json.dumps(
        [
            "smart-attendance/template/v1",
            row.student_id,
            row.consent_id,
            row.model_version,
            row.approval_ref,
            row.enrolled_by,
            row.enrolled_at.isoformat(),
        ],
        separators=(",", ":"),
    ).encode()


def seal(row, plaintext: bytes):
    if len(plaintext) != 512:
        raise ServiceError("bio_vector_error")
    try:
        key = AESGCM.generate_key(bit_length=256)
        row.protected_key = _dpapi(key, protect=True)
        row.nonce = os.urandom(12)
        row.ciphertext = AESGCM(key).encrypt(row.nonce, plaintext, _context(row))
    except Exception:
        raise ServiceError("bio_key_error") from None


def unseal(row) -> bytes:
    try:
        key = _dpapi(row.protected_key, protect=False)
        if len(key) != 32 or len(row.nonce) != 12 or len(row.ciphertext) != 528:
            raise ValueError
        return AESGCM(key).decrypt(row.nonce, row.ciphertext, _context(row))
    except Exception:
        raise ServiceError("bio_key_error") from None
