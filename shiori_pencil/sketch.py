"""Follow a reference with long, loose strokes, then pick out dark edges."""

import math
import random

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from ._validation import dimensions
from .color import ColorCanvas

# Grid spacing, stroke length, pencil width, pressure and reference blur.
_PASSES = (
    (8, 37, 10, 0.10, 3),
    (4, 18, 5, 0.19, 1),
    (2, 7, 2.6, 0.52, 0.3),
    (2, 5, 1.7, 0.71, 0),
)


def _prepare(image):
    if image.width < 1 or image.height < 1:
        raise ValueError("The reference must not be empty.")
    if image.width * image.height > 40_000_000:
        raise ValueError("Resize the reference to 40 megapixels or less.")
    reference = ImageOps.exif_transpose(image)
    # Keep the gradient fields small even with full-resolution phone photos.
    reference.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
    if reference.mode in ("RGB", "L") and "transparency" not in reference.info:
        return reference.convert("RGB")
    rgba = reference.convert("RGBA")
    rgb = Image.new("RGB", reference.size, "white")
    rgb.paste(rgba, mask=rgba.getchannel("A"))
    return rgb


def _directions(image):
    lum = np.asarray(image.convert("L"), dtype=float)
    dy = np.gradient(lum, axis=0) if image.height > 1 else np.zeros_like(lum)
    dx = np.gradient(lum, axis=1) if image.width > 1 else np.zeros_like(lum)
    return lum, np.arctan2(dx, -dy), np.hypot(dx, dy)


def sketch(
    source, *, size=None, long_edge=1200, seed=83, passes=4, backend=None, movie=None
):
    """Redraw a path or a Pillow image, returning a new ColorCanvas.

    The longer edge is 1200 px by default. Pass size=(width, height) to use
    exact dimensions. Set passes to 1–4 to stop after a particular layer.
    Pass an open Timelapse as movie to record each pass in progress.
    """
    if type(passes) is not int or not 1 <= passes <= len(_PASSES):
        raise ValueError("Expected 1 to 4 passes.")
    if type(seed) is not int or seed < 0:
        raise ValueError("Expected a non-negative integer seed.")
    if type(long_edge) is not int or not 1 <= long_edge <= 4096:
        raise ValueError("Expected a long edge from 1 to 4096 pixels.")
    if isinstance(source, Image.Image):
        ref = _prepare(source)
    else:
        try:
            with Image.open(source) as image:
                ref = _prepare(image)
        except Image.DecompressionBombError as exc:
            raise ValueError("Resize the reference to 40 megapixels or less.") from exc
    if size is None:
        scale = long_edge / max(ref.size)
        size = tuple(max(1, round(d * scale)) for d in ref.size)
    w, h = dimensions(size)
    if max(w, h) > 4096:
        raise ValueError("Sketch dimensions must be at most 4096 pixels.")
    page = ColorCanvas(w, h, "f9f6ec", seed=seed + 4, backend=backend)
    if movie is not None:
        # Capture by row so the initial broad pass gets as much time as the
        # finer passes. Disable automatic ticks by exceeding the mark count.
        movie.follow(page, every=w * h + 1)
    rng = random.Random(seed)
    for stage, (gap, length, width, pressure, blur) in enumerate(_PASSES[:passes]):
        image = ref.filter(ImageFilter.GaussianBlur(blur))
        lum, angle, edge = _directions(image)
        rgb = image.load()
        frame = 0
        for row in range(0, h, gap):
            for col in range(0, w, gap):
                x = col + rng.random() * gap
                y = row + rng.random() * gap
                i = min(ref.width - 1, int(x * ref.width / w))
                j = min(ref.height - 1, int(y * ref.height / h))
                # Leave paper showing through highlights. Reserve the last
                # pass for the darkest contours, not a uniform black outline.
                if lum[j, i] > 222 and rng.random() < 0.79:
                    continue
                if stage == 3 and (edge[j, i] < 18 or lum[j, i] > 132):
                    continue
                a = (
                    angle[j, i]
                    if edge[j, i] > 10
                    else -0.94 + 0.25 * math.sin(0.008 * x + 0.01 * y)
                )
                a += rng.gauss(0, 0.13)
                t = length * rng.uniform(0.26, 0.65)
                u, v = t * math.cos(a), t * math.sin(a)
                page.line(
                    x - u,
                    y - v,
                    x + u,
                    y + v,
                    rgb[i, j],
                    width * rng.uniform(0.7, 1.15),
                    pressure * rng.uniform(0.72, 1.18),
                )
            if movie is not None and (row + gap) * 24 >= (frame + 1) * h:
                movie.capture()
                frame += 1
    return page
