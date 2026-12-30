"""Exercise Studio using an ephemeral loopback port and disposable output."""

import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from studio import server


class StudioTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.output = self.base / "renders"
        self.http = server.create_server(self.output)
        worker = threading.Thread(target=self.http.serve_forever, args=(0.025,))
        worker.start()
        self.addCleanup(self.http.server_close)
        self.addCleanup(worker.join)
        self.addCleanup(self.http.shutdown)
        self.studio = self.http.studio

    def request(self, method, path, data=None, **headers):
        connection = HTTPConnection(*self.http.server_address, timeout=5)
        try:
            connection.request(method, path, headers=headers, body=data)
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    def render(self, payload, **headers):
        headers.setdefault("Content-Type", "application/json")
        headers.setdefault("X-Studio", self.studio.token)
        return self.request("POST", "/render", json.dumps(payload), **headers)[0]

    def test_local_frontend(self):
        for path in ("/", "/app.js", "/style.css", "/config", "/status"):
            status, headers, _ = self.request("GET", path)
            self.assertEqual(status, 200)
            self.assertEqual(headers["Cross-Origin-Resource-Policy"], "same-origin")
            self.assertEqual(headers["Cache-Control"], "no-store")
        config = json.loads(self.request("GET", "/config")[2])
        self.assertEqual(set(config["previews"]), set(config["orders"]))
        self.assertEqual(len(config["tracks"]), len(config["orders"]))
        for key, *_, stages in config["artists"]:
            self.assertEqual(len(config["plans"][key]), len(stages.split()))
            with Image.open(server.previews[f"/previews/{key}.webp"]) as im:
                self.assertEqual(im.size, (800, 800))
                im.verify()
        self.assertEqual(self.request("GET", "/previews/hopper.webp")[0], 200)
        self.assertFalse(self.output.exists())

    def test_terms_match_the_packaged_files(self):
        for name in ("LICENSE", "ASSETS.md"):
            status, headers, data = self.request("GET", f"/terms/{name}")
            self.assertEqual(status, 200)
            self.assertEqual(headers.get_content_type(), "text/plain")
            self.assertEqual(data, (server.root / name).read_bytes())
        self.assertEqual(self.request("GET", "/terms/README.md")[0], 404)

    def test_only_local_requests_with_studio_token_can_render(self):
        payload = ["Peruse", ["hopper"], False]
        self.assertEqual(self.request("GET", "/config", Host="invalid")[0], 403)
        self.assertEqual(self.render(payload, Origin="https://example.org"), 403)
        self.assertEqual(self.render(payload, **{"X-Studio": "invalid"}), 403)
        self.assertEqual(self.render(payload, **{"Content-Type": "text/plain"}), 415)
        for invalid in (
            ["Unknown", ["hopper"], False],
            ["Peruse", ["bad-key"], False],
            ["Peruse", [], False],
            ["Peruse", ["hopper"], 1],
            {},
            None,
        ):
            self.assertEqual(self.render(invalid), 400)
        self.studio.video = False
        self.assertEqual(self.render(["Peruse", ["hopper"], True]), 422)
        self.studio.state["busy"] = True
        self.assertEqual(self.render(payload), 409)
        self.assertFalse(self.output.exists())

    def test_render_workflow(self):
        finished = threading.Event()

        captured = []

        def worker(title, keys, film):
            captured.append((title, keys, film))
            finished.set()

        with patch.object(self.studio, "render", worker):
            self.assertEqual(self.render(["Peruse", ["hopper", "hopper"], False]), 202)
            self.assertTrue(finished.wait(timeout=2))
            self.assertEqual(captured, [("Peruse", ["hopper"], False)])

    def test_artwork_and_video_ranges(self):
        folder = self.output / "Peruse" / "hopper"
        folder.mkdir(parents=True)
        (folder / "steps.json").write_text("[]")
        self.assertNotIn("hopper", self.studio.inventory()["Peruse"])
        for name in server.images("Peruse", "hopper"):
            (folder / name).write_bytes(b"abcdef")
        self.assertEqual(self.studio.inventory()["Peruse"]["hopper"], 2)
        status, headers, _ = self.request("GET", "/download/Peruse/hopper/Peruse.png")
        self.assertEqual(status, 200)
        self.assertIn("Peruse-hopper.png", headers["Content-Disposition"])
        path = "/image/Peruse/hopper/Peruse.mp4"
        status, headers, data = self.request("GET", path, Range="bytes=1-3")
        self.assertEqual(
            (status, headers["Content-Range"], data), (206, "bytes 1-3/6", b"bcd")
        )
        self.assertEqual(self.request("GET", path, Range="bytes=-2")[2], b"ef")
        self.assertEqual(self.request("GET", path, Range="bytes=6-")[0], 416)
        for path in (
            "/other/Peruse/hopper/Peruse.png",
            "/image/Peruse/hopper/steps.json",
            "/server.py",
            "/download/Peruse/hopper/Window.png",
        ):
            self.assertEqual(self.request("GET", path)[0], 404)

    def test_no_implicit_sample_folder_or_linked_outputs(self):
        album = self.base / "album"
        folder = album / "hopper"
        folder.mkdir(parents=True)
        (folder / "Peruse.png").write_bytes(b"example")
        path = "/image/Peruse/hopper/Peruse.png"
        self.assertEqual(self.request("GET", path)[0], 404)
        self.studio.samples = album.resolve()
        self.assertEqual(self.request("GET", path)[2], b"example")
        self.studio.samples = None
        self.output.mkdir()
        try:
            (self.output / "Peruse").symlink_to(album, target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks are unavailable")
        self.assertEqual(self.request("GET", path)[0], 404)
        with self.assertRaises(OSError):
            self.studio.paint("Peruse", "hopper", False)
