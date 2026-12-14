"""Ephemeral trust fixture for isolated synthetic databases only. No deployed authority."""

import json
import platform
from datetime import UTC, datetime, timedelta

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.biometrics import policy
from app.camera.types import CameraDevice, CameraMode
from app.tests.fake_camera import FakeCamera
from app.tests.synthetic_faces import as_qimage, cartoon_face


class DrawingCamera(FakeCamera):
    def __init__(self):
        super().__init__()
        mode = CameraMode(400, 400, 15, 15, 1)
        self.devices = [CameraDevice("synthetic", "Synthetic drawing  ·  No webcam", (mode,))]
        self.drawing = as_qimage(cartoon_face())

    def take_frame(self):
        packet = super().take_frame()
        return (self.drawing, packet[1], packet[2]) if packet else None


class SyntheticIssuer:
    def __init__(self, directory, username):
        self.directory = directory
        self.path = directory / "biometric-approval.json"
        self.public = directory / "test-ed25519.pub"
        self.private = Ed25519PrivateKey.generate()
        self.public.write_bytes(self.private.public_key().public_bytes_raw())
        now = datetime.now(UTC)
        # Deliberately fictitious validation metadata for exercising the policy parser.
        # These numbers are fixtures only and never constitute real measurements.
        self.doc = dict(
            reference="SYNTHETIC-ONLY",
            purpose=policy.PURPOSE,
            policy_version=policy.POLICY_VERSION,
            model_sha256=policy.MODEL_HASH,
            host=platform.node(),
            directory=str(directory.resolve()),
            administrators=[username],
            valid_from=(now - timedelta(minutes=1)).isoformat(),
            expires=(now + timedelta(hours=1)).isoformat(),
            enrollment=True,
            recognition=True,
            validation=dict(
                consented=True,
                held_out=True,
                dataset_ref="MOCK-SCHEMA-TEST",
                model_sha256=policy.MODEL_HASH,
                genuine_trials=2,
                impostor_trials=2,
                gallery_size=5,
                false_accepts=0,
                false_rejects=0,
                operating_point=dict(threshold=0.8, margin=0.15, frames=3),
            ),
        )
        self.sign()

    def sign(self):
        payload = json.dumps(self.doc).encode()
        self.path.write_bytes(payload)
        self.path.with_suffix(".json.sig").write_bytes(self.private.sign(payload))
