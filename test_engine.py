import unittest, tempfile
from shiori_pencil import Canvas, Stroke, erase


class Engine(unittest.TestCase):
    def test_change(self):
        c = Canvas(64, 2)
        a = Stroke("10 10 50 50")
        b = Stroke("10 20 50 50")
        c.set("a", a).set("b", b)
        before = c.image().tobytes()
        c.set("a", b)
        self.assertEqual(c.counts, {"a": 1, "b": 1})
        self.assertNotEqual(c.image().tobytes(), before)
        c.set("a", b).image()
        self.assertEqual(c.counts, {"a": 2, "b": 1})
        self.assertEqual(
            c.image().tobytes(), Canvas(64, 2).set("a", b).set("b", b).image().tobytes()
        )

    def test_erase(self):
        c = Canvas(64, 1)
        s = Stroke("5 30 55 30", 1, 3, 0)
        old = c.set("a", s).image()
        clean = c.set("b", erase("30 5 30 55", 6)).image()
        self.assertGreater(clean.getpixel((30, 30)), old.getpixel((30, 30)))
        c.set("a", Stroke("5 30 55 30", 2, 3, 0))
        self.assertGreater(c.image().getpixel((30, 30)), old.getpixel((30, 30)))
        self.assertEqual(c.counts["b"], 1)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:

            def make():
                return Canvas(64, 1, cache=d).set(
                    "a", Stroke("1 1 50 50"), erase("20 20 25 25", 4)
                )

            c = make()
            self.assertEqual(list(c.frames(64))[-1].tobytes(), c.image().tobytes())
            self.assertEqual(make().image().tobytes(), c.image().tobytes())
            self.assertEqual(c.image((0, 0, 60, 30), 30).size, (30, 15))


class ColorTests(unittest.TestCase):
    def test_pigment(self):
        from shiori_pencil import ColorCanvas

        p = ColorCanvas(32, 32, "ffffff")
        p.line(0, 10, 31, 10, "ff0000", 3)
        self.assertGreater(
            p.image(0).getpixel((10, 10))[0], p.image(0).getpixel((10, 10))[1]
        )
        q = ColorCanvas(16, 16)
        q.inset(p, (0, 0), box=(0, 0, 16, 16))
        self.assertEqual(q.image(0).tobytes(), p.image(0, box=(0, 0, 16, 16)).tobytes())
        with self.assertRaises(TypeError):
            q.inset(p.image(), (0, 0))

    def test_mix(self):
        from shiori_pencil import ColorCanvas

        q = ColorCanvas(32, 32)
        s = Canvas(32, 1).set("a", Stroke("4 4 27 27", 1, 3))
        before = q.image().tobytes()
        q.graphite(s, (-1, -1), (32, 32))
        self.assertNotEqual(before, q.image().tobytes())


class NativeTests(unittest.TestCase):
    def test_batch(self):
        from shiori_pencil import ColorCanvas
        from shiori_pencil.build_rust import target
        import random
        import numpy as np

        if not target.exists():
            self.skipTest("Rust not built")

        def draw(engine):
            rng = random.Random(52)
            c = ColorCanvas(45, 33, backend=engine)
            for i in range(8210):
                c.line(
                    *(rng.uniform(-8, 60) for _ in range(4)),
                    (i % 255, 120, 20),
                    rng.choice([1, 2, 2.7, 4.3]),
                    0.6,
                )
            c.line(-1.5, 4.5, 8.5, 4.5, "f6ee23")
            c.flush()
            return c._rgb

        np.testing.assert_array_equal(draw("rust"), draw("numba"))

    def test_invalid(self):
        from shiori_pencil import ColorCanvas

        c = ColorCanvas(4, 4)
        with self.assertRaises(ValueError):
            c.line(0, 0, float("nan"), 0, "ffffff")


