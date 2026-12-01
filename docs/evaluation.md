# Evaluation Protocol

## Gold Set

Start with 30-50 manually reviewed sessions covering:

- multiple cubers and cubes;
- handheld and fixed cameras;
- different lighting and backgrounds;
- face turns, wide moves, slice moves, and rotations;
- no-op segments, regrips, and cube handling.

The gold set is immutable once published. Any correction creates a new version.

## Event Metrics

Report metrics at both 100 ms and 200 ms temporal tolerance:

- event precision, recall, and F1;
- face/wide/slice move accuracy;
- rotation event F1;
- event start-time and end-time error;
- false events per minute.

Predictions match a label when the event type and move agree and their time
intervals overlap within the tolerance.

## Sequence Metrics

- canonical move-sequence edit distance;
- exact sequence match rate;
- per-session state-reconstruction success;
- final solved-state success;
- rotation-sequence edit distance.

## Pose Metrics

- mean and p95 reprojection error;
- normalized rotation error;
- pose failure rate under occlusion and motion blur.

## Rejection Metrics

The decoder is allowed to reject uncertain sessions. Report:

- coverage: percentage of sessions with an accepted result;
- precision on accepted sessions;
- rejection rate by error category.

High precision on a small accepted subset is not sufficient without coverage.

## Error Taxonomy

Every failed test session should be assigned one or more causes:

- cube detection failure;
- feature or sticker classification failure;
- pose ambiguity;
- missed event;
- false event;
- wrong move identity;
- wrong event timing;
- wrong rotation frame;
- decoder search failure;
- annotation error.

This taxonomy drives the next data collection and model iteration.

## Reproducibility

Every evaluation report should include:

- dataset release hash;
- code commit;
- model checkpoint hash;
- inference configuration;
- random seed;
- temporal tolerance;
- per-session results.

Do not report only aggregate scores. Keep per-session output for error analysis.
