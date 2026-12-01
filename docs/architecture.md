# Architecture

## Goal

Convert an offline cube video into a verifiable sequence of physical events and
cube poses. The architecture is optimized for accuracy and debuggability rather
than live latency.

## System Overview

```mermaid
flowchart TD
  A[Raw video and smart-cube log] --> B[Sync and ingest]
  B --> C[Seed annotation and review]
  C --> D[Versioned dataset]
  D --> E[Baseline IDM]
  E --> F[Pseudo-label unlabeled video]
  F --> G[Constraint verification]
  G --> C
  E --> H[Offline evaluation]
```

## Components

### Input adapters

Adapters normalize video, smart-cube events, and optional IMU data into a common
session format. Every source keeps its original timestamps and provenance.

### Perception front end

The first baseline should predict:

- cube bounding box;
- visible face, edge, corner, and sticker features;
- cube pose or enough geometry for PnP;
- frame quality and visibility indicators.

This stage should stay small enough to run on a single GPU during offline
processing. A larger visual backbone can be evaluated later.

### Temporal event model

The temporal model consumes a window of frames and pose observations and
predicts event candidates:

- start and end time;
- event type;
- face, axis, layer, and amount;
- confidence.

Face turns and whole-cube rotations use separate output heads. Rotations are a
change of coordinate frame and must not be mixed into the face-turn class space.

### Constraint decoder

The decoder combines model scores with:

- legal cube transitions;
- color and sticker consistency;
- reprojection error;
- rotation continuity;
- temporal priors.

Beam search or Viterbi decoding produces a small set of legal candidate
sequences. A sequence can be rejected when it does not reconstruct a valid cube
state or cannot reach a known solved endpoint.

### Evaluation

Evaluation is performed on session-level held-out data. Pseudo-labeled data is
never used as ground truth. See [evaluation.md](evaluation.md).

## Training Strategy

1. Train a compact baseline on manually verified seed data.
2. Generate pseudo-labels for unlabeled videos.
3. Keep only sequences that pass state and geometry verification.
4. Review low-confidence and high-disagreement segments.
5. Retrain on the expanded dataset.
6. Optionally train a larger offline teacher and distill it later.

## Model Size

The initial recommendation is a medium-sized model with strong decoding, not a
single very large end-to-end model. Suggested starting range:

- perception: 20-100M parameters;
- temporal model: 10-50M parameters;
- decoder: algorithmic search, no learned parameters required initially.

The size should be selected from measured error rates and error types, not from
parameter count alone.

## Open Questions

- What is the canonical definition of a rotation event in handheld video?
- How should wide and slice moves be represented across smart-cube protocols?
- How much manual rotation labeling is needed for acceptable coverage?
- Can known scramble and solved endpoints replace some manual verification?
- Which visual backbone is most robust to motion blur and occlusion?
