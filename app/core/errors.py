"""Stable localizable failures, without database values in public messages."""


class ServiceError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class AccessDenied(ServiceError):
    pass


class SessionExpired(AccessDenied):
    def __init__(self) -> None:
        super().__init__("session_expired")
