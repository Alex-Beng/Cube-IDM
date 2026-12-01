# Cube-IDM

Early-stage research repository for an inverse dynamics model (IDM) that
recognizes Rubik's cube turns and whole-cube rotations from video.

## Status

Pre-alpha and documentation-first. The repository does not contain training or
inference code yet. It now includes a first capture and semi-automatic
annotation path.

## Objective

Build a reproducible data engine and offline baseline that maps video to:

- face, wide, and slice turn events;
- whole-cube rotation events;
- per-frame cube pose;
- a verified event timeline that can be replayed on a cube state.

The first target is a 3x3 cube recorded with a fixed or handheld camera. Support
for other puzzles is out of scope for the initial baseline.

## Scope

In scope:

- collecting and synchronizing video, smart-cube logs, and manual labels;
- assisted annotation with human review;
- offline, non-real-time training and inference;
- geometry-aware event decoding and state verification;
- reproducible evaluation on held-out sessions.

Out of scope for the first milestone:

- real-time inference;
- cstimer integration;
- policy learning or robot control;
- blindfold-specific reconstruction;
- arbitrary camera arrays or multi-cube scenes.

## Approach

The recommended architecture is a hybrid:

1. A compact perception front end detects the cube, visible features, and pose.
2. A temporal model predicts turn and rotation candidates from video context.
3. A constrained decoder enforces legal cube transitions and rejects
   inconsistent sequences.
4. A larger offline model can be used as a teacher for pseudo-labeling and
   later distilled into the baseline.

The model is not expected to learn cube rules from data alone. Geometry and
cube-state constraints remain part of the decoder.

## Repository Layout

```text
docs/                 Technical design and specifications
data/                 Local datasets and generated artifacts (ignored)
src/                  Python collection, annotation, and evaluation code
tools/capture/        Browser capture page for video plus smart-cube events
configs/              Training and experiment configs (planned)
tests/                Unit and integration tests
```

## Initial Milestones

1. Freeze the event and dataset schema.
2. Build a manually verified seed set.
3. Train a compact perception and temporal baseline.
4. Add constrained decoding and state verification.
5. Pseudo-label larger video collections and iterate.

## Documentation

- [Architecture](docs/architecture.md)
- [Data specification](docs/data-spec.md)
- [Evaluation protocol](docs/evaluation.md)
- [Roadmap](docs/roadmap.md)
- [References and related work](docs/references.md)
- [Semi-automatic annotation](docs/annotation.md)

## Design Principles

- Smart-cube face turns are strong labels; rotations require separate evidence.
- Pseudo-labels never enter the gold test set.
- Split datasets by session, cuber, cube, and recording environment.
- Keep raw inputs, annotations, predictions, and reviews separately versioned.
- Do not copy third-party code or weights without checking their licenses.

## License

License to be selected. Do not redistribute third-party videos, models, or code
until their terms have been reviewed.