class WetTests(unittest.TestCase):
    def test_pigment(self):
        import numpy as np
        from shiori_pencil.water import diffuse
        from shiori_pencil.build_rust import target

        if not target.exists():
            self.skipTest("Build Rust first")
        a = np.zeros((512, 512, 4), dtype=np.uint8)
        a[120, 120, 1] = 137
        a[230:290, 230:290, 0] = 220
        a[250:260, 250:260, 2] = 170
        frames = diffuse(a)
        self.assertEqual(int(frames[2, 120, 120, 0]), 137)
        self.assertGreater(int(frames[1, 248, 253, 1]), 0)
        self.assertEqual(int(frames[1, 248, 253, 0]), 0)
        with self.assertRaises(ValueError):
            diffuse(a[:2])

    def test_wash(self):
        from shiori_pencil import ColorCanvas
        from shiori_pencil.build_rust import target

        if not target.exists():
            self.skipTest("Build Rust first")
        c = ColorCanvas(175, 93)
        c.line(15, 50, 164, 55, "154875", 12)
        old = c.image().tobytes()
        c.watercolor(strength=0)
        self.assertEqual(old, c.image().tobytes())
        c.watercolor()
        self.assertNotEqual(old, c.image().tobytes())


class FilmTests(unittest.TestCase):
    def test_movie(self):
        from pathlib import Path
        from shiori_pencil import ColorCanvas
        from shiori_pencil.build_rust import target
        import shutil

        if not shutil.which("ffmpeg"):
            self.skipTest("Install FFmpeg")

        def draw(c):
            c.line(1, 3, 45, 30, "ef3216", 4)
            c.line(5, 30, 48, 9, "112233", 5)
            if target.exists():
                c.watercolor()

        with tempfile.TemporaryDirectory() as d:
            a, b = ColorCanvas(50, 40), ColorCanvas(50, 40)
            file = Path(d) / "test.mp4"
            with a.timelapse(file, every=1, size=(64, 64), fps=10, hold=0.2) as rec:
                draw(a)
            draw(b)
            self.assertEqual(a.image().tobytes(), b.image().tobytes())
            self.assertGreaterEqual(rec.frames, 5)
            self.assertEqual(file.read_bytes()[4:8], b"ftyp")
            old = file.read_bytes()
            with self.assertRaises(ValueError):
                with a.timelapse(file, size=(32, 32)):
                    raise ValueError("abort")
            self.assertEqual(old, file.read_bytes())
            self.assertIsNone(a._recorder)


class Workflow(unittest.TestCase):
    def test_batch(self):
        from shiori_pencil import Harness

        h = Harness([])
        h.step("a")(lambda c: c.append("a"))
        h.step("b")(lambda c: c.append("b"))
        h.step("c", after=["a"])(lambda c: c.append("c"))
        h.preset("one", list("abc"))
        h.preset("two", list("bac"))
        with self.assertRaises(ValueError):
            h.validate(list("cab"))
        self.assertEqual(h.run("two", until="a"), ["b", "a"])
        with tempfile.TemporaryDirectory() as root:
            seen = []

            def run(name, path):
                seen.append(name)
                return path.name

            with self.assertRaises(ValueError):
                h.run_many("one", "unknown", output=root, runner=run)
            self.assertEqual(seen, [])
            self.assertEqual(
                h.run_many("two", "one", "two", output=root, runner=run),
                {"two": "two", "one": "one"},
            )
            self.assertEqual(seen, ["two", "one"])

    def test_revision(self):
        from shiori_pencil import Painting

        p = Painting(48, 48)
        p.wet = True
        p.checkpoint("before")
        with self.assertRaises(RuntimeError):
            p.glaze("eeeeee")
        p.dry()
        p.line(2, 2, 40, 40, "000000")
        p.restore("before")
        self.assertTrue(p.wet)
        self.assertEqual(p.marks, 0)


class Artists(unittest.TestCase):
    def test_plans(self):
        from shiori_pencil import ARTISTS, artist_harness

        self.assertEqual(len(ARTISTS), 10)
        for key, steps in ARTISTS.items():
            plan = steps + ["lettering", "review"]
            ops = {name: lambda c, k=name: c.append(k) for name in plan}
            h = artist_harness([], key, ops)
            self.assertEqual(h.run(key), plan)
            with self.assertRaises(ValueError):
                h.validate(plan[::-1])
            with self.assertRaises(KeyError):
                artist_harness([], key, {})
