import os
import unittest

from clipfinder.core import Cue, find_clips, fmt_time, parse_srt

HERE = os.path.dirname(__file__)
SAMPLE = os.path.join(HERE, "..", "examples", "account-safety.srt")


class ParseTests(unittest.TestCase):
    def test_parse_basic(self):
        cues = parse_srt("1\n00:00:01,000 --> 00:00:03,500\nHello <i>there</i>\n\n"
                         "2\n00:00:04,000 --> 00:00:06,000\nBye\n")
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].text, "Hello there")
        self.assertAlmostEqual(cues[0].end, 3.5)

    def test_parse_empty_raises(self):
        with self.assertRaises(ValueError):
            parse_srt("nothing here")

    def test_fmt_time(self):
        self.assertEqual(fmt_time(3661.5), "01:01:01.500")


class FindTests(unittest.TestCase):
    def setUp(self):
        with open(SAMPLE, encoding="utf-8") as f:
            self.cues = parse_srt(f.read())

    def test_clips_within_bounds_and_no_overlap(self):
        clips = find_clips(self.cues, 10, 40, top=4)
        self.assertTrue(clips)
        for c in clips:
            self.assertGreaterEqual(c.duration, 10)
            self.assertLessEqual(c.duration, 40)
        ordered = sorted(clips, key=lambda c: c.start)
        for a, b in zip(ordered, ordered[1:]):
            self.assertLessEqual(a.end, b.start)

    def test_hook_beats_intro(self):
        best = find_clips(self.cues, 10, 40, top=1)[0]
        self.assertNotIn("Welcome back", best.text)
        self.assertNotIn("Thanks for watching", best.text)

    def test_bad_args(self):
        with self.assertRaises(ValueError):
            find_clips(self.cues, 30, 10)

    def test_gap_splits_windows(self):
        cues = [Cue(0, 10, "Why does this happen?"), Cue(100, 110, "Because of 3 reasons.")]
        self.assertEqual(find_clips(cues, 15, 60), [])


if __name__ == "__main__":
    unittest.main()
