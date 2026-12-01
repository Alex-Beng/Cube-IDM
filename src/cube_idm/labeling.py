from __future__ import annotations

from typing import Any

from .move import coalesce_moves, parse_move
from .schema import Event


def events_from_moves(
    moves: list[dict[str, Any]],
    video_id: str,
    *,
    pre: float = 0.15,
    post: float = 0.05,
    coalesce: bool = True,
    max_gap: float = 0.15,
    source: str = "smart_cube",
    confidence: float = 1.0,
) -> list[Event]:
    records = coalesce_moves(moves, max_gap=max_gap) if coalesce else [dict(move) for move in moves]
    events: list[Event] = []
    for record in records:
        spec = parse_move(str(record.get("move", "")))
        if spec is None:
            continue
        anchor = float(record["t"])
        extra = {
            "anchor_t": anchor,
            "timing": "instant_window",
            "timing_confidence": 0.5,
            "review_status": "proposed",
        }
        for key in ("serial", "cube_timestamp_ms", "frame_index", "state_score", "color_error", "pose_flagged"):
            if record.get(key) is not None:
                extra[key] = record[key]
        if record.get("merged_moves"):
            extra["merged_moves"] = record["merged_moves"]
        if record.get("merged_serials"):
            extra["merged_serials"] = record["merged_serials"]
        events.append(
            Event(
                video_id=video_id,
                t_start=max(0.0, anchor - pre),
                t_end=max(0.0, anchor + post),
                type=spec.type,
                source=source,
                confidence=confidence,
                move=spec.move,
                axis=spec.axis,
                layers=list(spec.layers) if spec.layers is not None else None,
                amount=spec.amount,
                extra=extra,
            )
        )
    return events

