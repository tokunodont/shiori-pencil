"""Render the sixteen sample covers into one album directory."""

import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from shiori_pencil import Harness
from shiori_pencil.album import orders, tracks

if __package__:
    from .paint import render_workflow
else:
    from paint import render_workflow


def main():
    parser = argparse.ArgumentParser(description="タイトル入りの見本16枚を描画します。")
    parser.add_argument("output", nargs="?", type=Path, default=Path("renders/album"))
    args = parser.parse_args()
    titles = dict(zip(orders, tracks, strict=True))
    batch = Harness(None)
    for name in orders:
        batch.preset(name, [])

    def render(name, folder):
        title = titles[name]
        print(f"{title} ({name}) を描画中…", flush=True)
        render_workflow(name, folder, title)
        target = folder.parent / (title + ".jpg")
        with TemporaryDirectory(dir=folder.parent) as tmp:
            copy = Path(tmp) / target.name
            copy.write_bytes((folder / target.name).read_bytes())
            copy.replace(target)
        print(target, flush=True)

    try:
        batch.run_many(*orders, output=args.output, runner=render)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    except subprocess.CalledProcessError as exc:
        parser.exit(1, f"描画を中止しました（終了コード {exc.returncode}）。\n")


if __name__ == "__main__":
    main()
