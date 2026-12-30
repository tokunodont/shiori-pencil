"""Small, offline smoke tests for the public commands and bundled sample."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from PIL import Image

from shiori_pencil.cli import _server, main


class Commands(unittest.TestCase):
    def test_doctor(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["doctor"]), 0)
        self.assertIn("Pencil: OK", output.getvalue())
        self.assertIn("Studio: available", output.getvalue())
        self.assertIn("FFmpeg:", output.getvalue())

    def test_demo_and_existing_output(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            path = Path(folder) / "絵 の 見本" / "first.png"
            args = ["demo", "-o", str(path)]
            self.assertEqual(main(args), 0)
            with Image.open(path) as im:
                self.assertEqual(im.size, (1600, 660))
                self.assertEqual(im.format, "PNG")
                self.assertEqual(im.mode, "RGB")
                red, _green, blue = im.getpixel((1000, 370))
                self.assertGreater(red, blue)
            original = path.read_bytes()
            with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                main(args)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(main([*args, "--force", "--accent", "#2265bf"]), 0)
            with Image.open(path) as im:
                red, _green, blue = im.getpixel((1000, 370))
                self.assertLess(red, blue)

    def test_invalid_values(self):
        for flag, value in [
            ("--accent", "badhex"),
            ("--seed", "-5"),
            ("-o", "out.txt"),
        ]:
            with self.subTest(flag=flag), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    main(["demo", flag, value])
                self.assertEqual(error.exception.code, 2)

    def test_app_resources(self):
        root = _server().parent.parent
        for filename in (
            "studio/index.html",
            "studio/style.css",
            "studio/app.js",
            "examples/peruse/paint.py",
            "examples/peruse/sources.json",
        ):
            self.assertTrue((root / filename).is_file(), filename)
