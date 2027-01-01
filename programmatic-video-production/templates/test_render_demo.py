"""Offline smoke test. Supply an existing font using DEMO_TEST_FONT."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class RenderDemoTest(unittest.TestCase):
    def test_render_and_probe(self):
        font = os.environ.get("DEMO_TEST_FONT")
        if not font:
            self.skipTest("Set DEMO_TEST_FONT to a user-supplied TTF/OTF file")
        script = Path(__file__).with_name("render_demo.py")
        # Keep all temporary artifacts next to the test, not in a system folder.
        with tempfile.TemporaryDirectory(prefix=".demo-test-", dir=script.parent) as folder:
            output = Path(folder) / "demo.mp4"
            result = subprocess.run([
                sys.executable, str(script), "--font", font, "--output", str(output),
                "--width", "360", "--height", "640", "--fps", "12", "--seconds", "1.1",
            ], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["frames"], 14)
            self.assertEqual(report["visual_review"], "not_performed")
            probe = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-count_frames", "-show_streams",
                "-show_format", "-of", "json", str(output),
            ]))
            video = probe["streams"][0]
            self.assertEqual((video["width"], video["height"]), (360, 640))
            self.assertEqual(video["nb_read_frames"], "14")
            self.assertEqual(video["pix_fmt"], "yuv420p")
            self.assertEqual(len(probe["streams"]), 1)
            self.assertAlmostEqual(float(probe["format"]["duration"]), 14 / 12, delta=.01)
            subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(output),
                            "-f", "null", "-"], check=True, capture_output=True)


if __name__ == "__main__":
    unittest.main()
