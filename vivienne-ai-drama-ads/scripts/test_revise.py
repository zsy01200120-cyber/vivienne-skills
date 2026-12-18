"""Offline tests. Use generated tones only."""
from pathlib import Path
import json
import tempfile
import unittest

from test_finish import make
from revise import decode, patch, trim_plan
from drama import compile_plan


class Revisions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.plan = json.loads((Path(__file__).resolve().parents[1]/"assets/plan.json").read_text())

    def test_retime(self):
        plan = trim_plan(self.plan, self.root, 14)
        self.assertAlmostEqual(plan["shots"][0]["in"], .7)
        self.assertAlmostEqual(plan["shots"][0]["take"], 1.2)
        self.assertAlmostEqual(plan["audio"][0]["in"], 14/30)
        self.assertEqual(plan["audio"][1]["at"], 32)
        self.assertEqual(plan["captions"][0][:2], [32,82])
        self.assertEqual(self.plan["shots"][0]["frames"], 42)

    def test_cut_through_caption(self):
        plan = trim_plan(self.plan, self.root, 52)
        self.assertEqual(plan["shots"][0]["frames"], 53)
        self.assertEqual(plan["captions"][0][:2], [0,44])
        self.assertAlmostEqual(plan["audio"][1]["in"], .2)
        self.assertEqual(compile_plan(plan, self.root, False)[2][-1][1], 113)
        late = trim_plan(self.plan, self.root, 100)
        self.assertEqual(late["captions"], [])
        self.assertEqual(len(late["audio"]), 1)

    def test_invalid_trim(self):
        for n in (0, -1, 110, 165):
            with self.assertRaises(ValueError):
                trim_plan(self.plan, self.root, n)

    def tones(self):
        paths = [self.root/(key+".wav") for key in ("original","bed","new","output")]
        for path, freq, duration in zip(paths, (200,400,900), (2,2,1)):
            make(path, f"sine=f={freq}:d={duration}:r=48000")
        return paths

    def test_replacement_and_edges(self):
        old, bed, line, out = self.tones()
        patch(old, bed, line, out, .5, 1.5)
        x, y, z, actual = map(decode, (old, bed, line, out))
        self.assertEqual(len(x), len(actual))
        self.assertEqual(actual[:48000], x[:48000])
        self.assertEqual(actual[144000:], x[144000:])
        for i in range(50000,142000,157):
            self.assertAlmostEqual(actual[i], y[i]+z[i-48000], places=6)
        with self.assertRaises(ValueError):
            patch(old, bed, line, out, .5, 1.5)

    def test_wrong_take_or_window(self):
        old, bed, line, out = self.tones()
        for a,b in ((0,.8),(1.5,2.5),(1,1)):
            with self.assertRaises(ValueError):
                patch(old, bed, line, out, a, b)
        self.assertFalse(out.exists())
