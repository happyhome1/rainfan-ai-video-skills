import importlib.util
from pathlib import Path
import unittest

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

if __name__ == "__main__":
    unittest.main()
