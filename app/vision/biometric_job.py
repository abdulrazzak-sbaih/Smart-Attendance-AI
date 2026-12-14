"""Single, cancellable capture or recognition session on the existing vision worker."""

from threading import Event
from time import monotonic

from app.core.errors import ServiceError


class BiometricJob:
    def __init__(self, generation, service, approval, request):
        self.generation, self.service = generation, service
        self.approval, self.request = approval, request
        self.cancelled = Event()
        self.net = self.version = self.matcher = None
        self.last_frame = 0.0

    def process(self, frame, visible, landmarks, captured_at, finished):
        start = monotonic()
        matches = {}
        outcome = None
        try:
            if self.request:
                self.service.enroll(
                    self.request, frame, captured_at, cancelled=self.cancelled.is_set
                )
                outcome = "bio_enrolled"
            else:
                matches = self.service.recognize(self, frame, visible, landmarks, captured_at)
        except ServiceError as exc:
            outcome = exc.code
        except Exception:
            outcome = "bio_failed"
        if outcome:
            self.cancelled.set()
            finished(self.generation, outcome)
        return matches, (monotonic() - start) * 1000
