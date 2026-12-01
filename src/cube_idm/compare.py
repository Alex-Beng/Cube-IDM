from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .schema import Event


@dataclass
class AlignmentRow:
    status: str
    label: Event | None
    prediction: Event | None
    delta: float | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "label": self.label.to_dict() if self.label else None,
            "prediction": self.prediction.to_dict() if self.prediction else None,
            "delta_seconds": round(self.delta, 6) if self.delta is not None else None,
        }


def _same_identity(left: Event, right: Event) -> bool:
    return left.type == right.type and left.move == right.move


def align_events(
    labels: list[Event],
    predictions: list[Event],
    *,
    tolerance: float = 0.25,
) -> list[AlignmentRow]:
    left = sorted(labels, key=lambda event: event.anchor_t)
    right = sorted(predictions, key=lambda event: event.anchor_t)
    n, m = len(left), len(right)
    gap_score = -1.0
    scores = [[0.0] * (m + 1) for _ in range(n + 1)]
    moves = [[""] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        scores[i][0] = scores[i - 1][0] + gap_score
        moves[i][0] = "up"
    for j in range(1, m + 1):
        scores[0][j] = scores[0][j - 1] + gap_score
        moves[0][j] = "left"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            delta = abs(left[i - 1].anchor_t - right[j - 1].anchor_t)
            if _same_identity(left[i - 1], right[j - 1]):
                match_score = 3.0 if delta <= tolerance else 1.0
            else:
                match_score = -1.5
            diagonal = scores[i - 1][j - 1] + match_score
            up = scores[i - 1][j] + gap_score
            previous = scores[i][j - 1] + gap_score
            best = max(diagonal, up, previous)
            scores[i][j] = best
            if diagonal == best:
                moves[i][j] = "diag"
            elif up == best:
                moves[i][j] = "up"
            else:
                moves[i][j] = "left"

    rows: list[AlignmentRow] = []
    i, j = n, m
    while i > 0 or j > 0:
        step = moves[i][j]
        if i > 0 and j > 0 and step == "diag":
            label, prediction = left[i - 1], right[j - 1]
            delta = prediction.anchor_t - label.anchor_t
            if not _same_identity(label, prediction):
                status = "wrong_move"
            elif abs(delta) > tolerance:
                status = "timing"
            else:
                status = "matched"
            rows.append(AlignmentRow(status, label, prediction, delta))
            i -= 1
            j -= 1
        elif i > 0 and (j == 0 or step == "up"):
            rows.append(AlignmentRow("label_only", left[i - 1], None, None))
            i -= 1
        else:
            rows.append(AlignmentRow("prediction_only", None, right[j - 1], None))
            j -= 1
    rows.reverse()
    return rows


def summarize(rows: list[AlignmentRow]) -> dict[str, Any]:
    counts: dict[str, int] = {}
    deltas = []
    for row in rows:
        counts[row.status] = counts.get(row.status, 0) + 1
        if row.status == "matched" and row.delta is not None:
            deltas.append(row.delta)
    matched = counts.get("matched", 0)
    label_count = sum(
        counts.get(status, 0) for status in ("matched", "timing", "wrong_move", "label_only")
    )
    prediction_count = sum(
        counts.get(status, 0) for status in ("matched", "timing", "wrong_move", "prediction_only")
    )
    return {
        "counts": counts,
        "label_events": label_count,
        "prediction_events": prediction_count,
        "matched": matched,
        "precision": matched / prediction_count if prediction_count else None,
        "recall": matched / label_count if label_count else None,
        "mean_delta_seconds": sum(deltas) / len(deltas) if deltas else None,
        "mean_abs_delta_seconds": sum(abs(value) for value in deltas) / len(deltas) if deltas else None,
    }


def compare(labels: list[Event], predictions: list[Event], *, tolerance: float = 0.25) -> dict[str, Any]:
    rows = align_events(labels, predictions, tolerance=tolerance)
    return {
        "tolerance_seconds": tolerance,
        "summary": summarize(rows),
        "rows": [row.to_dict() for row in rows],
    }

