"""Two-pigment wet media on a 512-square simulation grid."""

import ctypes
import numpy as np
from PIL import Image
from .build_rust import target


def diffuse(data):
    src = np.require(data, dtype=np.uint8, requirements=["C", "A"])
    if src.shape != (512, 512, 4):
        raise ValueError("Expected 512 × 512 × 4")
    try:
        run = ctypes.CDLL(str(target)).bleed_v1
    except (AttributeError, OSError) as exc:
        raise RuntimeError("Rebuild Shiori Pencil Rust backend v0.4 or later") from exc
    run.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    run.restype = None
    out = np.empty((3, 512, 512, 2), np.uint8)
    run(src.ctypes.data, out.ctypes.data)
    return out


def _resize(a, w, h):
    return np.asarray(Image.fromarray(a).resize((w, h), Image.Resampling.BICUBIC))


def watercolor(canvas, seed=53, strength=0.8, texture=0.28, detail=0.5, stage=2):
    """Separate cool/warm optical densities and resuspend the ink on wet paper."""
    if not all(0 <= x <= 1 for x in (strength, texture, detail)) or stage not in (
        0,
        1,
        2,
    ):
        raise ValueError("Invalid wash parameters")
    if strength == 0:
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
        out = diffuse(np.clip(inp, 0, 255).astype("u1"))[stage].astype("f")
        return np.pad(out[1:-1, 1:-1], ((1, 1), (1, 1), (0, 0)), mode="edge")

    rb = pair(0, 2)
    green = pair(1, 1)[:, :, 0]
    for i, den in enumerate([rb[:, :, 0], green, rb[:, :, 1]]):
        tint = 259 * np.exp(-den / 68) - 4
        orig = rgb[:, :, i]
        tint = _resize(tint, w, h) + detail * (orig - _resize(small[:, :, i], w, h))
        orig += strength * (tint - orig)
    np.clip(rgb, 0, 255, out=rgb)
