import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cube_idm.ingest import ingest_capture
from cube_idm.review import build_review_html
from cube_idm.schema import read_json, read_jsonl
from cube_idm.video import VideoInfo

FIXTURES = Path(__file__).parent / "fixtures"


class IngestTests(unittest.TestCase):
    def test_ingest_and_review(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            capture_path = root / "capture.json"
            shutil.copy2(FIXTURES / "capture.json", capture_path)
            (root / "solve.webm").write_bytes(b"not a real video")
            info = VideoInfo(
                path=str(root / "solve.webm"),
                duration=10.0,
                fps=60.0,
                width=1920,
                height=1080,
                codec="vp9",
                has_audio=True,
                nb_frames=600,
            )
            with mock.patch("cube_idm.ingest.probe_video", return_value=info):
                result = ingest_capture(capture_path, video_path=None, out_root=root)

            session = read_json(result.session_dir / "session.json")
            self.assertEqual(session["session_id"], "2026-12-01-cuber-a-001")
            self.assertEqual(session["cube"], "GAN356 i3")
            self.assertEqual(session["cuber_id"], "anon-001")
            self.assertTrue(session["solved_endpoint"])
            self.assertTrue(session["consent"])
            events = read_jsonl(result.events_path)
            self.assertEqual([event.move for event in events], ["R2", "U'"])

            review = build_review_html(result.session_dir)
            html = review.read_text(encoding="utf-8")
            self.assertIn("2026-12-01-cuber-a-001", html)
            self.assertIn("R2", html)
            self.assertIn("solve.webm", html)


if __name__ == "__main__":
    unittest.main()

