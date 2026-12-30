"""Colour pencil on rectangular paper. All coordinates in output pixels."""

import math
from functools import lru_cache

import numpy as np
from numba import njit
from PIL import Image

from ._native import native_backend
from ._validation import crop, dimensions, point


@lru_cache(maxsize=512)
def _hex(s):
    return ColorCanvas._color(s)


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
    """Draw in output pixels with a six-digit hex colour or an RGB triple."""

    def __init__(self, width, height, paper="fffaf0", seed=83, *, backend=None):
        width, height = dimensions((width, height))
        paper = self._color(paper)
        native = native_backend(backend)
        self._native = native.paint_v1 if native is not None else None
        self.backend = "rust" if native is not None else "numba"
        self._queue = []

        self._tooth = np.random.default_rng(seed).standard_normal(
            (height, width), dtype=np.float32
        )
        self._rgb = np.empty((height, width, 3), dtype=np.float32)
        self._rgb[:] = paper
        self.marks = 0
        self._recorder = None

    @staticmethod
    def _color(value):
        try:
            if isinstance(value, str):
                value = bytes.fromhex(value.removeprefix("#"))
            rgb = tuple(value)
            if len(rgb) == 3 and all(0 <= x <= 255 for x in rgb):
                return tuple(map(float, rgb))
        except (TypeError, ValueError, OverflowError):
            pass
        raise ValueError("Expected RGB values in [0, 255] or hex like '#17385b'")

    def line(self, x, y, u, v, color, width=1, pressure=1):
        """Draw one segment. Width is in pixels, pressure is in [0, 1]."""
        if width <= 0 or not math.isfinite(width) or not 0 <= pressure <= 1:
            raise ValueError("Expected positive finite width and pressure in [0, 1]")
        rgb = _hex(color) if isinstance(color, str) else self._color(color)
        args = (float(x), float(y), float(u), float(v))
        if (
            not all(map(math.isfinite, args))
            or max(abs(args[2] - args[0]), abs(args[3] - args[1])) > 1e7
        ):
            raise ValueError("Invalid line geometry")
        if self._native:
            self._queue.append(
                (*args, *rgb, float(width), float(pressure), self.marks * 2.39)
            )
            if len(self._queue) >= 8192:
                self.flush()
        else:
            _mark(
                self._rgb,
                self._tooth,
                *args,
                rgb,
                float(width),
                float(pressure),
                self.marks * 2.39,
            )
        self.marks += 1
        if self._recorder:
            self._recorder.tick()

    def flush(self):
        if not self._queue:
            return
        batch = np.asarray(self._queue, dtype=np.float64)
        h, w = self._tooth.shape
        if (
            batch.shape != (len(self._queue), 10)
            or self._rgb.shape != (h, w, 3)
            or self._rgb.dtype != np.float32
            or self._tooth.dtype != np.float32
            or not self._rgb.flags.carray
            or not self._tooth.flags.c_contiguous
            or not self._tooth.flags.aligned
            or np.shares_memory(self._rgb, self._tooth)
        ):
            raise RuntimeError("Invalid native paint buffers")
        self._native(
            self._rgb.ctypes.data,
            self._tooth.ctypes.data,
            w,
            h,
            batch.ctypes.data,
            len(batch),
        )
        self._queue.clear()

    def graphite(self, layer, origin, size, color="201827", bottom=None, strength=1.0):
        from . import Canvas

        if not isinstance(layer, Canvas):
            raise TypeError("Expected Canvas")
        x, y = point(origin)
        size = dimensions(size)
        if not math.isfinite(strength) or strength < 0:
            raise ValueError("Expected nonnegative finite strength")
        self.flush()
        mask = np.clip((246 - np.asarray(layer.image(), dtype="f")) * strength, 0, 255)
        if bottom is not None:
            mask[bottom:] = 0
        m = np.asarray(Image.fromarray(mask).resize(size, Image.Resampling.BILINEAR))
        h, w = self._tooth.shape
        l, t = max(0, x), max(0, y)
        r, b = min(w, x + size[0]), min(h, y + size[1])
        if r <= l or b <= t:
            return
        region = self._rgb[t:b, l:r]
        region += (np.array(self._color(color), dtype="f") - region) * (
            m[t - y : b - y, l - x : r - x, None] / 255
        )

        if self._recorder:
            self._recorder.capture()

    def inset(self, other, origin, box=None, size=None, *, feather=0, opacity=1):
        if not isinstance(other, ColorCanvas):
            raise TypeError("Expected ColorCanvas")
        x, y = point(origin)
        if not 0 <= opacity <= 1 or not math.isfinite(feather) or feather < 0:
            raise ValueError(
                "Expected opacity in [0, 1] and nonnegative finite feather"
            )
        self.flush()
        other.flush()
        src = other._rgb
        if box is not None:
            l, t, r, b = crop(box, src.shape[1], src.shape[0])
            src = src[t:b, l:r]
        if size is not None:
            size = dimensions(size)
            src = np.asarray(
                Image.fromarray(np.clip(src, 0, 255).astype("uint8")).resize(
                    size, Image.Resampling.LANCZOS
                )
            )
        h, w = src.shape[:2]
        if min(x, y) < 0 or y + h > self._rgb.shape[0] or x + w > self._rgb.shape[1]:
            raise ValueError("Inset outside page")
        dest = self._rgb[y : y + h, x : x + w]
        if feather:
            xx = np.arange(w)
            yy = np.arange(h)[:, None]
            f = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
            opacity = np.minimum(f / feather, 1)[:, :, None] * opacity
        dest += (src - dest) * opacity

        if self._recorder:
            self._recorder.capture()

    def image(self, grain=5, box=None, size=None):
        if not math.isfinite(grain):
            raise ValueError("Expected finite grain")
        self.flush()
        rgb = self._rgb
        tooth = self._tooth
        if box is not None:
            l, t, r, b = crop(box, tooth.shape[1], tooth.shape[0])
            rgb = rgb[t:b, l:r]
            tooth = tooth[t:b, l:r]
        out = Image.fromarray(
            np.clip(rgb + tooth[:, :, None] * grain, 0, 255).astype("uint8")
        )
        if size is not None:
            return out.resize(dimensions(size), Image.Resampling.LANCZOS)
        return out

    def save(self, path, **options):
        self.image(**options).save(path)

    def watercolor(self, **options):
        """Apply a wet wash in place. See water.watercolor."""
        from .water import watercolor

        watercolor(self, **options)

    def timelapse(self, path, **kwargs):
        from .timelapse import record

        return record(self, path, **kwargs)
