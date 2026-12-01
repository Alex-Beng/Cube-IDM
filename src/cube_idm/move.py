from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

FACE_AXIS = {
    "U": "y",
    "R": "x",
    "F": "z",
    "D": "y",
    "L": "x",
    "B": "z",
}
SLICE_AXIS = {"M": "x", "E": "y", "S": "z"}
ROTATION_AXIS = {"x": "x", "y": "y", "z": "z"}

_MOVE_RE = re.compile(r"^(?:([URFDLB])(w)?|([MES])|([xyz]))(2|'|2'|'2)?$")


@dataclass(frozen=True)
class MoveSpec:
    move: str
    type: str
    axis: str | None
    layers: tuple[int, ...] | None
    amount: int
    base: str


def _normalize_suffix(suffix: str | None) -> int:
    if suffix is None or suffix == "":
        return 1
    if suffix == "2":
        return 2
    if suffix == "'":
        return -1
    # Some logs contain the old R2' spelling. A half turn has no direction.
    if suffix in {"2'", "'2"}:
        return 2
    raise ValueError(f"unsupported move suffix: {suffix}")


def _suffix(amount: int) -> str:
    if amount == 2:
        return "2"
    if amount == -1:
        return "'"
    return ""


def normalize_move(raw: str) -> str | None:
    """Return canonical move notation, or None when the token is not a cube turn."""
    if not isinstance(raw, str):
        return None
    token = raw.strip().replace("\u2019", "'").replace("\u2018", "'").replace("\u00a0", "")
    if not token:
        return None
    if token[0] in "urfdlb":
        token = token[0].upper() + "w" + token[1:]
    elif token[0] in "mes":
        token = token[0].upper() + token[1:]
    match = _MOVE_RE.match(token)
    if not match:
        return None
    face, wide, slice_face, rotation, suffix = match.groups()
    amount = _normalize_suffix(suffix)
    if face:
        return f"{face}{'w' if wide else ''}{_suffix(amount)}"
    if slice_face:
        return f"{slice_face}{_suffix(amount)}"
    return f"{rotation}{_suffix(amount)}"


def parse_move(raw: str) -> MoveSpec | None:
    canonical = normalize_move(raw)
    if canonical is None:
        return None
    token = canonical[0]
    suffix = canonical[1:]
    wide = suffix.startswith("w")
    if wide:
        suffix = suffix[1:]
    amount = _normalize_suffix(suffix)
    if token in FACE_AXIS:
        base = f"{token}{'w' if wide else ''}"
        if wide:
            return MoveSpec(canonical, "wide", FACE_AXIS[token], (0, 1), amount, base)
        return MoveSpec(canonical, "face", FACE_AXIS[token], (0,), amount, base)
    if token in SLICE_AXIS:
        return MoveSpec(canonical, "slice", SLICE_AXIS[token], (1,), amount, token)
    if token in ROTATION_AXIS:
        return MoveSpec(canonical, "rotation", ROTATION_AXIS[token], None, amount, token)
    return None


def coalesce_moves(
    moves: Iterable[dict],
    max_gap: float = 0.15,
    *,
    time_key: str = "t",
) -> list[dict]:
    """Merge adjacent identical quarter turns into one half turn.

    Smart-cube and model logs commonly emit ``R R`` for a physical ``R2``. The
    merge only happens when the two events are close in time, so a deliberate
    repeated quarter turn separated by a pause is preserved.
    """
    normalized: list[dict] = []
    for move in moves:
        item = dict(move)
        canonical = normalize_move(str(item.get("move", "")))
        if canonical is None:
            continue
        item["move"] = canonical
        normalized.append(item)
    normalized.sort(key=lambda move: float(move[time_key]))

    result: list[dict] = []
    for move in normalized:
        spec = parse_move(move["move"])
        if not result or spec is None:
            result.append(move)
            continue
        previous = result[-1]
        previous_spec = parse_move(previous["move"])
        if previous_spec is None:
            result.append(move)
            continue
        gap = float(move[time_key]) - float(previous[time_key])
        same_quarter_turn = (
            spec.type == previous_spec.type
            and spec.base == previous_spec.base
            and spec.layers == previous_spec.layers
            and spec.amount == previous_spec.amount == 1
            and 0 <= gap <= max_gap
        )
        if not same_quarter_turn:
            result.append(move)
            continue
        previous["move"] = f"{spec.base}2"
        previous[time_key] = (float(previous[time_key]) + float(move[time_key])) / 2.0
        previous["merged_moves"] = list(previous.get("merged_moves", [previous_spec.move])) + [spec.move]
        merged_serials = list(previous.get("merged_serials", []))
        if "serial" in previous and previous["serial"] not in merged_serials:
            merged_serials.insert(0, previous["serial"])
        if "serial" in move:
            merged_serials.append(move["serial"])
        if merged_serials:
            previous["merged_serials"] = merged_serials
    return result

