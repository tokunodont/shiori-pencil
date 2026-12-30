"""Two-pigment wet media on a 512-square simulation grid."""

import numpy as np
from PIL import Image

from ._native import native_backend


def diffuse(data, *, backend=None):
    """Simulate the wet wash. Input is water, blue, ochre and tooth, all 0–255."""
    src = np.asarray(data)
    if src.shape != (512, 512, 4):
        raise ValueError("Expected 512 × 512 × 4")
    if src.dtype != np.uint8 and (
        src.dtype.kind not in "iu" or src.min() < 0 or src.max() > 255
    ):
        raise ValueError("Expected integer water and pigment values in [0, 255]")
    src = np.require(src, dtype=np.uint8, requirements=["C", "A"])
    native = native_backend(backend)
    if native is None:
        from ._diffusion import simulate

        return simulate(src)
    out = np.empty((3, 512, 512, 2), np.uint8)
    native.bleed_v1(src.ctypes.data, out.ctypes.data)
    return out


def _resize(a, w, h):
    return np.asarray(Image.fromarray(a).resize((w, h), Image.Resampling.BICUBIC))


def watercolor(canvas, seed=53, strength=0.8, texture=0.28, detail=0.5, stage=2):
    """Separate cool/warm optical densities and resuspend the ink on wet paper."""
    if not all(0 <= x <= 1 for x in (strength, texture, detail)):
        raise ValueError("Invalid wash parameters")
    if type(stage) != int or stage not in (0, 1, 2):
        raise ValueError("Invalid wash parameters")
    if strength == 0:
        if canvas._recorder:
            canvas._recorder.capture()
        return
    canvas.flush()
    rgb = canvas._rgb
    h, w = rgb.shape[:2]
    rng = np.random.default_rng(seed)

    def noise(n):
        return _resize(rng.standard_normal((n, n), dtype=np.float32), 512, 512)

    small = np.stack([_resize(rgb[:, :, i], 512, 512) for i in range(3)], axis=2)
    density = -np.log(np.clip((small + 4) / 259, 0.02, 1)) * 68
    cloud = noise(6) * 0.62 + noise(17) * 0.34 + noise(45) * 0.18 + noise(145) * 0.09
    tooth = np.clip(127 + noise(512) * 38 + noise(108) * 24 + noise(23) * 17, 0, 255)
    water = np.clip(173 + cloud * 75 + noise(31) * 33, 0, 255)
    load = np.clip(1 + texture * cloud, 0.16, 1.75)

    def pair(i, j):
        inp = np.stack(
            (water, density[:, :, i] * load, density[:, :, j] * load, tooth), axis=-1
        )
        samples = np.clip(inp, 0, 255).astype("u1")
        return diffuse(samples, backend=canvas.backend)

    rb = pair(0, 2)
    green = pair(1, 1)

    def apply(index):
        channels = (rb[index, :, :, 0], green[index, :, :, 0], rb[index, :, :, 1])
        for i, pigment in enumerate(channels):
            den = np.pad(pigment[1:-1, 1:-1].astype("f"), 1, mode="edge")
            tint = 259 * np.exp(-den / 68) - 4
            orig = rgb[:, :, i]
            tint = _resize(tint, w, h) + detail * (orig - _resize(small[:, :, i], w, h))
            orig += strength * (tint - orig)
        np.clip(rgb, 0, 255, out=rgb)

    # The solver already returned all stages. Do not simulate twice for video.
    if canvas._recorder and stage == 2:
        original = rgb.copy()
        try:
            apply(1)
            canvas._recorder.capture()
        finally:
            rgb[:] = original
    apply(stage)
    if canvas._recorder:
        canvas._recorder.capture()
