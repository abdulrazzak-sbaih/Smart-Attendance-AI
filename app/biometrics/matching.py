"""Cosine ranking and track-local consecutive evidence. No similarity is a probability."""

from collections import Counter
from dataclasses import dataclass

import numpy as np

from app.biometrics.embedding import normalized


@dataclass(frozen=True)
class Decision:
    state: str
    student_id: int | None = None


UNKNOWN = Decision("bio_unknown")
UNCERTAIN = Decision("bio_uncertain")


class Matcher:
    def __init__(self, point):
        self.point = point
        self.streaks = {}

    def update(self, probes, gallery):
        """A None probe marks a detected but unusable face. Absent tracks lose their streak."""
        previous, self.streaks = self.streaks, {}
        results, winners = {}, {}
        for track, probe in probes.items():
            if probe is None:
                results[track] = UNCERTAIN
                continue
            if not gallery:
                results[track] = UNKNOWN
                continue
            query = normalized(probe)
            ranking = sorted(
                ((float(np.dot(query, normalized(v))), key) for key, v in gallery.items()),
                reverse=True,
            )
            score, winner = ranking[0]
            if score < self.point.threshold:
                results[track] = UNKNOWN
                continue
            if len(ranking) > 1 and score - ranking[1][0] < self.point.margin:
                results[track] = UNCERTAIN
                continue
            winners[track] = winner
        counts = Counter(winners.values())
        for track, winner in winners.items():
            old, n = previous.get(track, (None, 0))
            if counts[winner] > 1:
                results[track] = UNCERTAIN
                continue
            n = n + 1 if old == winner else 1
            self.streaks[track] = winner, n
            results[track] = (
                Decision("bio_recognized", winner) if n >= self.point.frames else UNCERTAIN
            )
        return results
