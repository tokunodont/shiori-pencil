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
