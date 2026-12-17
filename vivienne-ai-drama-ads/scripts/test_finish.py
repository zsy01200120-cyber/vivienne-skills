"""Offline integration tests with generated images and tones."""
import io
import json
from contextlib import redirect_stdout
from datetime import datetime
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

import drama
import finish


def make(path, *args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "lavfi",
                    "-i", *args, str(path)], check=True)


def audio(path):
    return subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                    "-map", "0:a", "-f", "hash", "-"])


class TestFinish(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        root = cls.root = Path(temp.name).resolve()
        make(root/"shot.mp4", "testsrc2=s=320x180:r=24:d=2", "-c:v", "libx264")
        for name, freq in (("base", 350), ("mix", 700)):
            make(root/(name+".wav"), f"sine=f={freq}:d=2:r=48000")
        plan = dict(fps=24, size=[320,180], references=[],
                    shots=[dict(file="shot.mp4", origin="generated", frames=48,
                                action="举灯 & 停住")],
                    audio=[dict(file="base.wav", origin="generated", at=0, frames=48)],
                    captions=[[20,48,"开灯！"]])
        cls.plan = plan
        drama.assemble(plan, root, root/"cut")
        cls.movie = root/"cut/film.mp4"

    def test_render_board_and_last_caption(self):
        self.assertIn("data:image/jpeg", (self.root/"cut/board.html").read_text())
        self.assertIn("举灯 &amp; 停住", (self.root/"cut/board.html").read_text())
        self.assertIn("00:00:02,000", (self.root/"cut/lines.srt").read_text())
        with self.assertRaises(FileExistsError):
            drama.assemble(self.plan, self.root, self.root/"cut")

    def test_remux_and_mismatch(self):
        dst = self.root/"changed.mp4"
        finish.remux(self.movie, self.root/"mix.wav", dst)
        self.assertEqual(finish.video_hash(self.movie), finish.video_hash(dst))
        self.assertNotEqual(audio(self.movie), audio(dst))
        with self.assertRaises(ValueError):
            finish.remux(self.movie, self.root/"mix.wav", dst)
        make(self.root/"short.wav", "sine=f=640:d=0.4")
        with self.assertRaisesRegex(ValueError, "40ms"):
            finish.remux(self.movie, self.root/"short.wav", self.root/"bad.mp4")
        self.assertFalse((self.root/"bad.mp4").exists())

    def test_date_reuse_and_collision(self):
        dest = self.root/"deliveries"
        dest.mkdir()
        with patch.object(finish, "datetime") as clock:
            clock.now.return_value = datetime(2025, 3, 9, tzinfo=ZoneInfo("Asia/Shanghai"))
            dst = finish.deliver(self.movie, dest)
            self.assertEqual(dst, dest/"0309/film.mp4")
            self.assertEqual(dst, finish.deliver(self.movie, dest))
            self.assertEqual(drama.sha(self.movie), drama.sha(dst))
            dst.write_bytes(b"other")
            with self.assertRaisesRegex(ValueError, "内容不同"):
                finish.deliver(self.movie, dest)
            self.assertEqual(dst.read_bytes(), b"other")
            self.assertTrue(self.movie.exists())

    def test_extended_rhythm(self):
        path = self.root/"long.mp4"
        make(path, "color=black:s=160x144:r=5:d=63,drawbox=color=white:t=fill:enable='gte(t,61)'",
             "-c:v", "libx264")
        def cuts(seconds):
            buf = io.StringIO()
            with redirect_stdout(buf):
                drama.rhythm(path, seconds)
            return json.loads(buf.getvalue())["cut_candidates_s"]
        self.assertEqual(cuts(60), [])
        self.assertIn(61., cuts(63))
        with self.assertRaises(ValueError):
            cuts(601)


if __name__ == "__main__":
    unittest.main(verbosity=2)
