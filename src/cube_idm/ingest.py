from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .capture import capture_summary, capture_video_path, load_capture, move_events
from .labeling import events_from_moves
from .schema import Session, write_json, write_jsonl
from .video import VideoInfo, probe_video


@dataclass
class IngestResult:
    session: Session
    session_dir: Path
    annotations_dir: Path
    events_path: Path
    video: VideoInfo


def _safe_session_id(value: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-.")
    return safe or "session"


def _default_session_id(capture: dict[str, Any], capture_path: Path) -> str:
    session = capture.get("session") or {}
    if session.get("sessionId"):
        return str(session["sessionId"])
    capture_id = capture.get("captureId")
    if capture_id:
        return str(capture_id)
    started = capture.get("startedAt")
    if started:
        compact = "".join(ch for ch in str(started)[:19] if ch.isdigit())
        if compact:
            return f"{compact[:8]}-{compact[8:14]}"
    return capture_path.stem


def ingest_capture(
    capture_path: str | Path,
    *,
    video_path: str | Path | None,
    out_root: str | Path,
    session_id: str | None = None,
    video_id: str | None = None,
    split: str | None = None,
    cube: str | None = None,
    cuber_id: str | None = None,
    scramble: str | None = None,
    solved_endpoint: bool = False,
    camera: str | None = None,
    lighting: str | None = None,
    consent: bool = False,
    license: str = "private",
    pre: float = 0.15,
    post: float = 0.05,
    coalesce: bool = True,
) -> IngestResult:
    capture_file = Path(capture_path)
    capture = load_capture(capture_file)
    capture_session = capture.get("session") or {}
    split = split or "train"
    cube = cube or str(capture_session.get("cubeModel") or "")
    cuber_id = cuber_id or str(capture_session.get("cuberId") or "anon-000")
    scramble = scramble or str(capture_session.get("scramble") or "")
    solved_endpoint = solved_endpoint or bool(capture_session.get("solvedEndpoint"))
    camera = camera or str(capture_session.get("camera") or "handheld")
    lighting = lighting or str(capture_session.get("lighting") or "unknown")
    consent = consent or bool(capture_session.get("consent"))
    resolved_video = Path(video_path) if video_path else capture_video_path(capture_file, capture)
    if resolved_video is None or not resolved_video.is_file():
        raise FileNotFoundError(
            "video not found; pass --video or place the recording next to the capture JSON"
        )
    video_info = probe_video(resolved_video)
    identifier = _safe_session_id(session_id or _default_session_id(capture, capture_file))
    v_id = video_id or resolved_video.stem

    root = Path(out_root)
    session_dir = root / "interim" / identifier
    annotations_dir = root / "annotations" / identifier
    session_dir.mkdir(parents=True, exist_ok=True)
    annotations_dir.mkdir(parents=True, exist_ok=True)

    try:
        relative_video = resolved_video.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        relative_video = resolved_video.resolve().as_posix()

    session = Session(
        session_id=identifier,
        video_id=v_id,
        split=split,
        fps=video_info.fps or 30.0,
        width=video_info.width,
        height=video_info.height,
        cube=cube,
        cuber_id=cuber_id,
        scramble=scramble,
        solved_endpoint=solved_endpoint,
        camera=camera,
        lighting=lighting,
        consent=consent,
        license=license,
        video=relative_video,
        extra={
            "created_at": datetime.now(timezone.utc).isoformat(),
            "capture": capture_summary(capture),
            "video_probe": video_info.to_dict(),
            "annotation": {"pre_seconds": pre, "post_seconds": post, "coalesce": coalesce},
        },
    )
    write_json(session_dir / "session.json", session.to_dict())
    shutil.copy2(capture_file, session_dir / "capture.json")

    moves = move_events(capture)
    events = events_from_moves(
        moves,
        v_id,
        pre=pre,
        post=post,
        coalesce=coalesce,
    )
    events_path = annotations_dir / "events.jsonl"
    write_jsonl(events_path, events)
    return IngestResult(session, session_dir, annotations_dir, events_path, video_info)

