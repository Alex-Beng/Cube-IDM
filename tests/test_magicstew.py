import unittest
from pathlib import Path

from cube_idm.magicstew import events_from_run, load_magicstew, select_run

FIXTURES = Path(__file__).parent / "fixtures"


class MagicStewTests(unittest.TestCase):
    def setUp(self):
        self.payload = load_magicstew(FIXTURES / "magic-stew.json")

    def test_selects_last_run_with_steps(self):
        run = select_run(self.payload)
        self.assertEqual(run["id"], "run-1")

    def test_falls_back_to_top_level_move_searches(self):
        payload = {
            "moveSearches": [
                {
                    "config": {"fps": 30, "scramble": "R"},
                    "result": {"status": "solved", "steps": [{"frame_index": 30, "state_moves": ["R"]}]},
                }
            ]
        }
        run = select_run(payload)
        self.assertEqual(run["id"], "moveSearch-0")
        self.assertEqual(run["result"]["steps"][0]["state_moves"], ["R"])

    def test_maps_frame_index_to_seconds_and_coalesces(self):
        run = select_run(self.payload)
        events, metadata = events_from_run(self.payload, video_id="video-1", run=run)
        self.assertEqual([event.move for event in events], ["R2", "U'"])
        self.assertAlmostEqual(events[0].anchor_t, 61 / 60)
        self.assertAlmostEqual(events[1].anchor_t, 2.0)
        self.assertEqual(events[0].source, "model")
        self.assertEqual(metadata["scramble"], "R U R' U'")
        self.assertEqual(metadata["status"], "solved")


if __name__ == "__main__":
    unittest.main()

