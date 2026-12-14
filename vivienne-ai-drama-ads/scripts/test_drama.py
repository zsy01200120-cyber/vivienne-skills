"""Regression tests. No paid calls, video files or network required."""
import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wave

import drama


class TestDrama(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.plan = json.loads((Path(__file__).resolve().parents[1]/"assets/plan.json").read_text())

    def test_plan_and_subtitles(self):
        _, _, rows, subs = drama.compile_plan(self.plan, self.root, False)
        self.assertEqual([(a,b) for a,b,_ in rows], [(0,42),(42,105),(105,165)])
        self.assertIn("00:00:01,533 --> 00:00:03,200", subs)

    def test_bounds(self):
        for field, value in [("file","../bad.mp4"), ("origin","reference"),
                             ("file","analysis/reference.mp4"), ("frames",0),
                             ("in",-0.1), ("take",float("inf"))]:
            altered = copy.deepcopy(self.plan)
            altered["shots"][0][field] = value
            with self.assertRaises(ValueError):
                drama.compile_plan(altered, self.root, False)
        for key, val in [("captions",[[0,4,"A"],[3,6,"B"]]), ("captions",[[0,166,"A"]]),
                         ("audio", [dict(self.plan["audio"][0], at=1)])]:
            with self.assertRaises(ValueError):
                drama.compile_plan(dict(self.plan, **{key:val}), self.root, False)

    def test_reference_copy(self):
        for name in ("ref.mp4", "new.mp4"):
            (self.root/name).write_bytes(b"duplicate")
        self.plan["references"] = ["ref.mp4"]
        self.plan["shots"][0]["file"] = "new.mp4"
        with self.assertRaisesRegex(ValueError, "副本"):
            drama.compile_plan(self.plan, self.root)

    def test_tempo(self):
        pulse = [12000]*80 + [0]*3920
        self.assertEqual(drama.beat_candidates(pulse*16)[0],120)
        self.assertEqual(drama.beat_candidates([0]*64000),[])

    def test_audio_probe(self):
        with wave.open(str(self.root/"tone.wav"), "wb") as wav:
            wav.setparams((1,2,48000,0,"NONE",""))
            wav.writeframes(bytes(96000))
        info = drama.probe(self.root/"tone.wav")
        self.assertEqual(float(info["streams"][0]["duration"]), 1)

    def test_short_source(self):
        self.plan["references"] = []
        (self.root/"clips").mkdir()
        (self.root/"clips/dawn.mp4").touch()
        with patch.object(drama, "probe", return_value={
                "streams":[{"codec_type":"video","duration":"0.5"}],"format":{}}):
            with self.assertRaisesRegex(ValueError, "时长不足"):
                drama.compile_plan(self.plan, self.root)

    def test_filtergraph_no_movie(self):
        # Replace file demuxers with synthetic sources. Execute the production
        # graph and encoders, measuring frame count in FFmpeg's null sink.
        real_output = subprocess.check_output
        def lavfi(cmd, **kwargs):
            pos = cmd.index("-protocol_whitelist")
            tail = cmd.index("-filter_complex_script")
            sources = ["testsrc2=s=320x180:r=30:d=3", "color=blue:s=180x320:r=24:d=3",
                       "testsrc2=s=320x180:r=1:d=1", "sine=f=220:d=6", "sine=f=440:d=2"]
            inputs = [v for source in sources for v in ("-f","lavfi","-i",source)]
            return real_output(cmd[:pos]+inputs+cmd[tail:], **kwargs)
        for size in ([640,360], [360,640]):
            plan = dict(self.plan, size=size)
            graph = drama.compile_plan(plan, self.root, False)
            with patch.object(drama, "compile_plan", return_value=graph), \
                 patch.object(subprocess, "check_output", side_effect=lavfi):
                drama.assemble(plan, self.root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
