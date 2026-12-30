"""Loopback-only Studio for the bundled example. No network assets or uploads."""

import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(root))
from shiori_pencil import ARTISTS
from shiori_pencil._notices import notice_files
from shiori_pencil.album import orders, tracks
from shiori_pencil.timelapse import find_ffmpeg

example = root / "examples/peruse"
artists = json.loads((example / "sources.json").read_text(encoding="utf-8"))
names = {row[0]: row[1] for row in artists}
previews = {f"/previews/{k}.webp": here / "previews" / f"{k}.webp" for k in orders}
static = {
    "/": here / "index.html",
    "/app.js": here / "app.js",
    "/style.css": here / "style.css",
    **previews,
    **{f"/terms/{name}": path for name, path in notice_files().items()},
}
types = {
    "": "text/plain; charset=utf-8",
    ".md": "text/plain; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".webp": "image/webp",
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".mp4": "video/mp4",
}


def downloads(title):
    return (f"{title}.png", f"{title}.jpg", "Peruse.mp4")


def images(title, key):
    return (
        *downloads(title),
        "preview.png",
        "Window.png",
        "lettering.png",
        *(f"{step}.png" for step in ARTISTS[key]),
    )


def complete(folder, title, key):
    """An interrupted render or an --until study isn't a finished cover."""
    if not (folder / "steps.json").is_file():
        return False
    for name in images(title, key):
        if name != "Peruse.mp4":
            file = folder / name
            if not file.is_file() or file.is_symlink():
                return False
    return True


class Studio:
    def __init__(self, output, samples=None):
        self.output = output.resolve()
        self.samples = samples.resolve() if samples else None
        self.lock = threading.Lock()
        self.state = {"busy": False, "progress": "", "error": ""}
        self.token = secrets.token_hex(24)
        self.video = find_ffmpeg() is not None

    def folder(self, title, key):
        folder = self.output / title / key
        if not folder.resolve().is_relative_to(self.output):
            return None
        if (folder / "steps.json").is_file():
            return folder
        if self.samples and orders[tracks.index(title)] == key:
            sample = self.samples / key
            if sample.resolve().is_relative_to(self.samples):
                return sample
        return None

    def inventory(self):
        result = {t: {} for t in tracks}
        for title in tracks:
            if not self.samples and not (self.output / title).is_dir():
                continue
            for key in orders:
                folder = self.folder(title, key)
                if folder and complete(folder, title, key):
                    film = folder / "Peruse.mp4"
                    result[title][key] = (
                        2 if film.is_file() and not film.is_symlink() else 1
                    )
        return result

    def run(self, title, keys, film):
        if film and not self.video:
            return 422, {"error": "FFmpeg が見つかりません。録画をオフにしてください。"}
        with self.lock:
            if self.state["busy"]:
                return 409, {"error": "別の描画が進行中です。"}
            self.state.update(busy=True, error="", progress="準備中…")
            threading.Thread(target=self.render, args=(title, keys, film)).start()
        return 202, {}

    def render(self, title, keys, film):
        error = ""
        try:
            for i, key in enumerate(keys, 1):
                with self.lock:
                    self.state["progress"] = (
                        f"{i} / {len(keys)}　{title} · {names[key]}"
                    )
                self.paint(title, key, film)
        except OSError as exc:
            print(exc, file=sys.stderr, flush=True)
            error = "保存先の空き容量と書き込み権限を確認してください。"
        except (RuntimeError, subprocess.SubprocessError) as exc:
            print(exc, file=sys.stderr, flush=True)
            error = "描画できませんでした。起動したターミナルのログを確認してください。"
        finally:
            with self.lock:
                self.state.update(busy=False, error=error, progress="")

    def paint(self, title, key, film):
        dest = self.output / title / key
        if dest.resolve() != dest:
            raise OSError("Studio does not write through symlinked folders.")
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            cmd = [
                sys.executable,
                str(example / "paint.py"),
                "--worker",
                "--title",
                title,
                "--order",
                key,
            ]
            if film:
                cmd.append("--film")
            subprocess.run(cmd, cwd=tmp, check=True)
            if not complete(Path(tmp), title, key) or (
                film and not (Path(tmp) / "Peruse.mp4").is_file()
            ):
                raise RuntimeError("Incomplete output")
            dest.mkdir(exist_ok=True)
            for file in sorted(
                Path(tmp).iterdir(), key=lambda x: x.name == "steps.json"
            ):
                os.replace(file, dest / file.name)


def request_data(data):
    value = json.loads(data)
    if type(value) is not list or len(value) != 3:
        raise ValueError
    title, keys, film = value
    if (
        title not in tracks
        or type(keys) is not list
        or not 1 <= len(keys) <= len(orders)
        or any(k not in orders for k in keys)
        or type(film) is not bool
    ):
        raise ValueError
    return title, list(dict.fromkeys(keys)), film


