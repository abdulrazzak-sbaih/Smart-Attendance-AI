"""Native local preview with optional transient detection overlays. No image outputs."""

from collections import Counter
from time import monotonic

from PySide6.QtCore import QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from app.core.errors import ServiceError
from app.ui.dialogs.detection_settings import DetectionSettingsDialog
from app.ui.i18n import tr
from app.ui.widgets.biometrics import BiometricControls, match_label
from app.ui.widgets.common import Panel, label
from app.vision.types import MAX_RESULT_AGE


class PreviewSurface(QWidget):
    def __init__(self, language, parent=None):
        super().__init__(parent)
        self.language = language
        self.image = QImage()
        self.detection_result = None
        self.displayed_frames = 0
        self.setMinimumHeight(250)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setAccessibleName(tr("live", language))

    def sizeHint(self):
        return QSize(480, 300)

    def show_frame(self, image):
        self.image = image
        self.displayed_frames += 1
        self.update()

    def clear(self):
        self.image = QImage()
        self.detection_result = None
        self.update()

    def set_detection_result(self, result):
        self.detection_result = result
        self.update()

    @staticmethod
    def overlay_rect(box, target, source_size):
        sx, sy = target.width() / source_size[0], target.height() / source_size[1]
        return QRectF(
            target.x() + box.x * sx, target.y() + box.y * sy, box.width * sx, box.height * sy
        )

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#080e19"))
        if self.image.isNull():
            painter.setPen(QColor("#91a2be"))
            painter.drawText(
                self.rect().adjusted(24, 24, -24, -24),
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                tr("camera_preview_empty", self.language),
            )
        else:
            size = self.image.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
            target = self.rect()
            target.setSize(size)
            target.moveCenter(self.rect().center())
            painter.drawImage(target, self.image)
            result = self.detection_result
            if (
                result
                and result.frame_size == (self.image.width(), self.image.height())
                and monotonic() - result.captured_at <= MAX_RESULT_AGE
            ):
                painter.setClipRect(target)
                for face in result.faces:
                    box = self.overlay_rect(face.box, target, result.frame_size)
                    color = QColor("#f2be67" if face.quality.issues else "#57d4b0")
                    painter.setPen(QPen(color, 2))
                    painter.drawRect(box)
                    title = tr(
                        "detection_track",
                        self.language,
                        id=face.track_id,
                        confidence=face.box.confidence,
                    )
                    detail = " · ".join(tr(key, self.language) for key in face.quality.issues)
                    match = result.matches.get(face.track_id)
                    lines = [title]
                    if match:
                        lines.append(match_label(match, self.language))
                    if detail:
                        lines.append(detail)
                    metrics = painter.fontMetrics()
                    widest = max(metrics.horizontalAdvance(line) for line in lines)
                    label_width = min(target.width(), max(220, min(390, widest + 18)))
                    label_height = metrics.lineSpacing() * len(lines) + 8
                    text = "\n".join(
                        metrics.elidedText(
                            line, Qt.TextElideMode.ElideMiddle, int(label_width) - 10
                        )
                        for line in lines
                    )
                    label_box = QRectF(
                        max(target.x(), min(box.x(), target.right() - label_width)),
                        max(target.y(), min(box.y(), target.bottom()) - label_height),
                        label_width,
                        label_height,
                    )
                    painter.fillRect(label_box, QColor(8, 14, 25, 225))
                    painter.setPen(color)
                    painter.drawText(
                        label_box.adjusted(5, 2, -5, -2),
                        Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextWordWrap,
                        text,
                    )


