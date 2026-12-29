import json, threading, subprocess, sys, secrets, webbrowser, shutil, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import mimetypes

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(root))
from shiori_pencil.album import tracks, orders
from shiori_pencil import ARTISTS

example = root / "examples/peruse"
artists = json.loads((example / "sources.json").read_text())
cache = root / "renders/studio"
samples = root.parent / "Lucubration16"
lock = threading.Lock()
state = dict(busy=False, progress="", error="")
token = secrets.token_hex(16)


def folder(t, k):
    d = cache / t / k
    if (d / "steps.json").exists():
        return d
    if orders[tracks.index(t)] == k and (samples / k / (t + ".png")).exists():
        return samples / k
    return d


def inventory():
    return {
        t: {
            k: (2 if (folder(t, k) / "Peruse.mp4").exists() else 1)
            for k in orders
            if (folder(t, k) / "steps.json").exists()
        }
        for t in tracks
    }


def render(t, keys, film):
    import tempfile

    try:
        for i, k in enumerate(keys, 1):
            state["progress"] = f"{i} / {len(keys)}　{t} · {k.title()}"
            dest = cache / t / k
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                cmd = [
                    sys.executable,
                    str(example / "paint.py"),
                    "--worker",
                    "--title",
                    t,
                    "--order",
                    k,
                ]
                if film:
                    cmd.append("--film")
                subprocess.run(cmd, cwd=tmp, check=True)
                dest.mkdir(exist_ok=True)
                for f in sorted(
                    Path(tmp).iterdir(), key=lambda x: x.name == "steps.json"
                ):
                    os.replace(f, dest / f.name)
    except Exception as e:
        print(e, flush=True)
        state["error"] = "描画に失敗しました。起動ウィンドウのログを確認してください。"
    finally:
        state["busy"] = False


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def valid(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def reply(self, obj, status=200):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if (
            not self.valid()
            or self.path != "/render"
            or self.headers.get("X-Studio") != token
        ):
            return self.send_error(403)
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length < 2048:
                raise ValueError
            t, keys, film = json.loads(self.rfile.read(length))
            if (
                t not in tracks
                or not isinstance(keys, list)
                or not 1 <= len(keys) <= 16
                or any(k not in orders for k in keys)
                or type(film) != bool
            ):
                raise ValueError
        except Exception:
            return self.send_error(400)
        with lock:
            if state["busy"]:
                return self.reply({}, 409)
            state.update(busy=True, error="", progress="準備中")
            threading.Thread(
                target=render, args=(t, list(dict.fromkeys(keys)), film)
            ).start()
        self.reply({})

    def do_GET(self):
        if not self.valid():
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path == "/config":
            return self.reply([tracks, orders, artists, ARTISTS, token])
        if path == "/status":
            return self.reply(dict(state, files=inventory()))
        if path in ["/", "/app.js", "/style.css"]:
            file = here / ("index.html" if path == "/" else path[1:])
        else:
            parts = path.split("/")
            if len(parts) != 5:
                return self.send_error(404)
            _, mode, t, k, name = parts
            if (
                t not in tracks
                or k not in orders
                or name
                not in [
                    t + ".png",
                    t + ".jpg",
                    "preview.png",
                    "Window.png",
                    "Peruse.mp4",
                    "lettering.png",
                ]
                + [x + ".png" for x in ARTISTS[k]]
            ):
                return self.send_error(404)
            file = folder(t, k) / name
        if not file.is_file():
            return self.send_error(404)
        self.send_response(200)
        if path.startswith("/download/"):
            self.send_header(
                "Content-Disposition", f'attachment; filename="{t}-{k}{file.suffix}"'
            )
        self.send_header("Content-Type", mimetypes.guess_type(file)[0])
        self.send_header("Content-Length", str(file.stat().st_size))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        with file.open("rb") as f:
            shutil.copyfileobj(f, self.wfile)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    url = f"http://127.0.0.1:{server.server_port}/"
    print(url, flush=True)
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    server.serve_forever()
