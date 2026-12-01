import unittest
from pathlib import Path

from cube_idm.capture import capture_video_path, capture_summary, load_capture, move_events

FIXTURES = Path(__file__).parent / "fixtures"


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.capture = load_capture(FIXTURES / "capture.json")

    def test_extracts_move_events_only(self):
        moves = move_events(self.capture)
        self.assertEqual([move["move"] for move in moves], ["R", "R", "U'"])
        self.assertEqual(moves[0]["t"], 1.0)

    def test_can_include_preroll(self):
        capture = dict(self.capture)
        capture["cube"] = dict(capture["cube"])
        capture["cube"]["events"] = list(capture["cube"]["events"]) + [
            {"type": "MOVE", "timestamp": 9000, "perfMs": 9000, "videoSeconds": -1.0, "move": "F"}
        ]
        self.assertEqual(len(move_events(capture)), 3)
        self.assertEqual(len(move_events(capture, include_preroll=True)), 4)

    def test_video_path_and_summary(self):
        self.assertEqual(capture_video_path(FIXTURES / "capture.json", self.capture), FIXTURES / "solve.webm")
        summary = capture_summary(self.capture)
        self.assertEqual(summary["deviceName"], "GAN356 i3")
        self.assertEqual(summary["move_count"], 3)


if __name__ == "__main__":
    unittest.main()

