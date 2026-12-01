import unittest

from cube_idm.labeling import events_from_moves


class LabelingTests(unittest.TestCase):
    def test_builds_proposed_events_with_windows(self):
        events = events_from_moves(
            [
                {"t": 1.0, "move": "R", "serial": 1},
                {"t": 1.05, "move": "R", "serial": 2},
                {"t": 2.0, "move": "U'", "serial": 3},
            ],
            "video-1",
            pre=0.15,
            post=0.05,
        )
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].move, "R2")
        self.assertAlmostEqual(events[0].t_start, 0.875)
        self.assertAlmostEqual(events[0].t_end, 1.075)
        self.assertEqual(events[0].source, "smart_cube")
        self.assertEqual(events[0].extra["review_status"], "proposed")
        self.assertEqual(events[0].extra["merged_serials"], [1, 2])

    def test_skips_invalid_tokens(self):
        events = events_from_moves([{"t": 1.0, "move": "not-a-move"}], "video-1")
        self.assertEqual(events, [])


if __name__ == "__main__":
    unittest.main()

