"""Immediate local notifications plus independent cross-process invalidation."""

import sqlite3
from threading import RLock
from weakref import WeakKeyDictionary

from app.core.errors import ServiceError


class DisplayGuard:
    """Read a committed gallery and user version, including during a stalled feed."""

    def __init__(self, path, user_id):
        self.user_id = user_id
        self.connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=0)
        try:
            self.baseline = self._read()
            if self.baseline is None:
                raise ServiceError("bio_expired")
        except Exception:
            self.close()
            raise

    def _read(self):
        return self.connection.execute(
            "SELECT e.revision, u.password_version, u.username "
            "FROM security_epoch e JOIN users u ON u.id=? "
            "WHERE e.id=1 AND u.active=1 AND u.role='administrator'",
            (self.user_id,),
        ).fetchone()

    def current(self):
        try:
            return self._read() == self.baseline
        except sqlite3.Error:
            return False

    def close(self):
        self.connection.close()


_lock = RLock()
_listeners = WeakKeyDictionary()


def subscribe(path, listener):
    with _lock:
        _listeners[listener] = path.resolve()


def invalidate(path):
    """Other processes independently check the revision on each display tick."""
    path = path.resolve()
    with _lock:
        targets = [obj for obj, db in _listeners.items() if db == path]
    for target in targets:
        try:
            target.biometric_invalidated.emit()
        except RuntimeError:
            # The parent window may already have destroyed the native QObject.
            with _lock:
                _listeners.pop(target, None)
