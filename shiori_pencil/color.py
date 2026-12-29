"""Colour pencil on rectangular paper. All coordinates in output pixels."""

import math
import numpy as np
from numba import njit
from PIL import Image


@njit(cache=True)
def _mark(rgb, tooth, x, y, u, v, colour, width, pressure, phase):
    h, w = tooth.shape
    length = math.hypot(u - x, v - y)
    n = max(1, math.ceil(length))
    rad = max(0.52, width * 0.5)
    for i in range(n + 1):
        t = i / n
        a = round(x + (u - x) * t)
        b = round(y + (v - y) * t)
        force = pressure * (0.966 + 0.034 * math.sin(phase + i * 0.059))
        for j in range(max(0, int(b - rad)), min(h, int(b + rad) + 1)):
            for k in range(max(0, int(a - rad)), min(w, int(a + rad) + 1)):
                d = ((j - b) ** 2 + (k - a) ** 2) / rad**2
                if d >= 1:
                    continue
                f = min(
                    1.0,
                    force
                    * min(1.0, 1.7 * (1 - d))
                    * max(0.35, 1 + 0.095 * tooth[j, k]),
                )
                for channel in range(3):
                    rgb[j, k, channel] += f * (colour[channel] - rgb[j, k, channel])


class ColorCanvas:
    def __init__(self, width, height, paper="fffaf0", seed=83):
        self._tooth = np.random.default_rng(seed).standard_normal(
            (height, width), dtype=np.float32
        )
        self._rgb = np.empty((height, width, 3), dtype=np.float32)
        self._rgb[:] = self._color(paper)
        self.marks = 0

    @staticmethod
    def _color(value):
        rgb = tuple(bytes.fromhex(value) if isinstance(value, str) else value)
        if len(rgb) != 3 or not all(0 <= x <= 255 for x in rgb):
            raise ValueError("Expected RGB")
        return tuple(map(float, rgb))

    def line(self, x, y, u, v, color, width=1, pressure=1):
        if width <= 0 or not 0 <= pressure <= 1:
            raise ValueError("Invalid width or pressure")
        _mark(
            self._rgb,
            self._tooth,
            float(x),
            float(y),
            float(u),
            float(v),
            self._color(color),
            float(width),
            float(pressure),
            self.marks * 2.39,
        )
        self.marks += 1

    def graphite(self, layer, origin, size, color="201827", bottom=None, strength=1.0):
        from . import Canvas

        if not isinstance(layer, Canvas):
            raise TypeError("Expected Canvas")
        mask = np.clip((246 - np.asarray(layer.image(), dtype="f")) * strength, 0, 255)
        if bottom is not None:
            mask[bottom:] = 0
        m = np.asarray(Image.fromarray(mask).resize(size, Image.Resampling.BILINEAR))
        x, y = origin
        h, w = self._tooth.shape
        l, t = max(0, x), max(0, y)
        r, b = min(w, x + size[0]), min(h, y + size[1])
        if r <= l or b <= t:
            return
        region = self._rgb[t:b, l:r]
        region += (np.array(self._color(color), dtype="f") - region) * (
            m[t - y : b - y, l - x : r - x, None] / 255
        )

    def inset(self, other, origin, box=None, size=None):
        if not isinstance(other, ColorCanvas):
            raise TypeError("Expected ColorCanvas")
        x, y = origin
        src = other._rgb
        if box is not None:
            l, t, r, b = box
            src = src[t:b, l:r]
        if size:
            src = np.asarray(
                Image.fromarray(np.clip(src, 0, 255).astype("uint8")).resize(
                    size, Image.Resampling.LANCZOS
                )
            )
        h, w = src.shape[:2]
        if min(x, y) < 0 or y + h > self._rgb.shape[0] or x + w > self._rgb.shape[1]:
            raise ValueError("Inset outside page")
        self._rgb[y : y + h, x : x + w] = src

    def image(self, grain=5, box=None, size=None):
        rgb = self._rgb
        tooth = self._tooth
        if box:
            l, t, r, b = box
            rgb = rgb[t:b, l:r]
            tooth = tooth[t:b, l:r]
        out = Image.fromarray(
            np.clip(rgb + tooth[:, :, None] * grain, 0, 255).astype("uint8")
        )
        return out.resize(size, Image.Resampling.LANCZOS) if size else out

    def save(self, path, **options):
        self.image(**options).save(path)
