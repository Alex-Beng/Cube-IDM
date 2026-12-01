import unittest

from cube_idm.compare import align_events, compare
from cube_idm.schema import Event


def event(t, move, type="face"):
    return Event(
        video_id="video-1",
        t_start=max(0, t - 0.05),
        t_end=t + 0.05,
        type=type,
        source="manual",
        confidence=1.0,
        move=move,
        extra={"anchor_t": t},
    )


class CompareTests(unittest.TestCase):
    def test_matches_identical_sequences(self):
        labels = [event(1.0, "R"), event(2.0, "U'")]
        predictions = [event(1.02, "R"), event(2.03, "U'")]
        rows = align_events(labels, predictions, tolerance=0.1)
        self.assertEqual([row.status for row in rows], ["matched", "matched"])
        self.assertAlmostEqual(rows[0].delta, 0.02)

    def test_reports_timing_wrong_move_and_extra(self):
        labels = [event(1.0, "R"), event(2.0, "U'")]
        predictions = [event(1.5, "R"), event(2.0, "F"), event(3.0, "L")]
        report = compare(labels, predictions, tolerance=0.1)
        statuses = [row["status"] for row in report["rows"]]
        self.assertIn("timing", statuses)
        self.assertIn("wrong_move", statuses)
        self.assertIn("prediction_only", statuses)
        self.assertEqual(report["summary"]["matched"], 0)


if __name__ == "__main__":
    unittest.main()

