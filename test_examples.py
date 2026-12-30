"""Check the source examples without needing a Rust compiler or a video encoder."""

import base64
import html
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image

from examples.peruse import gallery, paint
from shiori_pencil import ARTISTS
from shiori_pencil.album import orders, tracks

EXAMPLE = Path(__file__).resolve().parent / "examples" / "peruse"


class ExampleTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def run_script(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, str(EXAMPLE / "paint.py"), *args],
            cwd=self.root,
            env=dict(os.environ, SHIORI_BACKEND="numba", PYTHONUTF8="1"),
            check=False,
            capture_output=True,
            encoding="utf-8",
            timeout=90,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_small_studies(self):
        self.run_script("--study", "--out", "proof sheets")
        with Image.open(self.root / "proof sheets" / "studies.png") as sheet:
            self.assertEqual(sheet.size, (948, 316))
            self.assertGreater(sheet.convert("L").getextrema()[1], 230)
            self.assertLess(sheet.convert("L").getextrema()[0], 80)

    def test_order_can_stop_without_rust(self):
        self.run_script("--order", "watercolor", "--until", "rough")
        folder = self.root / "renders" / "watercolor"
        steps = json.loads((folder / "steps.json").read_text(encoding="utf-8"))
        self.assertEqual(steps, ["construction", "rough"])
        with Image.open(folder / "stop.png") as proof:
            self.assertEqual(proof.size, (640, 640))
        self.assertFalse((folder / "Peruse.png").exists())

    def test_invalid_batch_never_starts_a_worker(self):
        result = self.run_script(
            "--order", "hopper", "hokusai", "--until", "edges", expected=2
        )
        self.assertIn("hokusai", result.stderr)
        self.assertIn("keyblock", result.stderr)
        self.assertFalse((self.root / "renders").exists())

    def test_filename_and_label_checks(self):
        for name, title in zip(orders, tracks, strict=True):
            paint.check_title(title, [name])
        paint.check_title("Quick Fox", ["hopper"])
        for caption in ("A/B", "../x", "PRN", "A" * 49, "Preview", "STUDY", "  "):
            with self.subTest(caption=caption), self.assertRaises(ValueError):
                paint.check_title(caption, ["hopper"])

    def test_failed_worker_preserves_previous_output(self):
        image = self.root / "Peruse.png"
        image.write_bytes(b"original")

        def fail(cmd, cwd, check):
            (Path(cwd) / image.name).write_bytes(b"unfinished")
            raise subprocess.CalledProcessError(1, cmd)

        with (
            patch.object(paint.subprocess, "run", side_effect=fail),
            self.assertRaises(subprocess.CalledProcessError),
        ):
            paint.render_workflow("hopper", self.root, "Peruse")
        self.assertEqual(image.read_bytes(), b"original")
        self.assertEqual(list(self.root.iterdir()), [image])

    def test_gallery_with_one_finished_artist(self):
        sources = json.loads((EXAMPLE / "sources.json").read_text(encoding="utf-8"))
        self.assertCountEqual([row[0] for row in sources], ARTISTS)
        folder = self.root / "hopper"
        folder.mkdir()
        steps = ARTISTS["hopper"] + ["lettering", "review"]
        (folder / "steps.json").write_text(json.dumps(steps), encoding="utf-8")
        for name in ["preview", "Window", *steps[:-1]]:
            Image.new("RGB", (8, 8)).save(folder / (name + ".png"))
        rows = gallery.collect(self.root)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "hopper")
        self.assertEqual(len(rows[0][-1]), len(steps) - 1)
        self.assertTrue(rows[0][-2].startswith("data:image/jpeg;base64,"))
        with patch.object(sys, "argv", ["gallery.py", str(self.root)]):
            gallery.main()
        page = (self.root / "index.html").read_text(encoding="utf-8")
        root = EXAMPLE.parents[1]
        self.assertIn(html.escape((root / "LICENSE").read_text(encoding="utf-8")), page)
        self.assertIn(
            base64.b64encode((root / "ASSETS.md").read_bytes()).decode("ascii"), page
        )
        self.assertIn('const data = [["hopper"', page)


if __name__ == "__main__":
    unittest.main()
