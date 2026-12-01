# Data Specification

## Dataset Layers

Keep raw and derived artifacts separate:

```text
raw/                  Original video, BLE logs, IMU logs, notes
interim/              Synchronized but not yet annotated sessions
annotations/          Human-reviewed event and pose labels
predictions/          Model outputs and confidence scores
releases/             Immutable dataset snapshots
```

Only `releases/` is expected to be published. Other layers stay local or
private.

## Session Metadata

Each session should contain at least:

```json
{
  "session_id": "2026-01-01-cuber-a-001",
  "video_id": "video-0001",
  "split": "train",
  "fps": 60,
  "width": 1920,
  "height": 1080,
  "cube": "GAN-i3",
  "cuber_id": "anon-001",
  "scramble": "R U R' U'",
  "solved_endpoint": true,
  "camera": "handheld",
  "lighting": "indoor",
  "consent": true,
  "license": "CC-BY-4.0"
}
```

Use stable anonymous IDs. Do not publish names, faces, voices, or location
metadata without consent.

## Event Schema

Events are stored as JSONL:

```json
{"video_id":"video-0001","t_start":12.34,"t_end":12.58,"type":"face","move":"R","axis":"x","layers":[0],"amount":1,"source":"smart_cube","confidence":1.0}
{"video_id":"video-0001","t_start":15.02,"t_end":15.31,"type":"rotation","move":"y'","axis":"y","layers":null,"amount":-1,"source":"manual","confidence":0.95}
```

Required fields:

- `video_id`
- `t_start`, `t_end`
- `type`: `face`, `wide`, `slice`, `rotation`, `regrip`, or `unknown`
- `source`: `smart_cube`, `manual`, `model`, or `import`
- `confidence`

Move fields:

- `move`: canonical notation when available;
- `axis`: rotation axis or face axis;
- `layers`: affected layers for face/wide/slice moves;
- `amount`: `1`, `-1`, or `2`.

`regrip` and `unknown` are not cube moves. They are useful for hard-negative
training and should not be fed into the cube state transition.

## Rotation Convention

Define rotations in the cube's current frame using standard `x`, `y`, and `z`
notation. Record whether the label describes:

- a discrete whole-cube rotation event;
- a continuous camera-to-cube pose change;
- both.

Do not infer a rotation event solely from a smart-cube turn sequence. A
whole-cube rotation is a gauge change and is not observable from layer sensors
alone.

## Time Synchronization

Recommended procedure:

1. Record video with audio.
2. Start the smart-cube log before the solve.
3. Add a visible or audible sync marker.
4. Estimate clock offset and drift from the marker and turn events.
5. Store both raw and corrected timestamps.
6. Reject sessions whose residual alignment error exceeds the annotation
   tolerance.

## Dataset Splits

Split by session, not by frame. At minimum, separate:

- train and test cubers;
- train and test cubes;
- train and test backgrounds and lighting conditions.

The gold test set must be manually reviewed and must not contain model-generated
labels.

## Annotation Provenance

Every annotation should record:

- annotator ID or `model`;
- model version and checkpoint hash;
- review status;
- timestamp of the edit;
- source data hash.

This makes label errors auditable and allows model-generated labels to be
removed or replaced later.

## Privacy and Licensing

- Obtain consent for identifiable video and audio.
- Blur faces and remove background personal information when possible.
- Do not upload third-party competition or social-media videos without
  permission.
- Keep the development dataset private until consent and licensing are clear.
- Publish a dataset card with collection, annotation, bias, and known limitation
  sections.
