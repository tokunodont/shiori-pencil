"""Whole-page studies, non-destructive revisions and wet/dry passes."""

import math
from itertools import pairwise

import numpy as np

from ._validation import crop
from .color import ColorCanvas


class Painting(ColorCanvas):
    def __init__(self, width, height, paper="fffaf0", seed=83, **kw):
        super().__init__(width, height, paper, seed, **kw)
        self.paper = self._color(paper)
        self.stage = "paper"
        self.checkpoints = {}
        self.wet = False

    def _show(self):
        if self._recorder:
            self._recorder.capture()

    def checkpoint(self, label):
        self.flush()
        self.checkpoints[label] = (self._rgb.copy(), self.marks, self.wet, self.stage)

    def restore(self, label):
        rgb, n, wet, stage = self.checkpoints[label]
        self.flush()
        self._rgb[:] = rgb
        self.marks = n
        self.wet = wet
        self.stage = stage
        if self._recorder:
            self._recorder._last = n
        self._show()

    def thumbnail(self, width=240):
        h, w = self._tooth.shape
        return self.image(size=(width, max(1, round(width * h / w))))

    def value_study(self, levels=3):
        if type(levels) != int or levels < 2:
            raise ValueError("Need at least two levels")
        gray = self.image(grain=0).convert("L")
        return gray.point(
            [
                round(round(i * (levels - 1) / 255) * 255 / (levels - 1))
                for i in range(256)
            ]
        )

    def construction(self, *lines):
        self.stage = "construction"
        self.rough_sketch(*lines, pressure=0.18, width=1.6)
        self.stage = "construction"

    def rough_sketch(self, *lines, pressure=0.42, width=2.4):
        self.stage = "rough"
        for points in lines:
            for a, b in pairwise(points):
                self.line(*a, *b, "344252", width, pressure)

    def _dab(self, x, y, r, strength, target):
        if not all(map(math.isfinite, (x, y, r))) or r <= 0 or not 0 <= strength <= 1:
            raise ValueError("Invalid brush")
        self.flush()
        h, w = self._tooth.shape
        l, t = max(0, int(x - r)), max(0, int(y - r))
        b, u = min(h, int(y + r) + 1), min(w, int(x + r) + 1)
        if l >= u or t >= b:
            return
        yy, xx = np.ogrid[t:b, l:u]
        f = strength * np.clip((1 - ((xx - x) ** 2 + (yy - y) ** 2) / r**2) * 3, 0, 1)
        region = self._rgb[t:b, l:u]
        region += (target - region) * f[:, :, None]
        self._show()

    def erase(self, x, y, radius, strength=0.93):
        self._dab(x, y, radius, strength, self.paper)
        self.stage = "revision"

    def lift(self, x, y, radius, strength=0.35):
        self._dab(x, y, radius, strength, self.paper)
        self.stage = "lift"

    def underpainting(self, color, amount=0.15):
        self._tint(color, amount, None)
        self.stage = "underpainting"

    def _tint(self, color, amount, box):
        if not 0 <= amount <= 1:
            raise ValueError("Invalid tint")
        self.flush()
        a = self._rgb
        if box is not None:
            l, t, r, b = crop(box, a.shape[1], a.shape[0])
            a = a[t:b, l:r]
        a *= 1 - amount * (1 - np.array(self._color(color), dtype="f") / 255)
        self._show()

    def wet_on_wet(self, **kw):
        self.watercolor(**kw)
        self.stage = "wet"
        self.wet = True

    def dry(self):
        self.flush()
        self.wet = False
        self.stage = "dry"

    def glaze(self, color, amount=0.15, box=None):
        if self.wet:
            raise RuntimeError("Dry the wash before glazing")
        self._tint(color, amount, box)
        self.stage = "glaze"

    def details(self, *paths, color="212733", width=1.5, pressure=0.9):
        self.stage = "details"
        for points in paths:
            for a, b in pairwise(points):
                self.line(*a, *b, color, width, pressure)

    def final_review(self, width=500):
        self.stage = "review"
        preview = self.thumbnail(width)
        return preview, self.value_study().resize(preview.size)
