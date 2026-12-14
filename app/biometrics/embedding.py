"""CPU SFace inference. No disk or network output and no image in the return value."""

import hashlib

import cv2
import numpy as np

from app.biometrics.policy import MODEL_HASH
from app.core.config import PROJECT_ROOT
from app.core.errors import ServiceError

MODEL_PATH = PROJECT_ROOT / "assets/models/face_recognition_sface_2021dec.onnx"


def normalized(vector):
    data = np.asarray(vector, dtype="<f4").reshape(-1)
    if data.size != 128 or not np.isfinite(data).all():
        raise ServiceError("bio_vector_error")
    length = float(np.linalg.norm(data))
    if not np.isfinite(length) or length <= 0:
        raise ServiceError("bio_vector_error")
    return data / length


class SFace:
    def __init__(self, path=MODEL_PATH):
        try:
            with path.open("rb") as source:
                if hashlib.file_digest(source, "sha256").hexdigest() != MODEL_HASH:
                    raise ValueError
            self.net = cv2.FaceRecognizerSF.create(
                str(path), "", cv2.dnn.DNN_BACKEND_OPENCV, cv2.dnn.DNN_TARGET_CPU
            )
        except Exception:
            raise ServiceError("bio_model_error") from None

    def embed(self, frame, row):
        if row is None or row.shape != (15,) or not np.isfinite(row).all():
            raise ServiceError("bio_quality")
        points = row[4:14].reshape(5, 2)
        if (
            np.any(points < 0)
            or np.any(points >= frame.shape[1::-1])
            or np.linalg.matrix_rank(points - points.mean(axis=0)) < 2
        ):
            raise ServiceError("bio_quality")
        try:
            crop = self.net.alignCrop(frame, row)
            return normalized(self.net.feature(crop))
        except cv2.error:
            raise ServiceError("bio_model_error") from None
