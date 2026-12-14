"""Exclusive camera ownership across threads and Windows application instances."""

import ctypes
import hashlib
import os
from threading import Lock

from app.camera.types import CameraError


class CameraLease:
    _lock = Lock()
    _held: set[str] = set()

    def __init__(self, identifier: str):
        self.identifier = identifier
        self.handle = None
        self.owned = False
        self.registered = False

    def acquire(self):
        with self._lock:
            if self.identifier in self._held:
                raise CameraError("camera_busy")
            self._held.add(self.identifier)
            self.registered = True
        try:
            if os.name == "nt":
                from ctypes import wintypes

                self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
                self.kernel.CreateMutexW.argtypes = [
                    ctypes.c_void_p,
                    wintypes.BOOL,
                    wintypes.LPCWSTR,
                ]
                self.kernel.CreateMutexW.restype = wintypes.HANDLE
                self.kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
                self.kernel.WaitForSingleObject.restype = wintypes.DWORD
                self.kernel.ReleaseMutex.argtypes = [wintypes.HANDLE]
                self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
                digest = hashlib.sha256(self.identifier.encode()).hexdigest()
                self.handle = self.kernel.CreateMutexW(
                    None, False, "Local\\SmartAttendance-" + digest
                )
                if not self.handle or self.kernel.WaitForSingleObject(self.handle, 0) not in (
                    0,
                    0x80,
                ):
                    raise CameraError("camera_busy")
            self.owned = True
        except BaseException:
            self.release()
            raise

    def release(self):
        if self.handle:
            if self.owned:
                self.kernel.ReleaseMutex(self.handle)
            self.kernel.CloseHandle(self.handle)
            self.handle = None
        with self._lock:
            if self.registered:
                self._held.discard(self.identifier)
                self.registered = False
        self.owned = False
