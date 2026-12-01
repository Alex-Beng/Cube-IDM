from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .compare import compare
from .ingest import ingest_capture
from .magicstew import events_from_run, load_magicstew, select_run
from .review import build_review_html
from .schema import read_json, read_jsonl, write_json, write_jsonl
from .video import probe_video


def _add_ingest(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("capture", help="capture JSON produced by tools/capture")
    parser.add_argument("--video", help="video path; defaults to the file beside capture JSON")
    parser.add_argument("--out", default="data", help="dataset root (default: data)")
    parser.add_argument("--session-id")
    parser.add_argument("--video-id")
    parser.add_argument("--split")
    parser.add_argument("--cube")
    parser.add_argument("--cuber-id")
    parser.add_argument("--scramble")
    parser.add_argument("--solved-endpoint", action="store_true")
    parser.add_argument("--camera")
    parser.add_argument("--lighting")
    parser.add_argument("--consent", action="store_true")
    parser.add_argument("--license", default="private")
    parser.add_argument("--pre", type=float, default=0.15, help="seconds before the smart-cube anchor")
    parser.add_argument("--post", type=float, default=0.05, help="seconds after the smart-cube anchor")
    parser.add_argument("--no-coalesce", action="store_true", help="keep R R as two quarter turns")


def _add_magicstew(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("input", help="cube-detections.json downloaded from magic-stew")
    parser.add_argument("--run-id")
    parser.add_argument("--session-dir", help="interim/<session_id> directory; infers video_id and output")
    parser.add_argument("--video-id")
    parser.add_argument("--out", help="output JSONL (default: predictions/<session_id>/magic-stew.jsonl)")
    parser.add_argument("--pre", type=float, default=0.15)
    parser.add_argument("--post", type=float, default=0.05)
    parser.add_argument("--no-coalesce", action="store_true")


def _add_compare(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("labels", help="human/smart-cube JSONL")
    parser.add_argument("predictions", help="model JSONL")
    parser.add_argument("--out", help="write a JSON report")
    parser.add_argument("--tolerance", type=float, default=0.25)
    parser.add_argument("--fail-on-mismatch", action="store_true")


def _add_review(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("session_dir", help="interim/<session_id> directory")
    parser.add_argument("--video")
    parser.add_argument("--events")
    parser.add_argument("--out")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cube-idm", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    probe = sub.add_parser("probe", help="print ffprobe metadata")
    probe.add_argument("video")

    ingest = sub.add_parser("ingest", help="convert a browser capture into session JSON and annotations")
    _add_ingest(ingest)

    magic = sub.add_parser("magicstew", help="import a magic-stew detection export as model candidates")
    _add_magicstew(magic)

    compare_parser = sub.add_parser("compare", help="align two event JSONL files")
    _add_compare(compare_parser)

    review = sub.add_parser("review", help="generate a standalone review page")
    _add_review(review)
    return parser


def _cmd_probe(args: argparse.Namespace) -> int:
    print(json.dumps(probe_video(args.video).to_dict(), indent=2))
    return 0


def _cmd_ingest(args: argparse.Namespace) -> int:
    result = ingest_capture(
        args.capture,
        video_path=args.video,
        out_root=args.out,
        session_id=args.session_id,
        video_id=args.video_id,
        split=args.split,
        cube=args.cube,
        cuber_id=args.cuber_id,
        scramble=args.scramble,
        solved_endpoint=args.solved_endpoint,
        camera=args.camera,
        lighting=args.lighting,
        consent=args.consent,
        license=args.license,
        pre=args.pre,
        post=args.post,
        coalesce=not args.no_coalesce,
    )
    print(f"session: {result.session.session_id}")
    print(f"video:   {result.video.path} ({result.video.width}x{result.video.height}, {result.video.fps:.3f} fps)")
    print(f"session: {result.session_dir / 'session.json'}")
    print(f"events:  {result.events_path}")
    return 0


def _cmd_magicstew(args: argparse.Namespace) -> int:
    session_dir = Path(args.session_dir) if args.session_dir else None
    session_id = None
    video_id = args.video_id
    if session_dir is not None:
        session = read_json(session_dir / "session.json")
        session_id = session["session_id"]
        video_id = video_id or session["video_id"]
    if not video_id:
        raise SystemExit("magicstew: pass --video-id or --session-dir")
    out = Path(args.out) if args.out else None
    if out is None:
        if session_dir is None:
            raise SystemExit("magicstew: pass --out or --session-dir")
        out = session_dir.parent.parent / "predictions" / str(session_id) / "magic-stew.jsonl"
    payload = load_magicstew(args.input)
    run = select_run(payload, args.run_id)
    events, metadata = events_from_run(
        payload,
        video_id=video_id,
        run=run,
        coalesce=not args.no_coalesce,
        pre=args.pre,
        post=args.post,
    )
    write_jsonl(out, events)
    meta_path = out.with_suffix(".meta.json")
    write_json(meta_path, metadata)
    print(f"events: {out}")
    print(f"meta:   {meta_path}")
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    labels = read_jsonl(args.labels)
    predictions = read_jsonl(args.predictions)
    report = compare(labels, predictions, tolerance=args.tolerance)
    if args.out:
        write_json(args.out, report)
        print(f"report: {args.out}")
    summary = report["summary"]
    print(json.dumps(summary, indent=2))
    if args.fail_on_mismatch and summary["counts"].get("matched", 0) != max(
        summary["label_events"], summary["prediction_events"]
    ):
        return 1
    return 0


def _cmd_review(args: argparse.Namespace) -> int:
    target = build_review_html(
        args.session_dir,
        video_path=args.video,
        events_path=args.events,
        out_path=args.out,
    )
    print(f"review: {target}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "probe":
        return _cmd_probe(args)
    if args.command == "ingest":
        return _cmd_ingest(args)
    if args.command == "magicstew":
        return _cmd_magicstew(args)
    if args.command == "compare":
        return _cmd_compare(args)
    if args.command == "review":
        return _cmd_review(args)
    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())

