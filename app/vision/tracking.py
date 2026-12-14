"""Short-lived IoU association. Stores rectangles/times only, never appearance or identity."""

from dataclasses import dataclass

from app.vision.types import MAX_FACES, FaceBox


def intersection_over_union(a: FaceBox, b: FaceBox) -> float:
    width = max(0, min(a.x + a.width, b.x + b.width) - max(a.x, b.x))
    height = max(0, min(a.y + a.height, b.y + b.height) - max(a.y, b.y))
    area = width * height
    union = a.width * a.height + b.width * b.height - area
    return area / union if union > 0 else 0.0


def suppress_duplicates(boxes, threshold=0.5):
    kept = []
    for box in sorted(boxes, key=lambda b: b.confidence, reverse=True):
        if all(intersection_over_union(box, other) < threshold for other in kept):
            kept.append(box)
        if len(kept) == MAX_FACES:
            break
    return kept


@dataclass
class _Track:
    box: FaceBox
    seen: float


class TemporaryTracker:
    def __init__(self, timeout=1.2, match_iou=0.25):
        self.timeout, self.match_iou = timeout, match_iou
        self.tracks = {}
        self.next_id = 1

    def reset(self):
        self.tracks.clear()
        self.next_id = 1

    def update(self, boxes, now):
        self.expire(now)
        boxes = suppress_duplicates(boxes)
        candidates = sorted(
            (
                (intersection_over_union(box, track.box), key, index)
                for key, track in self.tracks.items()
                for index, box in enumerate(boxes)
            ),
            reverse=True,
        )
        assignments, used = {}, set()
        for score, key, index in candidates:
            if score >= self.match_iou and key not in used and index not in assignments:
                assignments[index] = key
                used.add(key)
        visible = []
        for index, box in enumerate(boxes):
            key = assignments.get(index)
            if key is None:
                key, self.next_id = self.next_id, self.next_id + 1
            self.tracks[key] = _Track(box, now)
            visible.append((key, box))
        # Even rapidly changing scenes cannot grow retained lost-track metadata unboundedly.
        if len(self.tracks) > MAX_FACES * 2:
            newest = sorted(self.tracks, key=lambda key: self.tracks[key].seen, reverse=True)
            self.tracks = {key: self.tracks[key] for key in newest[: MAX_FACES * 2]}
        return visible

    def expire(self, now):
        self.tracks = {
            key: track for key, track in self.tracks.items() if now < track.seen + self.timeout
        }
