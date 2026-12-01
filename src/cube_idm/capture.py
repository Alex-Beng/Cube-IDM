from __future__ import annotations

from pathlib import Path
from typing import Any

from .schema import read_json

CAPTURE_SCHEMA = "cube-idm/capture/v1"


class CaptureError(ValueError):
    pass


def load_capture(path: str | Path) -> dict[str, Any]:
    data = read_json(path)
    if not isinstance(data, dict):
        raise CaptureError("capture file must contain a JSON object")
    schema = data.get("schema")
    if schema != CAPTURE_SCHEMA:
        raise CaptureError(f"expected schema {CAPTURE_SCHEMA!r}, got {schema!r}")
    recording = data.get("recording")
    if not isinstance(recording, dict):
        raise CaptureError("capture is missing recording metadata")
    if recording.get("startPerfMs") is None:
        raise CaptureError("capture is missing recording.startPerfMs")
    cube = data.get("cube")
    if not isinstance(cube, dict):
        raise CaptureError("capture is missing cube metadata")
    events = cube.get("events")
    if not isinstance(events, list):
        raise CaptureError("capture is missing cube.events")
    return data


def capture_video_path(capture_path: str | Path, capture: dict[str, Any]) -> Path | None:
    recording = capture.get("recording", {})
    file_name = recording.get("fileName")
    if not file_name:
        return None
    candidate = Path(file_name)
    if candidate.is_absolute():
        return candidate
    beside_capture = Path(capture_path).parent / candidate
    return beside_capture


def move_events(capture: dict[str, Any], *, include_preroll: bool = False) -> list[dict[str, Any]]:
    start = float(capture["recording"]["startPerfMs"])
    moves: list[dict[str, Any]] = []
    for event in capture["cube"]["events"]:
        if event.get("type") != "MOVE":
            continue
        perf_ms = event.get("perfMs", event.get("timestamp"))
        if perf_ms is None:
            continue
        video_seconds = event.get("videoSeconds")
        t = float(video_seconds) if video_seconds is not None else (float(perf_ms) - start) / 1000.0
        if t < 0 and not include_preroll:
            continue
        moves.append(
            {
                "t": t,
                "move": event.get("move", ""),
                "perf_ms": float(perf_ms),
                "serial": event.get("serial"),
                "cube_timestamp_ms": event.get("cubeTimestamp"),
            }
        )
    return moves


def capture_summary(capture: dict[str, Any]) -> dict[str, Any]:
    recording = capture.get("recording", {})
    cube = capture.get("cube", {})
    hardware = cube.get("hardware") or {}
    return {
        "schema": capture.get("schema"),
        "capture_id": capture.get("captureId"),
        "started_at": capture.get("startedAt"),
        "recording_start_perf_ms": recording.get("startPerfMs"),
        "recording_stop_perf_ms": recording.get("stopPerfMs"),
        "fileName": recording.get("fileName"),
        "mimeType": recording.get("mimeType"),
        "deviceName": cube.get("deviceName"),
        "hardwareName": hardware.get("hardwareName"),
        "softwareVersion": hardware.get("softwareVersion"),
        "gyroSupported": hardware.get("gyroSupported"),
        "initialFacelets": cube.get("initialFacelets"),
        "move_count": sum(1 for event in cube.get("events", []) if event.get("type") == "MOVE"),
        "gyro_count": sum(1 for event in cube.get("events", []) if event.get("type") == "GYRO"),
        "session": capture.get("session"),
        "marker_count": len(capture.get("markers", [])),
    }

