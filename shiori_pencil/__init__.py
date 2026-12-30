"""Order-preserving, reactive graphite rendering."""

import math
from collections import Counter
from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from joblib import Memory
from numba import njit
from PIL import Image
from reaktiv import Computed, Signal

from ._validation import crop
from .artists import ARTISTS as ARTISTS
from .artists import artist_harness as artist_harness
from .color import ColorCanvas as ColorCanvas
from .harness import Harness as Harness
from .painting import Painting as Painting
from .sketch import sketch as sketch
from .timelapse import Timelapse as Timelapse


@dataclass(frozen=True)
class Stroke:
    path: str
    density: float = 0.25
    width: float = 1.0
    jitter: float = 0.65

    def __post_init__(self):
        if (
            not self.width > 0
            or self.jitter < 0
            or not np.isfinite([self.width, self.jitter, self.density]).all()
        ):
            raise ValueError("Invalid brush parameters")
        if not isinstance(self.path, str):
            raise TypeError("Expected a path string like '10 20 30 40'")
        for line in self.path.split("|"):
            values = np.array(line.split(), dtype=float)
            if len(values) < 4 or len(values) % 2 or not np.isfinite(values).all():
                raise ValueError("Each line needs at least two finite (x, y) pairs")
            # Sampling is proportional to length. Fail before allocating unbounded
            # interpolation arrays for malformed paths such as 0 0 1e100 0.
            q = values.reshape(-1, 2)
            if math.fsum(math.dist(a, b) for a, b in pairwise(q)) > 1e6:
                raise ValueError("Path too long. Split it into shorter strokes.")


def erase(path, radius):
    return Stroke(path, -0.71, radius, 0.4)


@njit(cache=True)
def _paint(ink, trans, paper, xy, scale, d, w, noise, phase):
    n = len(ink)
    for i in range(len(xy)):
        v = i / (len(xy) - 1)
        pr = (
            (0.13 + 0.87 * math.sin(v * 3.14) ** 0.55)
            * (0.84 + 0.21 * math.sin(phase + v * 9) + noise[i, 0] * 0.2)
            if d > 0
            else 1.0
        )
        radius = max(1.5, w * scale * (0.47 + 0.6 * pr))
        x, y = xy[i, 0] * scale, xy[i, 1] * scale
        strength = d * pr * (0.52 + 0.8 * noise[i, 1]) / max(1.0, w)
        for row in range(max(0, int(y - radius)), min(n, int(y + radius) + 1)):
            for col in range(max(0, int(x - radius)), min(n, int(x + radius) + 1)):
                mask = 1 - ((x - col) ** 2 + (y - row) ** 2) / radius**2
                if mask <= 0:
                    continue
                if d > 0:
                    ink[row, col] += mask * paper[row, col] * strength
                else:
                    k = max(0.0, 1 + mask * d / w)
                    ink[row, col] *= k
                    trans[row, col] *= k


def _layer(strokes, scale, seed, paper, revision):
    ink = np.zeros_like(paper)
    trans = np.ones_like(paper)
    for index, stroke in enumerate(strokes):
        rng = np.random.default_rng([seed, index])
        for line in stroke.path.split("|"):
            q = np.array(line.split(), dtype=float).reshape(-1, 2)
            q = np.vstack([q[0], q, q[-1]])
            parts = []
            for b, c, e, f in zip(q, q[1:], q[2:], q[3:]):
                t = np.linspace(
                    0, 1, max(2, int(np.linalg.norm(e - c) * 2.4)), endpoint=False
                )[:, None]
                parts.append(
                    c
                    + 0.5
                    * t
                    * (
                        e
                        - b
                        + t * (2 * b - 5 * c + 4 * e - f + t * (3 * (c - e) + f - b))
                    )
                )
            xy = np.concatenate(parts)
            u = np.linspace(0, 1, len(xy))
            for k in (0, 1):
                for step, amp in [(32, 1), (8, 0.44), (2, 0.16)]:
                    m = 2 + int(len(u) / step / 2.4)
                    xy[:, k] += np.interp(
                        u, np.linspace(0, 1, m), rng.normal(0, stroke.jitter * amp, m)
                    )
            _paint(
                ink,
                trans,
                paper,
                xy,
                scale,
                float(stroke.density),
                float(stroke.width),
                rng.random((len(u), 2)),
                rng.random() * 6,
            )
    return ink, trans


def _computed(fn):
    return Computed(fn, equal=lambda x, y: x is y)


class Canvas:
    """Set named layers in back-to-front order. Render lazily."""

    def __init__(self, size=500, scale=3, seed=83, cache=None):
        if any(type(i) != int or i < 1 for i in (size, scale)):
            raise ValueError("Invalid size or scale")
        self._scale = scale
        if seed is None:
            seed = np.random.SeedSequence().entropy
        self._seed = seed
        self._grain = (
            np.random.default_rng(seed).standard_normal((size * scale,) * 2).astype("f")
        )
        self._paper = np.clip(0.86 + self._grain * 0.37, 0.04, 1.6)
        self._inputs = {}
        self._layers = Signal(())
        self.counts = Counter()
        self._draw = Memory(cache, verbose=0).cache(_layer) if cache else _layer
        self._output = _computed(self._compose)

    def set(self, name, *strokes):
        if not all(isinstance(s, Stroke) for s in strokes):
            raise TypeError("Expected Stroke")
        if name in self._inputs:
            self._inputs[name].set(strokes)
        else:
            source = Signal(strokes, equal=lambda x, y: x == y)
            self._inputs[name] = source
            node = _computed(lambda: self._render(name, source()))
            self._layers.set((*self._layers(), node))
        return self

    def _render(self, name, strokes):
        self.counts[name] += 1
        return self._draw(strokes, self._scale, self._seed, self._paper, "0.1.0")

    def _compose(self):
        a = np.zeros_like(self._paper)
        for layer in self._layers():
            ink, trans = layer()
            a *= trans
            a += ink
        return Image.fromarray(
            np.clip(250 + self._grain * 3 - 211 * (1 - np.exp(-a)), 0, 255).astype(
                "uint8"
            )
        )

    def image(self, box=None, width=None):
        im = self._output()
        if box is not None:
            im = im.crop(crop(box, im.width, im.height))
        if width is not None:
            if type(width) != int or width < 1:
                raise ValueError("Expected a positive integer width")
            return im.resize(
                (width, max(1, round(width * im.height / im.width))),
                Image.Resampling.LANCZOS,
            )
        return im.copy()

    def frames(self, width=320):
        """Replay current strokes in order without changing the live canvas."""
        c = Canvas(len(self._paper) // self._scale, self._scale, self._seed)
        yield c.image(width=width)
        for name, source in self._inputs.items():
            strokes = source()
            for i in range(len(strokes)):
                c.set(name, *strokes[: i + 1])
                yield c.image(width=width)
