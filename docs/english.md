# Shiori Pencil

A Python drawing library for graphite, coloured pencil and watercolour, with a local browser studio. The Studio interface and artist notes are in Japanese. [日本語](../README.md)

![Crossing, a red sail and a lighthouse drawn in coloured pencil](images/crossing.webp)

**You can sell your own original work** without crediting or paying Shiori Pencil. You can also modify and resell the code under the [MIT License](../LICENSE) with the required notices. The example artwork and logo have [separate terms](../ASSETS.md#code-outputs-and-bundled-artwork).

## Start with a drawing

Open `START.html` in the release ZIP to browse the illustrated samples offline. To draw, install [uv](https://docs.astral.sh/uv/getting-started/installation/), open a terminal in the source directory and run the commands below. The first run downloads the dependencies and compiles the drawing kernels.

```sh
uv run --frozen shiori-pencil demo
uv run --frozen shiori-pencil demo --accent 235687 -o blue.png
uv run --frozen shiori-pencil sketch studio/previews/hopper.webp -o sketch.png
uv run --frozen shiori-pencil studio
```

The demo draws `crossing.png`. The [source](../shiori_pencil/demo.py) shows how to vary stroke width and pressure. Replace the sketch input with your own photo. Use `--passes 2` to stop at a rough study, or `--long-edge 1800` to increase resolution. The default output is a new PNG beside your input.

In Studio, choose an artist, select **描画する** to render, and use **書き出し** to download a 2560 px square cover. Select two artists to compare their drawing processes. Output goes to `renders/studio/` unless you set `--output`. The server listens on loopback only. Press Control+C in the terminal to stop it.

![Studio comparing two workflows](images/studio.webp)

## Use Python

In a Python 3.11+ virtual environment, install the source directory with `python -m pip install .` or install the downloaded wheel by filename. The installed command is `shiori-pencil`. Run `shiori-pencil doctor` for a pencil test and an FFmpeg availability check.

```python
from shiori_pencil import ColorCanvas

page = ColorCanvas(800, 600, paper="#f8f3e5", seed=83)
page.line(30, 40, 700, 520, "#18395c", width=4, pressure=0.72)
page.line(100, 510, 640, 180, "#d5442c", width=8, pressure=0.5)
page.watercolor(strength=0.55, texture=0.4)
page.save("study.png")
```

The origin is the upper left. Coordinates and widths are pixels. Pressure is in the range 0–1. For editable monochrome layers, use `Canvas` with `Stroke` and `erase`. For image input, `sketch(path)` returns a new `ColorCanvas` that you can keep drawing on.

Numba handles pencil and watercolour without a Rust installation. Rust acceleration is optional. For silent MP4 export, use `uv run --frozen --extra video shiori-pencil studio` or install `".[video]"` from the source tree. A system FFmpeg with libx264 takes precedence. To record the demo, run `uv run --frozen --extra video shiori-pencil demo --film -o sailing.png`. The same flag works with `sketch`.

See the [drawing guide](guide.md) for code examples and [artist notes](../ARTISTS.md) for the sources behind the 16 interpretations.
