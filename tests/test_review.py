"""Reference checks for the face and voice workflow. No camera or network calls."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import review
import runtime
import signals
import numpy as np


class ModelScope(unittest.TestCase):
    def test_work_and_codex(self):
        for host in ("codex","chatgpt-work"):
            self.assertEqual(runtime.require_session(host,"GPT-6.3 Astra","host",{})["host"],host)
            self.assertEqual(runtime.require_session(host,runtime.MODEL,"user-confirmed",{})["model"],runtime.MODEL)

    def test_mismatch_or_unknown(self):
        for host,model,basis in [("web","gpt-6.3-astra","host"),("codex","gpt-6.2-astra","host"),
                                 ("codex","gpt-6.3-astra","guess"),("codex",None,"host")]:
            with self.assertRaises(ValueError):
                runtime.require_session(host,model,basis,{})
        with self.assertRaises(ValueError):
            runtime.require_session("codex",runtime.MODEL,"host",{"CODEX_MODEL":"other"})
        with self.assertRaises(ValueError):
            runtime.require_session("codex",runtime.MODEL,"host",
                                    {"CODEX_INTERNAL_ORIGINATOR_OVERRIDE":"codex_work_desktop"})


class AcousticChecks(unittest.TestCase):
    def test_reference_pitch(self):
        for hz in (75,100,145,220,311,387):
            wave=np.sin(np.arange(1600)*np.pi*2*hz/16000)
            m=signals.sound_features((wave*16384).astype(np.int16))
            self.assertAlmostEqual(m["pitch_hz"],hz,delta=.5)
            self.assertAlmostEqual(m["level_dbfs"],-9.03,delta=.25)
            self.assertFalse(m["near_limit"])

    def test_silence_noise_high_tone_and_missing(self):
        self.assertIsNone(signals.sound_features(np.array([]))["level_dbfs"])
        for wave in (np.zeros(800),np.ones(800),np.random.default_rng(88).normal(size=800),
                     np.sin(np.arange(800)*2*np.pi*500/16000)):
            self.assertIsNone(signals.pitch(wave))
        self.assertTrue(signals.sound_features(np.full(1600,-32768,dtype=np.int16))["near_limit"])

    def test_silence_intervals(self):
        rows=[dict(time_s=round(i/10,1),quiet=(i<3 or 5<=i<9 or i>=12)) for i in range(16)]
        self.assertEqual(review.intervals(rows,"quiet",bool,.4,1.6),[[.5,.9],[1.2,1.6]])


class FaceChecks(unittest.TestCase):
    def test_shift_registered_before_comparing(self):
        rng=np.random.default_rng(41)
        frame=rng.integers(25,210,size=(280,280),dtype=np.uint8)
        shifted=np.roll(frame,7,axis=1)
        d=signals.aligned_change(frame,shifted,(40,40,180,180),(47,40,180,180))
        self.assertAlmostEqual(d['shift_pct'],100*7/180,delta=.1)
        self.assertLess(d['lower_change'],1)
        self.assertLess(d['upper_change'],1)

    def test_lower_change_is_localized(self):
        frame=np.random.default_rng(8).integers(20,190,size=(260,260),dtype=np.uint8)
        other=frame.copy()
        other[158:180,110:158]+=40
        d=signals.aligned_change(frame,other,(40,40,180,180),(40,40,180,180))
        self.assertGreater(d['lower_change'],5)
        self.assertLess(d['upper_change'],1)

    def test_ambiguous_and_missing_faces_reset(self):
        f=signals.FaceTrack()
        blank=np.zeros((384,384),dtype=np.uint8)
        self.assertEqual(f.step(blank)["face_count"],0)
        box=(10,20,120,120)
        with patch.object(signals,"detect",side_effect=[[box],[box,box],[box]]):
            for _ in range(3):
                self.assertIsNone(f.step(blank)["lower_change"])

    def test_poor_alignment_returns_unavailable(self):
        blank=np.zeros((384,384),dtype=np.uint8)
        box=(10,20,120,120)
        self.assertEqual(signals.aligned_change(blank,blank,box,box),{})
        self.assertEqual(signals.aligned_change(blank,blank,box,(180,20,120,120)),{})

    @unittest.skipUnless(os.environ.get('ASTRA_TEST_FACE'),'Set ASTRA_TEST_FACE to the astronaut fixture')
    def test_reference_detection(self):
        frame=signals.cv.imread(os.environ['ASTRA_TEST_FACE'],0)[8:230,110:342]
        f=signals.FaceTrack()
        self.assertEqual(f.step(frame)['face_count'],1)
        self.assertEqual(f.step(frame)['lower_change'],0)
        self.assertEqual(f.step(np.hstack([frame,frame]))['face_count'],2)


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root=Path(tmp.name)
        cls.clip=cls.root/"test file.mkv"
        cls.mute=cls.root/"no sound.mkv"
        args=["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","color=black:s=160x120:r=10:d=2"]
        subprocess.run([*args,"-f","lavfi","-i","sine=frequency=155:sample_rate=16000:duration=1",
                        "-c:v","ffv1","-threads","1","-c:a","pcm_s16le",cls.clip],check=True)
        subprocess.run([*args,"-c:v","ffv1","-threads","1",cls.mute],check=True)

    def test_delayed_audio_is_not_silence(self):
        delayed=self.root/"delayed.mkv"
        subprocess.run(["ffmpeg","-nostdin","-v","error","-i",self.mute,
                        "-itsoffset","0.5","-i",self.clip,"-map","0:v:0","-map","1:a:0",
                        "-c","copy",delayed],check=True)
        report,rows=review.analyze(delayed,0,2)
        self.assertEqual(report["audio_samples"],10)
        self.assertEqual(report["quiet_intervals_s"],[])
        self.assertIsNone(rows[4]["level_dbfs"])
        self.assertIsNotNone(rows[5]["level_dbfs"])
        self.assertIsNone(rows[15]["level_dbfs"])

    def test_correct_time_origin_and_truncated_audio(self):
        r,rows=review.analyze(self.clip,.4,1.2)
        self.assertEqual((len(rows),r["audio_samples"],r["end_s"]),(12,6,1.6))
        self.assertEqual(r["quiet_intervals_s"],[])
        self.assertEqual(r["one_face_samples"],0)
        self.assertAlmostEqual(r["median_pitch_hz"],155,delta=.2)
        self.assertEqual(r["no_face_intervals_s"],[[.4,1.6]])
        self.assertEqual(rows[-1]['time_s'],1.5)

    def test_export_contains_no_media_or_source_path(self):
        r,rows=review.analyze(self.mute,0,.8)
        self.assertFalse(r['audio_track'])
        self.assertIsNone(r['median_pitch_hz'])
        dst=self.root/"new report"
        review.export(dst,r,rows)
        self.assertEqual(json.loads((dst/'summary.json').read_text()),r)
        with (dst/'timeline.csv').open(newline='') as handle:
            self.assertEqual(len(list(csv.DictReader(handle))),8)
        html=(dst/'review.html').read_text()
        for key in ('__ASTRA_DATA__','data:video','data:audio','fetch(','<video',str(self.clip),str(self.mute)):
            self.assertNotIn(key,html)
        with self.assertRaises(ValueError):
            review.export(dst,r,rows)

    def test_refused_inputs(self):
        for start,seconds in ((0,121),(-1,4),(0,float("nan")),(5,1)):
            with self.assertRaises(ValueError):
                review.analyze(self.clip,start,seconds)

    def test_wrong_model_stops_before_read(self):
        with patch.object(sys,'argv',['review.py','missing.mp4','--out','nonexistent',
                          '--host','chatgpt-work','--model','gpt-6.2-astra','--selection','host']), \
             patch.object(review,'analyze') as analyzer, self.assertRaises(SystemExit):
            try:
                review.main()
            finally:
                analyzer.assert_not_called()

    def test_mock_host_workflows(self):
        for host in ('codex','chatgpt-work'):
            dst=self.root/host
            argv=['review.py',str(self.clip),'--out',str(dst),'--host',host,
                  '--model','gpt-6.3-astra','--selection','host']
            with patch.dict(os.environ,{},clear=False),patch.object(sys,'argv',argv), \
                 patch('builtins.print'):
                for key in ("CODEX_MODEL","OPENAI_ACTIVE_MODEL","CHATGPT_ACTIVE_MODEL",
                            "CODEX_INTERNAL_ORIGINATOR_OVERRIDE"):
                    os.environ.pop(key,None)
                review.main()
            s=json.loads((dst/'summary.json').read_text())
            self.assertEqual(s['session']['host'],host)
            self.assertEqual(s['sample_count'],20)


if __name__=='__main__':
    unittest.main()


class EdgeCaseRegressions(unittest.TestCase):
    def test_pitch_long_segment_and_bad_input(self):
        for n in (800, 3200, 16000):
            wave = np.sin(np.arange(n) * 2 * np.pi * 160 / 16000) * .5
            self.assertAlmostEqual(signals.pitch(wave), 160, delta=.5)
        self.assertIsNone(signals.pitch(np.full(800, np.nan)))
        self.assertIsNone(signals.pitch(np.zeros((800, 2))))
        self.assertIsNone(signals.pitch([]))

    def test_sound_features_rejects_nonfinite_and_2d(self):
        with self.assertRaises(ValueError):
            signals.sound_features(np.array([np.nan] * 1600))
        with self.assertRaises(ValueError):
            signals.sound_features(np.zeros((1600, 2), dtype=np.int16))
        tone = (np.sin(np.arange(1600) * 2 * np.pi * 160 / 16000) * 16000).astype(np.int16)
        self.assertAlmostEqual(signals.sound_features(list(tone))["pitch_hz"], 160, delta=.5)

    def test_aligned_change_invalid_boxes(self):
        frame = np.zeros((100, 100), dtype=np.uint8)
        for box, new in [((0, 0, 0, 50), (0, 0, 50, 50)),
                         ((80, 80, 50, 50), (80, 80, 50, 50)),
                         ((-10, -10, 50, 50), (-10, -10, 50, 50)),
                         ((10.5, 10, 50, 50), (10, 10, 50, 50))]:
            self.assertEqual(signals.aligned_change(frame, frame, box, new), {})

    def test_summarize_nonfinite_is_missing_not_silence(self):
        rows = [dict(time_s=i/10, face_count=1, upper_change=None, lower_change=None,
                     shift_pct=None, level_dbfs=float("nan"), pitch_hz=float("inf"),
                     near_limit=False) for i in range(10)]
        report = review.summarize(rows, True, 1)
        self.assertIsNone(report["p90_level_dbfs"])
        self.assertIsNone(report["quiet_threshold_dbfs"])
        self.assertEqual(report["quiet_intervals_s"], [])
        json.dumps(report, allow_nan=False)
        with self.assertRaises(ValueError):
            review.summarize([], True, 1)
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                review.export(Path(folder) / "out", {}, [])

    def test_model_label_separator_variants(self):
        for label in ("GPT 6.3 Astra", "gpt--6.3--astra", " gpt_6.3_astra "):
            self.assertEqual(
                runtime.require_session("codex", label, "host", {})["model"], runtime.MODEL)
