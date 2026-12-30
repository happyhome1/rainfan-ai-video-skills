import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("sampler", Path(__file__).resolve().parents[1] / "scripts/sample_video.py")
sampler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sampler)

class SamplingTests(unittest.TestCase):
    def rows(self):
        return sampler.timeline_from_frames([
            {"best_effort_timestamp_time": str(x), "duration_time": ".04"}
            for x in (10, 10.04, 10.12, 10.4, 10.44, 10.8)
        ])

    def test_variable_frame_times_preserved(self):
        rows = self.rows()
        self.assertAlmostEqual(rows[2]["time"], .12)
        self.assertEqual(rows[2]["decoder_index"], 2)
        self.assertEqual(rows[2]["pts"], 10.12)

    def test_sparse_sampling_preserves_range_boundaries(self):
        selected = sampler.choose_frames(self.rows(), 0, .84, fps=1)
        self.assertEqual([r["decoder_index"] for r in selected], [0, 5])

    def test_dense_sampling_deduplicates_real_frames(self):
        selected = sampler.choose_frames(self.rows(), 0, .84, fps=120)
        self.assertEqual([r["decoder_index"] for r in selected], list(range(6)))

    def test_range_does_not_cross_cut_boundary(self):
        selected = sampler.choose_frames(self.rows(), .1, .44, fps=12)
        self.assertEqual([r["decoder_index"] for r in selected], [2, 3])

    def test_all_frames_keeps_only_requested_interval(self):
        selected = sampler.choose_frames(self.rows(), .1, .5, all_frames=True)
        self.assertEqual([r["decoder_index"] for r in selected], [2, 3, 4])

    def test_capacity_rejected_instead_of_silent_truncation(self):
        with self.assertRaisesRegex(ValueError, "No frames were discarded"):
            sampler.choose_frames(self.rows(), 0, .84, fps=120, max_frames=2)

    def test_missing_duplicate_or_backwards_timestamps_rejected(self):
        for frames in ([{}], [{"best_effort_timestamp_time": "1"}, {"best_effort_timestamp_time": "1"}],
                       [{"best_effort_timestamp_time": "2"}, {"best_effort_timestamp_time": "1"}]):
            with self.subTest(frames=frames), self.assertRaises(ValueError):
                sampler.timeline_from_frames(frames)

    def test_invalid_or_empty_ranges_rejected(self):
        for start, end in ((-1, 1), (0, 0), (2, 3), (float("nan"), 1)):
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                sampler.choose_frames(self.rows(), start, end)

    def test_unknown_last_duration_stays_unknown(self):
        rows = sampler.timeline_from_frames([{"best_effort_timestamp_time": "1"}])
        self.assertIsNone(rows[-1]["duration"])

    def test_adaptive_keeps_boundaries_and_short_return_between_samples(self):
        data = sampler.timeline_from_frames([
            {"best_effort_timestamp_time": str(10 + i / 20)} for i in range(20)
        ])
        changes = [0.0] * 20
        changes[9:11] = [40, 42]
        picked = sampler.choose_frames(data, 0, 1, fps=1, changes=changes)
        self.assertEqual([r["decoder_index"] for r in picked], [0, 1, 2, 8, 9, 10, 11, 17, 18, 19])
        self.assertEqual(picked[4]["pts"], 10.45)
        with self.assertRaisesRegex(ValueError, "No frames were discarded"):
            sampler.choose_frames(data, 0, 1, fps=1, changes=changes, max_frames=9)

    def test_sustained_small_changes_add_samples_without_dropping_baseline(self):
        data = sampler.timeline_from_frames([
            {"best_effort_timestamp_time": str(i / 20)} for i in range(40)
        ])
        def indices(changes):
            return {r["decoder_index"] for r in sampler.choose_frames(
                data, 0, 2, fps=2, changes=changes)}
        stable = indices([0.0] * 40)
        moving = indices([0.0] * 7 + [2.0] * 16 + [0.0] * 17)
        self.assertTrue(indices(None) <= stable < moving)
        self.assertTrue(all(7 <= i < 23 for i in moving - stable))

    def test_adaptive_respects_actual_vfr_range_and_validates_scan(self):
        data = self.rows()
        selected = sampler.choose_frames(data, .1, .44, changes=[50.0] * len(data))
        self.assertEqual([row["decoder_index"] for row in selected], [2, 3])
        self.assertEqual([row["time"] for row in selected], [.12, .4])
        for options in ({"changes": [0.0]}, {"changes": [0.0] * len(data), "all_frames": True}):
            with self.assertRaises(ValueError):
                sampler.choose_frames(data, 0, 1, **options)
        for value in ("0.0", "nan", "-1"):
            result = subprocess.CompletedProcess([], 0, stdout=f"lavfi.scd.mafd={value}\n")
            with patch.object(sampler, "run", return_value=result), self.assertRaises(ValueError):
                sampler.measure_changes("source", "ffmpeg", 2 if value == "0.0" else 1)

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Needs FFmpeg and FFprobe")
class ExtractionTests(unittest.TestCase):
    def test_one_frame_flash_and_detail_sheets(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "test clip.mkv"
            subprocess.run([
                "ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                "color=black:s=96x96:r=20:d=1,drawbox=color=white:t=fill:enable='eq(n,9)'",
                "-an", "-c:v", "ffv1", str(source)
            ], check=True, timeout=30)
            original = sampler.file_hash(source)
            out = Path(temp) / "adaptive"
            data = sampler.extract(source, out, adaptive=True, detail_sheets=True)
            self.assertEqual(data, json.loads((out / "manifest.json").read_text(encoding="utf-8")))
            self.assertEqual(data["source"]["audio_track_count"], 0)
            self.assertFalse(data["visual_reviewed"] or data["audio_reviewed"])
            self.assertEqual(data["sampling"]["scanned_frames"], 20)
            candidates = data["sampling"]["change_candidates"]
            self.assertEqual([c["decoder_index"] for c in candidates], [9, 10])
            self.assertEqual([c["time_seconds"] for c in candidates], [.45, .5])
            frames = data["frames"]
            self.assertEqual(len(frames), 10)
            self.assertTrue(all(not frame["visual_reviewed"] for frame in frames))
            sheets = data["contact_sheets"]
            self.assertEqual([len(s["frame_ids"]) for s in sheets], [4, 4, 2])
            self.assertEqual([f for s in sheets for f in s["frame_ids"]], [f["id"] for f in frames])
            self.assertTrue(all(s["columns"] == s["rows"] == 2 and not s["visual_reviewed"] for s in sheets))
            index = (out / "inspection-index.md").read_text(encoding="utf-8")
            self.assertIn("F0005 | 0.450000 | 9 | sheet_002.jpg | 1 | 1", index)
            pixels = subprocess.check_output([
                "ffmpeg", "-v", "error", "-nostdin", "-i", str(out / "sheet_002.jpg"),
                "-vf", "scale=2:2:flags=area", "-pix_fmt", "gray", "-f", "rawvideo", "-"
            ], timeout=30)
            self.assertGreater(pixels[0], 230)
            self.assertLess(max(pixels[1:]), 20)
            with self.assertRaisesRegex(ValueError, "directory exists"):
                sampler.extract(source, out)
            legacy = sampler.extract(source, Path(temp) / "baseline", sheets=True)
            self.assertEqual(legacy["sampling"]["fps"], 6)
            self.assertEqual([r["decoder_index"] for r in legacy["frames"]], [0, 3, 7, 10, 13, 17, 19])
            self.assertEqual(legacy["contact_sheets"][0]["columns"], 4)
            self.assertEqual(legacy["contact_sheets"][0]["rows"], 6)
            self.assertEqual(sampler.file_hash(source), original)

if __name__ == "__main__":
    unittest.main()
