# Semi-Automatic Annotation

This is the first working data-collection path for Cube-IDM. It treats the
smart cube as the primary source of face-turn identity and uses video plus
magic-stew as visual evidence and an independent check.

## Scope

The current implementation targets:

- GAN Gen2/Gen3/Gen4 smart cubes, including the GAN356 i3;
- a single 3x3 cube recorded with a handheld or fixed camera;
- face turns from the smart-cube event stream;
- optional magic-stew reconstruction for a second move sequence;
- manual review of timing, rotations, regrips, and discrepancies.

It does not yet provide automatic rotation labels, cube-state replay, or
support for QiYi/MoYu native protocols.

## Capture

Start the browser tool:

```sh
cd tools/capture
npm install
npm run dev
```

Open the local URL in Chrome or Edge. Scramble the cube first, then:

1. Connect the camera and the cube.
2. Fill in an anonymous cuber ID, cube model, lighting, and scramble.
3. Start capture. A short 880 Hz beep marks the recording origin.
4. Solve, then stop.
5. Save both the video and the JSON. They share a capture ID.

The JSON is a `cube-idm/capture/v1` document. It keeps host-clock timestamps,
cube-clock timestamps, moves, facelets, throttled gyro samples, hardware
metadata, and markers. It deliberately does not store the cube MAC address.

Web Bluetooth is required. The page must run on `localhost` or HTTPS. A
recording is not a gold label merely because it was captured with a smart cube:
the move identity is trustworthy, but the event boundary and any whole-cube
rotation still need review.

## Ingest

Install the Python package once:

```sh
python -m pip install -e .
```

Convert the capture into the dataset layout:

```sh
cube-idm ingest path/to/<capture>.capture.json \
  --video path/to/<capture>.webm \
  --out data \
  --scramble "R U R' U'" \
  --solved-endpoint
```

Metadata saved in the capture JSON is used unless a CLI flag overrides it.
Output:

```text
data/interim/<session_id>/session.json
data/interim/<session_id>/capture.json
data/annotations/<session_id>/events.jsonl
```

Each smart-cube move becomes a proposed event:

- `source="smart_cube"`;
- `type` derived from canonical notation (`face`, `wide`, `slice`, `rotation`);
- `t_start = anchor - --pre` and `t_end = anchor + --post`;
- `anchor_t` preserved separately from the review window;
- `review_status="proposed"`.

Adjacent identical quarter turns within `--pre`/`--post` scale, such as
`R R`, are coalesced into `R2` by default. Use `--no-coalesce` to retain both
quarter turns.

## magic-stew

magic-stew is used as an external reconstruction tool, not copied into this
repository. Its current repository has no root license file, so do not copy its
source or model weights into Cube-IDM without a license review.

Workflow:

1. Upload the same video to magic-stew.
2. Enter the same initial scramble.
3. Reconstruct the selected solve range.
4. Use **Download detection data**. This produces `cube-detections.json`.
5. Import it:

```sh
cube-idm magicstew cube-detections.json \
  --session-dir data/interim/<session_id>
```

The importer reads `runs[].result.steps`, converts each `frame_index` to
seconds with the run FPS, and writes:

```text
data/predictions/<session_id>/magic-stew.jsonl
data/predictions/<session_id>/magic-stew.meta.json
```

These are model proposals. They never enter the gold set directly. magic-stew
reconstructs a known scramble; it does not label whole-cube rotations.

## Compare

```sh
cube-idm compare \
  data/annotations/<session_id>/events.jsonl \
  data/predictions/<session_id>/magic-stew.jsonl \
  --out data/annotations/<session_id>/compare.json
```

The report aligns events with a sequence edit-distance search and classifies
each row as:

- `matched`: same move/type within tolerance;
- `timing`: same move/type but outside tolerance;
- `wrong_move`: paired events disagree on identity;
- `label_only`: smart-cube event absent from the model;
- `prediction_only`: model event absent from the smart-cube stream.

Use `--tolerance` to change the timing threshold (default 250 ms).

## Review

Generate a standalone page:

```sh
cube-idm review data/interim/<session_id>
```

Open `data/annotations/<session_id>/review.html`. The page plays the video, draws
the proposed event timeline, and lets a reviewer:

- seek by clicking a row or tick;
- edit type, move, start, end, and confidence;
- accept, reject, or delete an event;
- add a manual event at the playhead;
- download `<session_id>.reviewed.jsonl`.

The reviewed file should replace the proposed annotations only after the
session-level checks in `docs/evaluation.md`. Rotations and regrips are expected
to be added manually in this first version.

## Known Limits

- Browser MediaRecorder output is often variable-frame-rate WebM. The first
  version aligns events from the shared `performance.now()` clock and records a
  beep marker, but does not yet automatically detect that beep in the audio.
  Use the review page to correct event boundaries.
- The capture page does not test or enforce a 60 fps recording rate.
- The smart-cube event timestamp is treated as an anchor, not as a measured
  start or end. The default review window is a proposal, not ground truth.
- magic-stew requires the initial scramble and produces a reconstructed move
  sequence, not rotation labels.
- No physical cube has been used in automated tests. The browser build and the
  file-to-JSONL pipeline are tested; hardware behavior still needs a manual
  capture session.