def byte_range(header, size):
    """Parse a single inclusive range for Safari's video player."""
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", header)
    if match is None or not any(match.groups()):
        raise ValueError
    first, last = match.groups()
    start = int(first) if first else max(0, size - int(last))
    end = min(size - 1, int(last)) if first and last else size - 1
    if start > end:
        raise ValueError
    return start, end


class Handler(BaseHTTPRequestHandler):
    timeout = 20

    def log_message(self, *args):
        pass

    def valid(self):
        host = f"127.0.0.1:{self.server.server_port}"
        return (
            self.headers.get("Host") == host
            and self.headers.get("Origin", "http://" + host) == "http://" + host
            and self.headers.get("Sec-Fetch-Site") in (None, "none", "same-origin")
        )

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; base-uri 'none'; "
            "frame-ancestors 'none'; form-action 'none'",
        )
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def reply(self, obj, status=200):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        studio = self.server.studio
        if (
            not self.valid()
            or self.path != "/render"
            or self.headers.get("X-Studio") != studio.token
        ):
            return self.send_error(403)
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length < 2048:
                raise ValueError
            data = request_data(self.rfile.read(length))
        except (ValueError, RecursionError):
            return self.send_error(400)
        status, response = studio.run(*data)
        self.reply(response, status)

    def do_GET(self):
        if not self.valid():
            return self.send_error(403)
        studio = self.server.studio
        path = urlsplit(self.path).path
        if path == "/config":
            return self.reply(
                {
                    "tracks": tracks,
                    "orders": orders,
                    "artists": artists,
                    "plans": ARTISTS,
                    "token": studio.token,
                    "video": studio.video,
                    "previews": [
                        k for k in orders if previews[f"/previews/{k}.webp"].is_file()
                    ],
                }
            )
        if path == "/status":
            with studio.lock:
                state = studio.state.copy()
            return self.reply(dict(state, files=studio.inventory()))
        if path in static:
            return self.serve(static[path])
        parts = path.split("/")
        if len(parts) != 5:
            return self.send_error(404)
        _, mode, title, key, name = parts
        if (
            title not in tracks
            or key not in orders
            or mode not in ("image", "download")
        ):
            return self.send_error(404)
        allowed = downloads(title) if mode == "download" else images(title, key)
        folder = studio.folder(title, key)
        if not folder or name not in allowed:
            return self.send_error(404)
        self.serve(folder / name, f"{title}-{key}" if mode == "download" else None)

    def serve(self, file, download=None):
        if not file.is_file() or file.is_symlink():
            return self.send_error(404)
        try:
            with file.open("rb") as stream:
                size = os.fstat(stream.fileno()).st_size
                ranged = file.suffix == ".mp4" and "Range" in self.headers
                if ranged:
                    try:
                        start, end = byte_range(self.headers["Range"], size)
                    except ValueError:
                        self.send_response(416)
                        self.send_header("Content-Range", f"bytes */{size}")
                        self.end_headers()
                        return
                    self.send_response(206)
                    self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                    stream.seek(start)
                    size = end - start + 1
                else:
                    self.send_response(200)
                if download:
                    self.send_header(
                        "Content-Disposition",
                        f'attachment; filename="{download}{file.suffix}"',
                    )
                if file.suffix == ".mp4":
                    self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Type", types[file.suffix])
                self.send_header("Content-Length", str(size))
                self.end_headers()
                if not ranged:
                    return shutil.copyfileobj(stream, self.wfile)
                while size and (chunk := stream.read(min(size, 65536))):
                    self.wfile.write(chunk)
                    size -= len(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass  # The browser closed a video, changed the view, or left the page.


def create_server(output, samples=None):
    studio = Studio(output, samples)
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.studio = studio
    return server


def main():
    parser = argparse.ArgumentParser(
        description="Start Shiori Pencil Studio on this computer."
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Print the local URL without opening a browser",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=root / "renders/studio",
        help="Directory for rendered artwork",
    )
    parser.add_argument(
        "--samples",
        type=Path,
        help="Optional existing album folder with one subfolder per artist",
    )
    args = parser.parse_args()
    if args.samples and not args.samples.is_dir():
        parser.error("--samples must be an existing directory")
    if args.output.exists() and not args.output.is_dir():
        parser.error("--output must be a directory")
    with create_server(args.output, args.samples) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, flush=True)
        print(
            f"保存先　{server.studio.output}\n終了するには Control+C を押してください。",
            flush=True,
        )
        if not args.no_open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
