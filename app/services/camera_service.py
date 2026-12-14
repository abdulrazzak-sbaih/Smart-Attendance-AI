"""Permission boundary for local preview; no attendance or biometric authorization."""

from app.services.base import SecuredService


class CameraService(SecuredService):
    def authorize(self):
        with self.operation("camera.preview"):
            pass  # Both existing authenticated roles may use local preview.
