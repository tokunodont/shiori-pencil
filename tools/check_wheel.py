"""Install the actual wheel off-tree and render a complete cover without Rust."""

import json
import os
import subprocess
import tempfile
import time
import tomllib
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def check_studio(app, work):
    server = subprocess.Popen(
        [app, "studio", "--no-open"],
        cwd=work,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        url = server.stdout.readline().strip()
        if not url.startswith("http://127.0.0.1:"):
            raise RuntimeError("Studio did not start")

        def get(path):
            with urlopen(url + path, timeout=20) as stream:
                return stream.read()

        for name in ("LICENSE", "ASSETS.md"):
            assert get(f"terms/{name}") == (ROOT / name).read_bytes()
        config = json.loads(get("config"))
        assert len(config["previews"]) == 16
        for key in config["orders"]:
            assert get(f"previews/{key}.webp")[8:12] == b"WEBP"
        job = Request(
            url + "render",
            data=json.dumps(["Peruse", ["hopper"], False]).encode(),
            headers={"X-Studio": config["token"], "Content-Type": "application/json"},
        )
        with urlopen(job, timeout=20) as stream:
            assert stream.status == 202
        for _ in range(240):
            state = json.loads(get("status"))
            if not state["busy"]:
                break
            time.sleep(0.5)
        else:
            raise TimeoutError("Studio did not finish")
        if state["error"]:
            raise RuntimeError(state["error"])
        assert state["files"]["Peruse"]["hopper"] == 1
        png = get("download/Peruse/hopper/Peruse.png")
        assert png.startswith(b"\x89PNG\r\n\x1a\n")
        assert png == (work / "renders/studio/Peruse/hopper/Peruse.png").read_bytes()
        print("Studio: 16 previews and one full PNG verified")
    finally:
        server.terminate()
        server.wait(timeout=10)


def main():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"][
        "version"
    ]
    wheel = ROOT / f"dist/shiori_pencil-{version}-py3-none-any.whl"
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        venv = work / "venv"
        subprocess.run(["uv", "venv", "--python", "3.11", venv], check=True, cwd=work)
        bin_dir = venv / ("Scripts" if os.name == "nt" else "bin")
        subprocess.run(
            ["uv", "pip", "install", "--python", bin_dir / "python", wheel],
            check=True,
            cwd=work,
        )
        app = bin_dir / ("shiori-pencil.exe" if os.name == "nt" else "shiori-pencil")
        for command in ("doctor", "demo"):
            subprocess.run([app, command], check=True, cwd=work, timeout=120)
        assert (work / "crossing.png").stat().st_size > 1000
        subprocess.run(
            [app, "sketch", "crossing.png", "--long-edge", "320"],
            cwd=work,
            check=True,
            timeout=120,
        )
        assert (work / "crossing-sketch.png").stat().st_size > 1000
        check_studio(app, work)


if __name__ == "__main__":
    main()
