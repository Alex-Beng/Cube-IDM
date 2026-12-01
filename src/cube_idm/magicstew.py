from __future__ import annotations

from pathlib import Path
from typing import Any

from .labeling import events_from_moves
from .schema import Event, read_json


class MagicStewError(ValueError):
    pass


def _runs(payload: dict[str, Any]) -> list[dict[str, Any]]:
    runs = payload.get("runs")
    if not isinstance(runs, list):
        return []
    return [run for run in runs if isinstance(run, dict)]


def select_run(payload: dict[str, Any], run_id: str | None = None) -> dict[str, Any]:
    runs = _runs(payload)
    if run_id is not None:
        for run in runs:
            if run.get("id") == run_id:
                return run
        raise MagicStewError(f"unknown magic-stew run id: {run_id}")
    candidates = [run for run in runs if isinstance(run.get("result"), dict) and run["result"].get("steps")]
    if candidates:
        return candidates[-1]
    # Older/partial exports may only contain the top-level moveSearches array.
    searches = payload.get("moveSearches")
    if isinstance(searches, list):
        for index, search in enumerate(searches):
            if not isinstance(search, dict):
                continue
            result = search.get("result")
            if isinstance(result, dict) and result.get("steps"):
                return {
                    "id": f"moveSearch-{index}",
                    "config": search.get("config") or {},
                    "result": result,
                }
    raise MagicStewError("no magic-stew run with reconstructed steps")


def _confidence(step: dict[str, Any]) -> float:
    if step.get("pose_flagged") is True:
        return 0.4
    color_error = step.get("color_error")
    if isinstance(color_error, (int, float)):
        return max(0.05, min(1.0, 1.0 - float(color_error)))
    return 0.6


def events_from_run(
    payload: dict[str, Any],
    *,
    video_id: str,
    run: dict[str, Any] | None = None,
    coalesce: bool = True,
    pre: float = 0.15,
    post: float = 0.05,
) -> tuple[list[Event], dict[str, Any]]:
    selected = run or select_run(payload)
    config = selected.get("config") or {}
    result = selected.get("result") or {}
    fps = float(config.get("fps") or 30.0)
    if fps <= 0:
        raise MagicStewError("magic-stew run has an invalid fps")
    steps = sorted(result.get("steps") or [], key=lambda step: float(step.get("frame_index", 0)))
    moves: list[dict[str, Any]] = []
    for step in steps:
        frame_index = step.get("frame_index")
        if frame_index is None:
            continue
        t = float(frame_index) / fps
        for move in step.get("state_moves") or []:
            moves.append(
                {
                    "t": t,
                    "move": move,
                    "frame_index": int(frame_index),
                    "state_score": step.get("state_score"),
                    "color_error": step.get("color_error"),
                    "pose_flagged": step.get("pose_flagged"),
                }
            )
    events = events_from_moves(
        moves,
        video_id,
        pre=pre,
        post=post,
        coalesce=coalesce,
        source="model",
        confidence=0.6,
    )
    # Refine confidence per event from the originating step.
    for event in events:
        frame_index = event.extra.get("frame_index")
        match = next((step for step in steps if step.get("frame_index") == frame_index), None)
        if match is not None:
            event.confidence = _confidence(match)
            event.extra["model"] = "magic-stew"
    metadata = {
        "run_id": selected.get("id"),
        "status": result.get("status"),
        "scramble": config.get("scramble", ""),
        "fps": fps,
        "solved_frame_index": result.get("solved_frame_index"),
        "step_count": len(steps),
        "move_count": len(events),
    }
    return events, metadata


def load_magicstew(path: str | Path) -> dict[str, Any]:
    payload = read_json(path)
    if not isinstance(payload, dict):
        raise MagicStewError("magic-stew export must contain a JSON object")
    return payload

