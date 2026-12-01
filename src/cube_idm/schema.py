from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

EVENT_TYPES = {"face", "wide", "slice", "rotation", "regrip", "unknown"}
EVENT_SOURCES = {"smart_cube", "manual", "model", "import"}
AMOUNTS = {1, -1, 2}


class SchemaError(ValueError):
    """Raised when a record does not satisfy the annotation schema."""


@dataclass
class Session:
    session_id: str
    video_id: str
    split: str = "train"
    fps: float = 30.0
    width: int = 0
    height: int = 0
    cube: str = ""
    cuber_id: str = "anon-000"
    scramble: str = ""
    solved_endpoint: bool = False
    camera: str = "handheld"
    lighting: str = "unknown"
    consent: bool = False
    license: str = "private"
    video: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = {
            "session_id": self.session_id,
            "video_id": self.video_id,
            "split": self.split,
            "fps": self.fps,
            "width": self.width,
            "height": self.height,
            "cube": self.cube,
            "cuber_id": self.cuber_id,
            "scramble": self.scramble,
            "solved_endpoint": self.solved_endpoint,
            "camera": self.camera,
            "lighting": self.lighting,
            "consent": self.consent,
            "license": self.license,
            "video": self.video,
        }
        data.update(self.extra)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Session":
        reserved = {
            "session_id",
            "video_id",
            "split",
            "fps",
            "width",
            "height",
            "cube",
            "cuber_id",
            "scramble",
            "solved_endpoint",
            "camera",
            "lighting",
            "consent",
            "license",
            "video",
        }
        extra = {key: value for key, value in data.items() if key not in reserved}
        return cls(**{key: data[key] for key in reserved if key in data}, extra=extra)


@dataclass
class Event:
    video_id: str
    t_start: float
    t_end: float
    type: str
    source: str
    confidence: float
    move: str | None = None
    axis: str | None = None
    layers: list[int] | None = None
    amount: int | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.video_id:
            raise SchemaError("video_id is required")
        if self.t_start < 0 or self.t_end < 0:
            raise SchemaError("event times must be non-negative")
        if self.t_end < self.t_start:
            raise SchemaError("t_end must be greater than or equal to t_start")
        if self.type not in EVENT_TYPES:
            raise SchemaError(f"unknown event type: {self.type}")
        if self.source not in EVENT_SOURCES:
            raise SchemaError(f"unknown event source: {self.source}")
        if not 0.0 <= self.confidence <= 1.0:
            raise SchemaError("confidence must be within [0, 1]")
        if self.amount is not None and self.amount not in AMOUNTS:
            raise SchemaError("amount must be 1, -1, or 2")
        reserved = {
            "video_id",
            "t_start",
            "t_end",
            "type",
            "source",
            "confidence",
            "move",
            "axis",
            "layers",
            "amount",
        }
        overlap = reserved.intersection(self.extra)
        if overlap:
            raise SchemaError(f"extra fields may not override reserved fields: {sorted(overlap)}")

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "video_id": self.video_id,
            "t_start": round(self.t_start, 6),
            "t_end": round(self.t_end, 6),
            "type": self.type,
            "source": self.source,
            "confidence": round(self.confidence, 6),
        }
        if self.move is not None:
            data["move"] = self.move
        if self.axis is not None:
            data["axis"] = self.axis
        if self.layers is not None:
            data["layers"] = list(self.layers)
        if self.amount is not None:
            data["amount"] = self.amount
        data.update(self.extra)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Event":
        reserved = {
            "video_id",
            "t_start",
            "t_end",
            "type",
            "source",
            "confidence",
            "move",
            "axis",
            "layers",
            "amount",
        }
        missing = {"video_id", "t_start", "t_end", "type", "source", "confidence"} - data.keys()
        if missing:
            raise SchemaError(f"missing required event fields: {sorted(missing)}")
        extra = {key: value for key, value in data.items() if key not in reserved}
        return cls(
            video_id=str(data["video_id"]),
            t_start=float(data["t_start"]),
            t_end=float(data["t_end"]),
            type=str(data["type"]),
            source=str(data["source"]),
            confidence=float(data["confidence"]),
            move=data.get("move"),
            axis=data.get("axis"),
            layers=data.get("layers"),
            amount=data.get("amount"),
            extra=extra,
        )

    @property
    def anchor_t(self) -> float:
        value = self.extra.get("anchor_t")
        return float(value) if value is not None else (self.t_start + self.t_end) / 2.0


def write_jsonl(path: str | Path, events: Iterable[Event]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for event in events:
            handle.write(json.dumps(event.to_dict(), ensure_ascii=False, sort_keys=True))
            handle.write("\n")


def read_jsonl(path: str | Path) -> list[Event]:
    events: list[Event] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                events.append(Event.from_dict(json.loads(line)))
            except (json.JSONDecodeError, SchemaError) as exc:
                raise SchemaError(f"{path}:{line_number}: {exc}") from exc
    return events


def write_json(path: str | Path, data: Any) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))

