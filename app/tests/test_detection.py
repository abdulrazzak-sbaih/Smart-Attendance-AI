"""Offline real-model tests on geometric drawings plus deterministic failure/tracking cases."""

from dataclasses import replace

import cv2
import numpy as np
import pytest
from PySide6.QtGui import QColor, QImage

from app.tests.synthetic_faces import cartoon_face, cartoon_pair
from app.vision.detector import YuNetDetector, image_to_bgr
from app.vision.quality import assess_quality
from app.vision.tracking import TemporaryTracker, intersection_over_union
from app.vision.types import MAX_FACES, DetectionConfig, DetectionError, FaceBox


def box(x=0, y=0, width=100, height=100, score=0.9):
    return FaceBox(x, y, width, height, score)


@pytest.fixture
def detector():
    instance = YuNetDetector(DetectionConfig())
    yield instance
    instance.close()


def test_real_offline_yunet_detects_one_and_multiple_synthetic_faces(detector, monkeypatch):
    import socket

    monkeypatch.setattr(socket, "socket", lambda *a, **k: pytest.fail("No runtime networking"))
    assert len(detector.detect(cartoon_face())) == 1
    faces = detector.detect(cartoon_pair())
    assert len(faces) == 2
    assert all(face.confidence >= 0.75 for face in faces)
    assert abs(faces[0].x - faces[1].x) > 350
    assert not detector.detect(np.zeros((480, 640, 3), dtype=np.uint8))


def test_confidence_threshold_is_applied():
    detector = YuNetDetector(DetectionConfig(confidence=0.99))
    assert not detector.detect(cartoon_face())
    detector.close()


def test_local_model_missing_or_tampered_is_rejected(tmp_path):
    path = tmp_path / "model.onnx"
    with pytest.raises(DetectionError, match="detection_model_missing"):
        YuNetDetector(DetectionConfig(), path)
    path.write_bytes(b"not the pinned model")
    with pytest.raises(DetectionError, match="detection_model_invalid"):
        YuNetDetector(DetectionConfig(), path)


def test_detector_clips_boxes_discards_invalid_rows_and_suppresses_duplicates(detector):
    row = np.array([-10, -10, 110, 110] + [0] * 10 + [0.9], dtype=np.float32)
    nan = row.copy()
    nan[0] = np.nan
    negative = row.copy()
    negative[2] = -1

    class Rows:
        def setInputSize(self, _size):
            pass

        def detect(self, _frame):
            return 1, np.stack((row, row, nan, negative))

    detector.model = Rows()
    faces = detector.detect(np.zeros((200, 200, 3), np.uint8))
    assert len(faces) == 1
    assert (faces[0].x, faces[0].y, faces[0].width, faces[0].height) == (0, 0, 100, 100)


@pytest.mark.parametrize(
    "shape,dtype",
    [((2, 2), np.uint8), ((2, 2, 4), np.uint8), ((0, 0, 3), np.uint8), ((2, 2, 3), np.float32)],
)
def test_bad_frames_rejected(detector, shape, dtype):
    with pytest.raises(DetectionError):
        detector.detect(np.zeros(shape, dtype))


def test_qimage_conversion_respects_row_stride_and_releases_qimage():
    image = QImage(401, 203, QImage.Format.Format_RGB888)
    image.fill(QColor(20, 70, 130))
    pixels = image_to_bgr(image)
    image.fill(QColor(0, 0, 0))
    assert pixels.shape == (203, 401, 3)
    assert np.all(pixels == [130, 70, 20])
    with pytest.raises(DetectionError):
        image_to_bgr(QImage())


def checkerboard():
    grid = ((np.indices((100, 100)).sum(axis=0) // 4) % 2 * 140 + 60).astype(np.uint8)
    return cv2.cvtColor(grid, cv2.COLOR_GRAY2BGR)


def test_quality_assesses_size_low_light_overexposure_and_blur():
    config = DetectionConfig()
    sharp = checkerboard()
    assert not assess_quality(sharp, box(), config).issues
    blurred = cv2.GaussianBlur(sharp, (25, 25), 10)
    assert "quality_blur" in assess_quality(blurred, box(), config).issues
    assert "quality_dark" in assess_quality(np.zeros_like(sharp), box(), config).issues
    assert "quality_bright" in assess_quality(np.full_like(sharp, 255), box(), config).issues
    assert "quality_small" in assess_quality(sharp, box(width=25, height=25), config).issues
    assert "quality_unclear" in assess_quality(sharp, box(x=200), config).issues


def test_quality_thresholds_are_configurable():
    frame = np.full((100, 100, 3), 40, np.uint8)
    config = DetectionConfig(min_brightness=30, min_sharpness=0, min_face_pixels=30)
    assert not assess_quality(frame, box(width=40, height=40), config).issues


@pytest.mark.parametrize(
    "field,value",
    [
        ("max_fps", 0),
        ("max_fps", 16),
        ("confidence", float("nan")),
        ("track_timeout", -1),
        ("match_iou", 1),
        ("input_size", 10000),
        ("input_size", 200.5),
        ("min_face_pixels", True),
        ("min_sharpness", float("inf")),
        ("min_brightness", -1),
    ],
)
def test_invalid_settings_rejected(field, value):
    with pytest.raises(ValueError):
        replace(DetectionConfig(), **{field: value})


def test_tracker_matches_moving_faces_one_to_one_despite_detection_order():
    tracker = TemporaryTracker()
    first = tracker.update([box(), box(x=200)], 1.0)
    second = tracker.update([box(x=205), box(x=5)], 1.1)
    assert [key for key, _ in first] == [1, 2]
    assert [key for key, _ in second] == [2, 1]
    duplicate = tracker.update([box(x=5), box(x=6)], 1.2)
    assert len(duplicate) == 1 and duplicate[0][0] == 1
    assert intersection_over_union(box(), box(x=200)) == 0


def test_lost_tracks_expire_and_ids_reset_only_on_restart():
    tracker = TemporaryTracker(timeout=1)
    assert tracker.update([box()], 0)[0][0] == 1
    assert tracker.update([], 0.5) == []
    assert tracker.update([box()], 0.9)[0][0] == 1
    tracker.expire(1.9)
    assert not tracker.tracks
    assert tracker.update([box()], 2)[0][0] == 2
    tracker.reset()
    assert not tracker.tracks
    assert tracker.update([box()], 3)[0][0] == 1


def test_track_storage_is_bounded_without_images():
    tracker = TemporaryTracker()
    for frame in range(10):
        visible = tracker.update([box(x=1000 * (i + frame * 64)) for i in range(100)], frame / 20)
        assert len(visible) <= MAX_FACES
        assert len(tracker.tracks) <= 2 * MAX_FACES
    assert all(set(vars(track)) == {"box", "seen"} for track in tracker.tracks.values())
