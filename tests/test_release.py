"""Keep the one-click install and the published demo in sync with the code."""
import csv
import json
from pathlib import Path
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from report import render  # noqa: E402


class ReleaseTests(unittest.TestCase):
    def test_install_archive_matches_source(self):
        files = ["SKILL.md", "LICENSE", "SECURITY.md", "agents/openai.yaml",
                 "requirements.txt", "requirements-lock.txt",
                 "assets/review.html", "references/measurements.md",
                 "scripts/check.py", "scripts/review.py", "scripts/report.py",
                 "scripts/runtime.py", "scripts/signals.py"]
        prefix = "astra-signal-meter/"
        with ZipFile(ROOT / "downloads/astra-signal-meter-v2.zip") as archive:
            self.assertCountEqual(archive.namelist(), [prefix + p for p in files])
            for path in files:
                self.assertEqual(archive.read(prefix + path), (ROOT / path).read_bytes(), path)

    def test_locked_packages_cover_requirements(self):
        requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        lock = (ROOT / "requirements-lock.txt").read_text(encoding="utf-8")
        names = re.findall(r"^([\w.-]+)\s*[<>=!~]", requirements, re.M)
        pins = re.findall(r"^([\w.-]+)==[\d.]+\s+--hash=sha256:[0-9a-f]{64}\b",
                          lock.replace("\\\n", " "), re.M)
        self.assertTrue(names)
        self.assertCountEqual(names, pins)

    def test_readme_assets(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        links = re.findall(r'\]\(([^)]+)\)', readme)
        self.assertGreaterEqual(len(links), 3)
        for target in links:
            if target.startswith(("https://", "#")):
                continue
            path = (ROOT / target.split("?")[0]).resolve()
            self.assertIn(ROOT, path.parents)
            self.assertTrue(path.is_file(), target)
        image = ET.parse(ROOT / "docs/images/timeline.svg")
        self.assertTrue(image.getroot().tag.endswith("}svg"))

    def test_example_matches_report_and_csv(self):
        demo = ROOT / "examples"
        summary = json.loads((demo / "summary.json").read_text(encoding="utf-8"))
        html = (demo / "review.html").read_text(encoding="utf-8")
        payload = json.loads(re.search(r'<script[^>]+id="source"[^>]*>(.*?)</script>', html, re.S)[1])
        self.assertEqual(payload["summary"], summary)
        self.assertEqual(html, render(summary, payload["rows"]))
        with (demo / "timeline.csv").open(newline="", encoding="utf-8") as handle:
            csv_rows = list(csv.DictReader(handle))
        self.assertEqual(len(csv_rows), summary["sample_count"])
        self.assertEqual(len(csv_rows), len(payload["rows"]))
        for raw, row in zip(csv_rows, payload["rows"]):
            self.assertEqual(raw, {k: "" if v is None else str(v) for k, v in row.items()})
        self.assertEqual(csv_rows[31]["time_s"], "3.1")
        self.assertAlmostEqual(float(csv_rows[31]["level_dbfs"]) - float(csv_rows[30]["level_dbfs"]), 11.5)
        self.assertEqual(float(csv_rows[31]["pitch_hz"]), 167.0)
