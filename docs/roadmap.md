# Roadmap

## Phase 0: Specification

Deliverables:

- event schema;
- session metadata schema;
- dataset layout;
- evaluation protocol;
- architecture decisions.

Exit criteria: a new contributor can understand what is collected, how it is
labeled, and how success is measured.

## Phase 1: Seed Dataset

Deliverables:

- 30-50 manually reviewed sessions;
- synchronized video, smart-cube events, and annotations;
- private dataset release with checksums.

Exit criteria: event and pose labels are consistent enough to train and evaluate
a baseline.

## Phase 2: Annotation Tooling

Deliverables:

- video player with frame stepping;
- event timeline editor;
- cube state and pose preview;
- accept/reject flow for model proposals;
- provenance recording.

Exit criteria: one reviewer can label a session without editing raw JSON.

## Phase 3: Baseline IDM

Deliverables:

- perception model;
- temporal event model;
- constrained decoder;
- reproducible training and evaluation scripts.

Exit criteria: baseline results are published on the gold set with per-session
error analysis.

## Phase 4: Pseudo-Labeling and Scale

Deliverables:

- unlabeled video ingestion;
- model-generated proposals;
- state verification and confidence filtering;
- active-learning queue;
- expanded dataset release.

Exit criteria: pseudo-labeled data improves held-out accuracy without degrading
the gold set.

## Phase 5: Larger Offline Model

Deliverables:

- medium/large temporal backbone;
- teacher-student comparison;
- distillation or export path;
- ONNX evaluation.

Exit criteria: the larger model provides a measurable gain over the constrained
baseline, or the baseline remains the preferred production candidate.

## Deferred

- real-time inference;
- cstimer integration;
- smart-cube live capture;
- mobile deployment;
- Steam or commercial packaging.
