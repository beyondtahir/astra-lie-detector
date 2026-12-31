"""Offline functional checks. Run with python3 -m unittest discover -s tests -v."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import measure  # noqa: E402


class SignalMeterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.demo = cls.root / "local demo.mp4"
        cls.demo.write_bytes(measure.demo_bytes())
        cls.still = cls.root / "silent.mkv"
        cls.static = cls.root / "tone.mkv"
        cls.no_video = cls.root / "sound.mkv"
        cls.cut = cls.root / "cut.avi"
        black = ["-f", "lavfi", "-i", "color=black:s=96x64:r=10:d=2"]
        tone = ["-f", "lavfi", "-i", "sine=frequency=500:sample_rate=8000:duration=1"]
        cls.make(*black, "-c:v", "ffv1", cls.still)
        cls.make(*black, *tone, "-c:v", "ffv1", "-c:a", "pcm_s16le", cls.static)
        cls.make(*tone, "-c:a", "pcm_s16le", cls.no_video)
        cls.make(*black, "-vf", "negate=enable='gte(t,1)'", "-c:v", "ffv1", cls.cut)

    @staticmethod
    def make(*args):
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-filter_threads", "1", *args[:-1],
                        "-threads", "1", args[-1]], check=True, timeout=20)

    def cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, ROOT / "scripts" / "measure.py", *args],
                           capture_output=True, text=True, timeout=30)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
            return json.loads(p.stdout)
        self.assertNotEqual(p.returncode, 0)
        self.assertNotIn("Traceback", p.stderr)
        return p.stderr

    def test_real_embedded_demo(self):
        report = self.cli("--self-test")
        self.assertEqual(report["self_test"], "passed")
        self.assertEqual(report["windows"], 60)
        self.assertEqual(len(report["peaks"]), 3)
        self.assertGreaterEqual(report["peaks"][0]["time_s"], 4)

    def test_selected_demo_segment(self):
        out = self.root / "demo.csv"
        report = self.cli("--demo", "--start", "1.5", "--seconds", "4", "--out", out)
        self.assertEqual(report["windows"], 40)
        self.assertEqual(report["end_s"], 5.5)
        self.assertEqual(len(out.read_text().splitlines()), 41)
        self.cli("--demo", self.demo, ok=False)

    def test_still_no_audio(self):
        report, rows = measure.analyze(self.still, 0, 30)
        self.assertEqual(len(rows), 20)
        self.assertEqual(report["end_s"], 2)
        self.assertFalse(report["audio_track"])
        self.assertEqual(report["peaks"], [])
        self.assertTrue(all(r[1:] == (0, None, 0) for r in rows))

    def test_known_sine_and_short_audio(self):
        info, rows = measure.analyze(self.static, 0, 2)
        # A full-scale 1/8 sine has a normalized RMS of (1/8)/sqrt(2).
        self.assertEqual(info["windows_with_audio"], 10)
        self.assertAlmostEqual(rows[3][2], 440 / 8 / (2**0.5), delta=0.1)
        self.assertAlmostEqual(rows[3][3], rows[3][2]/2, delta=0.01)
        self.assertIsNone(rows[-1][2])
        self.assertTrue(all(row[1] == 0 for row in rows))

    def test_known_cut_without_audio(self):
        info, rows = measure.analyze(self.cut, 0, 2)
        self.assertEqual(info["peaks"], [dict(time_s=1.0, motion=100, audio=None, signal=50)])
        self.assertEqual(sum(r[3] for r in rows), 50)

    def test_clipped_range_with_absolute_times_and_csv(self):
        out = self.root / "result space.csv"
        info = self.cli(self.demo, "--start", "3.7", "--seconds", "0.8", "--out", out)
        with out.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(tuple(reader.fieldnames), measure.HEADER)
            rows = list(reader)
        self.assertEqual(len(rows), info["windows"])
        self.assertEqual(len(rows), 8)
        self.assertEqual(float(rows[0]["time_s"]), 3.7)
        self.assertEqual(float(rows[-1]["time_s"]), 4.4)
        self.assertEqual(info["end_s"], 4.5)
        self.assertTrue(all(float(r["audio_0_100"]) == 0 for r in rows[:3]))
        self.assertGreater(float(rows[5]["audio_0_100"]), 10)

    def test_separate_exactly_one_second(self):
        rows = [(round(3.1 + i/10, 1), 1, 1, 2 if i == 0 else 1) for i in range(25)]
        self.assertEqual([p["time_s"] for p in measure.peak_rows(rows)], [3.1, 4.1, 5.1])

    def test_default_range_and_repeatability(self):
        first = self.cli(self.demo)
        self.assertEqual(first, self.cli(self.demo, "--start", "0", "--seconds", "6"))
        self.assertEqual(first["end_s"], 6)
        self.assertEqual(first["windows_with_audio"], 60)

    def test_invalid_intervals(self):
        for start, seconds in [(-1, 1), (float("inf"), 2), (float("nan"), 1), (0, 0.01),
                               (0, 121), (0, float("nan")), (0, 0)]:
            with self.subTest(start=start, seconds=seconds), self.assertRaises(ValueError):
                measure.analyze(self.demo, start, seconds)

    def test_file_errors(self):
        bad = self.root / "broken.mp4"
        bad.write_bytes(b"bad input")
        for source in (bad, self.no_video, self.root / "missing.mp4", ROOT / "SKILL.md"):
            self.cli(source, ok=False)
        self.cli(self.demo, "--start", "32", ok=False)

    def test_no_overwrite_or_invalid_extension(self):
        target = self.root / "keep.csv"
        target.write_bytes(b"untouched")
        self.cli(self.demo, "--out", target, ok=False)
        self.assertEqual(target.read_bytes(), b"untouched")
        self.cli(self.demo, "--out", self.root / "not.csv.txt", ok=False)

    def test_tool_missing(self):
        with patch("shutil.which", return_value=None), self.assertRaisesRegex(ValueError, "ffmpeg"):
            measure.analyze(self.demo, 0, 1)

    def test_cli_usage_errors(self):
        self.cli(ok=False)
        self.cli("--self-test", self.demo, ok=False)
        self.cli(self.demo, "--seconds", "nan", ok=False)

    def test_no_remote_dependencies(self):
        page = (ROOT / "assets" / "Meter.html").read_text(encoding="utf-8")
        for marker in ("fetch(", "XMLHttpRequest", "sendBeacon(", "WebSocket(", "src=\"http",
                       "url(http", "/Users/", "99.9", "file://", "/home/"):
            self.assertNotIn(marker, page, marker)
        self.assertNotRegex(page, r"(?i)\.(?:mp4|mov|m4v|webm|mkv|avi)\b")
        self.assertIn("cannot tell whether someone is lying", page)


if __name__ == "__main__":
    unittest.main()


class IntervalTypeTests(unittest.TestCase):
    def test_bool_and_text_intervals_rejected(self):
        for start, seconds in [(True, 1), (0, True), ("0", 1), (0, None), (0, float("inf"))]:
            with self.subTest(start=start, seconds=seconds), self.assertRaises(ValueError):
                measure.validate_interval(start, seconds)