class CameraPage(QWidget):
    failure = Signal(str)

    def __init__(self, controller, language, *, admin=False):
        super().__init__()
        self.controller, self.language = controller, language
        self.setObjectName("cameraPage")
        body = QVBoxLayout(self)
        body.setContentsMargins(28, 24, 28, 24)
        body.setSpacing(14)
        heading = QHBoxLayout()
        heading.addWidget(label(tr("live", language), "title"), 1)
        self.status = label("", "badge", True)
        heading.addWidget(self.status)
        body.addLayout(heading)
        body.addWidget(label(tr("camera_intro", language), "muted", True))
        body.addWidget(label(tr("camera_privacy", language), "muted", True))
        controls = Panel()
        grid = QGridLayout()
        self.devices = QComboBox()
        self.resolutions = QComboBox()
        self.fps = QComboBox()
        for combo, key in (
            (self.devices, "select_camera"),
            (self.resolutions, "camera_resolution"),
            (self.fps, "camera_fps"),
        ):
            combo.setAccessibleName(tr(key, language))
            combo.setObjectName(key)
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            combo.setMinimumContentsLength(12)
            combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        grid.addWidget(label(tr("select_camera", language)), 0, 0)
        grid.addWidget(self.devices, 0, 1, 1, 3)
        grid.addWidget(label(tr("camera_resolution", language)), 1, 0)
        grid.addWidget(self.resolutions, 1, 1)
        grid.addWidget(label(tr("camera_fps", language)), 1, 2)
        grid.addWidget(self.fps, 1, 3)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        controls.body.addLayout(grid)
        controls.body.addWidget(label(tr("camera_settings_hint", language), "muted", True))
        actions = QHBoxLayout()
        self.start_button = QPushButton(tr("start_camera", language))
        self.start_button.setObjectName("startCamera")
        self.start_button.setProperty("role", "primary")
        self.stop_button = QPushButton(tr("stop_camera", language))
        self.stop_button.setObjectName("stopCamera")
        self.refresh_button = QPushButton(tr("refresh_cameras", language))
        self.refresh_button.setObjectName("refreshCameras")
        for button in (self.start_button, self.stop_button, self.refresh_button):
            actions.addWidget(button)
        controls.body.addLayout(actions)
        body.addWidget(controls)
        detection_controls = QHBoxLayout()
        self.detection_toggle = QCheckBox(tr("enable_detection", language))
        self.detection_toggle.setObjectName("enableDetection")
        self.detection_settings = QPushButton(tr("detection_settings", language))
        self.detection_settings.setObjectName("detectionSettings")
        detection_controls.addWidget(self.detection_toggle)
        detection_controls.addStretch()
        detection_controls.addWidget(self.detection_settings)
        body.addLayout(detection_controls)
        self.biometric = BiometricControls(controller, language, admin)
        self.biometric.failure.connect(self.failure.emit)
        body.addWidget(self.biometric)
        self.detection_summary = label(tr("detection_off", language), "section", True)
        self.detection_performance = label("", "muted", True)
        self.quality_feedback = label("", "muted", True)
        body.addWidget(self.detection_summary)
        body.addWidget(self.detection_performance)
        body.addWidget(self.quality_feedback)
        self.message = label("", "warning", True)
        body.addWidget(self.message)
        self.preview = PreviewSurface(language)
        body.addWidget(self.preview, 1)
        self.metrics = label(tr("camera_metrics_empty", language), "muted", True)
        body.addWidget(self.metrics)
        body.addWidget(label(tr("detection_note", language), "muted", True))
        self.devices.currentIndexChanged.connect(self.select_device)
        self.resolutions.currentIndexChanged.connect(self.select_resolution)
        self.start_button.clicked.connect(self.start_camera)
        self.stop_button.clicked.connect(controller.stop_camera)
        self.refresh_button.clicked.connect(self.discover)
        self.detection_toggle.toggled.connect(self.toggle_detection)
        self.detection_settings.clicked.connect(self.configure_detection)
        controller.detection.changed.connect(self.update_detection)
        controller.devices_changed.connect(self.update_devices)
        controller.state_changed.connect(self.update_state)
        controller.error_changed.connect(self.update_error)
        controller.metrics_changed.connect(self.update_metrics)
        self.frame_timer = QTimer(self)
        self.frame_timer.setInterval(33)
        self.frame_timer.timeout.connect(self.present_frame)
        self.update_devices(controller.devices)
        self.update_state(controller.state)
        self.update_error(controller.error)
        self.update_detection()

    def toggle_detection(self, enabled):
        try:
            self.controller.enable_detection(enabled)
        except ServiceError as error:
            self.failure.emit(error.code)
        except (SQLAlchemyError, OSError):
            self.failure.emit("storage_error")
        self.update_detection()

    def configure_detection(self):
        detector = self.controller.detection
        dialog = DetectionSettingsDialog(detector.config, self.language, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            try:
                detector.configure(dialog.values())
            except ServiceError as error:
                self.failure.emit(error.code)
            except (SQLAlchemyError, OSError):
                self.failure.emit("storage_error")
            except ValueError:
                self.failure.emit("invalid_input")

    def update_detection(self):
        detector = self.controller.detection
        self.detection_toggle.blockSignals(True)
        self.detection_toggle.setChecked(detector.enabled)
        self.detection_toggle.blockSignals(False)
        stopping = detector.thread is not None and not detector.enabled
        self.detection_toggle.setEnabled(self.controller.state == "camera_active" and not stopping)
        self.detection_settings.setEnabled(detector.thread is None)
        result = detector.result
        self.preview.set_detection_result(result)
        if result is None:
            self.detection_summary.setText(tr(detector.status, self.language))
            self.detection_performance.clear()
            self.quality_feedback.clear()
            return
        self.detection_summary.setText(
            tr(
                "detection_single" if len(result.faces) == 1 else "detection_summary",
                self.language,
                count=len(result.faces),
                fps=result.fps,
                latency=result.latency_ms,
            )
        )
        self.detection_performance.setText(
            tr(
                "detection_cpu",
                self.language,
                cpu=result.cpu_percent,
                age=max(0, monotonic() - result.captured_at) * 1000,
            )
        )
        warnings = Counter(issue for face in result.faces for issue in face.quality.issues)
        if warnings:
            detail = " · ".join(
                f"{tr(key, self.language)} ({count})" for key, count in warnings.items()
            )
            self.quality_feedback.setText(tr("quality_counts", self.language, details=detail))
        else:
            self.quality_feedback.setText(
                tr(
                    "quality_ok" if result.faces else "quality_none",
                    self.language,
                )
            )

    def discover(self):
        try:
            self.controller.discover()
        except ServiceError as error:
            self.failure.emit(error.code)
        except (SQLAlchemyError, OSError):
            self.failure.emit("storage_error")

    def update_devices(self, devices):
        previous = self.devices.currentData()
        self.devices.blockSignals(True)
        self.devices.clear()
        for device in devices:
            suffix = (
                "camera_builtin"
                if device.likely_builtin
                else ("camera_default" if device.is_default else "")
            )
            title = device.name + (" · " + tr(suffix, self.language) if suffix else "")
            self.devices.addItem(title, device.identifier)
        if not devices:
            self.devices.addItem(tr("camera_none", self.language), None)
        self.devices.setCurrentIndex(max(0, self.devices.findData(previous)))
        self.devices.blockSignals(False)
        self.select_device()

    def selected_device(self):
        return next(
            (d for d in self.controller.devices if d.identifier == self.devices.currentData()), None
        )

    def select_device(self):
        device = self.selected_device()
        previous = self.resolutions.currentData()
        self.resolutions.blockSignals(True)
        self.resolutions.clear()
        sizes = sorted({(m.width, m.height) for m in device.modes}, reverse=True) if device else []
        for width, height in sizes:
            self.resolutions.addItem(f"\u2066{width} × {height}\u2069", f"{width}x{height}")
        if not sizes:
            self.resolutions.addItem(tr("camera_no_formats", self.language), None)
        # Conservative default: 640x480 if offered, otherwise the largest <=720p.
        default = (
            (640, 480)
            if (640, 480) in sizes
            else next(
                (s for s in sizes if s[0] <= 1280 and s[1] <= 720), sizes[0] if sizes else None
            )
        )
        self.resolutions.setCurrentIndex(
            max(
                0,
                self.resolutions.findData(
                    previous
                    if previous in {f"{w}x{h}" for w, h in sizes}
                    else (f"{default[0]}x{default[1]}" if default else None)
                ),
            )
        )
        self.resolutions.blockSignals(False)
        self.select_resolution()

    def select_resolution(self):
        device = self.selected_device()
        previous = self.fps.currentData()
        self.fps.clear()
        modes = (
            [m for m in device.modes if f"{m.width}x{m.height}" == self.resolutions.currentData()]
            if device
            else []
        )
        rates = set()
        for mode in sorted(modes, key=lambda m: (-m.max_fps, m.pixel_format)):
            if mode.max_fps in rates:
                continue
            rates.add(mode.max_fps)
            self.fps.addItem(tr("camera_fps_value", self.language, fps=mode.max_fps), mode)
        self.fps.setCurrentIndex(max(0, self.fps.findData(previous)))
        self.update_state(self.controller.state)

    def start_camera(self):
        try:
            self.controller.start_camera(self.devices.currentData(), self.fps.currentData())
        except ServiceError as error:
            self.failure.emit(error.code)
        except (SQLAlchemyError, OSError):
            self.failure.emit("storage_error")

    def update_state(self, state):
        self.status.setText(tr(state, self.language))
        busy = state in {"camera_opening", "camera_active", "camera_stopping"}
        for combo in (self.devices, self.resolutions, self.fps):
            combo.setEnabled(not busy)
        self.start_button.setEnabled(not busy and self.fps.currentData() is not None)
        self.stop_button.setEnabled(state in {"camera_opening", "camera_active"})
        self.status.setStyleSheet("color: #57d4b0;" if state == "camera_active" else "")
        if state != "camera_active":
            self.preview.clear()
            self.metrics.setText(tr(state, self.language))
        self.update_detection()

    def update_error(self, code):
        self.message.setText(tr(code, self.language) if code else "")

    def update_metrics(self, values):
        self.metrics.setText(tr("camera_metrics", self.language, **values))

    def present_frame(self):
        if self.controller.state == "camera_active" and self.isVisible():
            image = self.controller.mailbox.take()
            if image is not None:
                self.preview.show_frame(image)
                self.controller.detection.submit(image)

    def showEvent(self, event):
        super().showEvent(event)
        self.frame_timer.start()
        self.discover()

    def hideEvent(self, event):
        self.frame_timer.stop()
        self.controller.stop_camera()
        self.preview.clear()
        super().hideEvent(event)
