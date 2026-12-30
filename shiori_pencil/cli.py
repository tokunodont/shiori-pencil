"""Commands shared by the source checkout and installed package."""

import argparse
import os
import platform
import subprocess
import sys
import tempfile
from contextlib import nullcontext
from importlib.metadata import version
from pathlib import Path


def _server():
    here = Path(__file__).resolve().parent
    root = here / "_app" if (here / "_app").is_dir() else here.parent
    return root / "studio" / "server.py"


def _save_art(path, draw, *, force, grain, film, size=(960, 960)):
    from .timelapse import Timelapse

    if path.suffix.lower() != ".png":
        raise ValueError("Use a .png output path.")
    targets = [path]
    if film:
        targets.append(path.with_suffix(".mp4"))
    for output in targets:
        if output.is_dir():
            raise IsADirectoryError(f"{output} is a directory.")
        if (output.exists() or output.is_symlink()) and not force:
            raise FileExistsError(
                f"{output} exists. Choose another name or use --force."
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        temp = Path(folder)
        recording = (
            Timelapse(temp / targets[1].name, size=size, grain=grain)
            if film
            else nullcontext()
        )
        with recording as movie:
            draw(movie).save(temp / path.name, grain=grain)
        for output in targets:
            ready = temp / output.name
            if force:
                os.replace(ready, output)
            else:
                # Publish only if no other process has claimed the name.
                os.link(ready, output)
            print(output.absolute())


def _doctor():
    from .color import ColorCanvas
    from .timelapse import find_ffmpeg

    print(
        f"Shiori Pencil {version('shiori-pencil')} / Python {platform.python_version()}"
    )
    paper = ColorCanvas(8, 8)
    paper.line(0, 0, 7, 7, "15283f", 2)
    if paper.image(grain=0).getpixel((4, 4))[0] > 200:
        raise RuntimeError("The pencil test did not leave a mark.")
    print(f"Pencil: OK ({paper.backend})")
    print("Studio:", "available" if _server().is_file() else "missing")
    print("FFmpeg:", "found" if find_ffmpeg() else "not found (optional, for MP4)")


def _accent(value):
    value = value.removeprefix("#")
    if len(value) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in value):
        raise argparse.ArgumentTypeError("use six hex digits, e.g. e54d2d")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="shiori-pencil", description="Draw on local paper."
    )
    parser.add_argument("--version", action="version", version=version("shiori-pencil"))
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="draw a sailing boat in coloured pencil")
    demo.add_argument(
        "-o", "--out", type=Path, default=Path("crossing.png"), help="output PNG"
    )
    demo.add_argument("--force", action="store_true", help="replace an existing PNG")
    demo.add_argument(
        "--accent", type=_accent, default="e54721", help="sail colour in hex"
    )
    demo.add_argument(
        "--seed", type=int, default=83, help="non-negative paper and stroke seed"
    )
    sketch_parser = commands.add_parser(
        "sketch", help="redraw a local picture with colour pencils"
    )
    sketch_parser.add_argument("source", type=Path, help="image file, e.g. photo.jpg")
    sketch_parser.add_argument(
        "-o", "--out", type=Path, help="default: NAME-sketch.png"
    )
    sketch_parser.add_argument(
        "--long-edge", type=int, default=1200, help="1–4096 pixels"
    )
    sketch_parser.add_argument("--passes", type=int, choices=(1, 2, 3, 4), default=4)
    sketch_parser.add_argument("--seed", type=int, default=83)
    sketch_parser.add_argument(
        "--force", action="store_true", help="replace an existing sketch"
    )
    for command in (demo, sketch_parser):
        command.add_argument(
            "--film", action="store_true", help="also record a silent MP4"
        )
    studio = commands.add_parser("studio", help="open the local print studio")
    studio.add_argument(
        "--no-open", action="store_true", help="print the local URL only"
    )
    studio.add_argument("--output", type=Path, default=Path("renders/studio"))
    studio.add_argument("--samples", type=Path, help="previously rendered album folder")
    commands.add_parser("doctor", help="test the pencil and check optional features")
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            if args.seed < 0:
                parser.error("--seed must be non-negative")
            from .demo import crossing

            _save_art(
                args.out,
                lambda movie: crossing(seed=args.seed, accent=args.accent, movie=movie),
                force=args.force,
                grain=7,
                film=args.film,
                size=(1280, 528),
            )
        elif args.command == "sketch":
            from .sketch import sketch

            path = args.out or args.source.with_name(args.source.stem + "-sketch.png")
            outputs = [path, path.with_suffix(".mp4")] if args.film else [path]
            if any(p.exists() and p.samefile(args.source) for p in outputs):
                parser.error(
                    "Keep the original picture. Choose a different output file."
                )
            _save_art(
                path,
                lambda movie: sketch(
                    args.source,
                    long_edge=args.long_edge,
                    passes=args.passes,
                    seed=args.seed,
                    movie=movie,
                ),
                force=args.force,
                grain=8,
                film=args.film,
            )
        elif args.command == "doctor":
            _doctor()
        else:
            script = _server()
            if not script.is_file():
                raise FileNotFoundError("Studio is missing. Reinstall Shiori Pencil.")
            cmd = [sys.executable, str(script), "--output", str(args.output.absolute())]
            if args.samples is not None:
                cmd.extend(["--samples", str(args.samples.absolute())])
            if args.no_open:
                cmd.append("--no-open")
            if os.name == "posix":
                os.execv(sys.executable, cmd)
            return subprocess.call(cmd)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    except KeyboardInterrupt:
        return 130
    return 0
