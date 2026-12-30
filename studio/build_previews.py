"""Regenerate the small, local examples shown before the first render."""

import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from shiori_pencil.album import orders, tracks


def main():
    output = here / "previews"
    output.mkdir(exist_ok=True)
    worker = here.parent / "examples/peruse/paint.py"
    for title, artist in zip(tracks, orders):
        print(title, artist, flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(
                [
                    sys.executable,
                    str(worker),
                    "--worker",
                    "--title",
                    title,
                    "--order",
                    artist,
                ],
                cwd=tmp,
                check=True,
            )
            with Image.open(Path(tmp) / "preview.png") as preview:
                preview.save(output / f"{artist}.webp", quality=84)


if __name__ == "__main__":
    main()
