"""Sketch accepts local images without modifying the original or exporting metadata."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from random import getstate

from PIL import Image

from shiori_pencil import sketch
from shiori_pencil.cli import main


class Sketch(unittest.TestCase):
    def test_reproducible_and_does_not_touch_input(self):
        source = Image.new("RGB", (64, 32), "#1f476a")
        original = source.tobytes()
        before = getstate()
        a = sketch(source, long_edge=84)
        b = sketch(source, size=(84, 42))
        self.assertEqual(a.image().tobytes(), b.image().tobytes())
        self.assertEqual(a.image().size, (84, 42))
        self.assertEqual(source.tobytes(), original)
        self.assertEqual(getstate(), before)
        rough = sketch(source, size=(84, 42), passes=1)
        self.assertGreater(a.marks, rough.marks)
        self.assertNotEqual(a.image().tobytes(), rough.image().tobytes())

    def test_transparent_and_thin_references(self):
        for size in [(1, 1), (1, 9), (24, 1)]:
            a = sketch(Image.new("RGBA", size, (0, 0, 0, 0)), long_edge=24)
            b = sketch(Image.new("RGB", size, "white"), long_edge=24)
            self.assertEqual(a.image().tobytes(), b.image().tobytes())

    def test_stops_before_huge_allocations(self):
        for args in ({"size": (6000, 6000)}, {"passes": 9}, {"long_edge": -1}):
            with self.assertRaises(ValueError):
                sketch(Image.new("RGB", (8, 4)), **args)

    def test_cli_auto_rotates_and_cannot_replace_reference(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            source = Path(tmp) / "絵.png"
            image = Image.new("RGB", (16, 8), "#347744")
            meta = image.getexif()
            meta[274] = 6
            meta[315] = "example"
            image.save(source, exif=meta)
            before = source.read_bytes()
            args = ["sketch", str(source), "--long-edge", "80"]
            self.assertEqual(main(args), 0)
            with Image.open(Path(tmp) / "絵-sketch.png") as out:
                self.assertEqual(out.size, (40, 80))
                self.assertFalse(out.getexif())
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main([*args, "--out", str(source), "--force"])
            self.assertEqual(before, source.read_bytes())

    def test_film_and_still_match(self):
        from shiori_pencil.timelapse import find_ffmpeg

        if not find_ffmpeg():
            self.skipTest("Install FFmpeg or imageio-ffmpeg")
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            source = Path(tmp) / "reference.png"
            Image.new("RGB", (24, 24), "navy").save(source)
            args = ["sketch", str(source), "--long-edge", "96"]
            self.assertEqual(main([*args, "--film"]), 0)
            png = source.with_name("reference-sketch.png")
            mp4 = png.with_suffix(".mp4")
            self.assertEqual(mp4.read_bytes()[4:8], b"ftyp")
            still = png.read_bytes()
            png.unlink()
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main([*args, "--film"])
            self.assertFalse(png.exists())
            self.assertEqual(main(args), 0)
            self.assertEqual(png.read_bytes(), still)
