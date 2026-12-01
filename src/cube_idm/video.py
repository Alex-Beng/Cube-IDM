from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path


class VideoProbeError(RuntimeError):
    pass


@dataclass
class VideoInfo:
    path: str
    duration: float
    fps: float
    width: int
    height: int
    codec: str
    has_audio: bool
    nb_frames: int | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def _fraction(value: str | None) -> float:
    if not value:
        return 0.0
    numerator, _, denominator = value.partition("/")
    try:
        top = float(numerator)
        bottom = float(denominator) if denominator else 1.0
    except ValueError:
        return 0.0
    return top / bottom if bottom else 0.0


def _number(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def probe_video(path: str | Path) -> VideoInfo:
    source = Path(path)
    if not source.is_file():
        raise VideoProbeError(f"video does not exist: {source}")
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,codec_name,width,height,avg_frame_rate,r_frame_rate,nb_frames,duration"
        ":format=duration",
        "-of",
        "json",
        str(source),
    ]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise VideoProbeError("ffprobe is required but was not found on PATH") from exc
    if completed.returncode != 0:
        message = completed.stderr.strip() or "ffprobe failed"
        raise VideoProbeError(message)
    payload = json.loads(completed.stdout or "{}")
    streams = payload.get("streams", [])
    video = next((stream for stream in streams if stream.get("codec_type") == "video"), None)
    if video is None:
        raise VideoProbeError(f"no video stream in {source}")
    duration = video.get("duration") or payload.get("format", {}).get("duration") or 0.0
    nb_frames = video.get("nb_frames")
    return VideoInfo(
        path=str(source),
        duration=_number(duration) or 0.0,
        fps=_fraction(video.get("avg_frame_rate")) or _fraction(video.get("r_frame_rate")),
        width=int(video.get("width") or 0),
        height=int(video.get("height") or 0),
        codec=str(video.get("codec_name") or ""),
        has_audio=any(stream.get("codec_type") == "audio" for stream in streams),
        nb_frames=int(nb_frames) if _number(nb_frames) is not None else None,
    )

