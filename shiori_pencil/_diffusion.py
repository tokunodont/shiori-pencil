"""Fixed-point two-pigment wash, matching water.rs on the CPU."""

import numpy as np
from numba import njit


@njit(inline="always")
def _divide(value, divisor):
    # Signed division in Rust truncates toward zero, not toward -infinity.
    return value // divisor if value >= 0 else -((-value) // divisor)


@njit(cache=True)
def simulate(data):
    """Return pigment snapshots after 0, 40 and 160 diffusion steps."""
    side = 512
    cells = side * side
    paper = data.reshape(cells, 4)
    # Each cell has water, two mobile pigments and two bound pigments.
    src = np.zeros((cells, 5), np.int32)
    dst = np.zeros_like(src)
    frames = np.empty((3, cells, 2), np.uint8)
    for i in range(cells):
        for j in range(3):
            src[i, j] = paper[i, j] * 256
        frames[0, i, 0] = paper[i, 1]
        frames[0, i, 1] = paper[i, 2]

    for step in range(1, 161):
        # Leave the alternating buffers' boundary cells untouched, as in Rust.
        for y in range(1, side - 1):
            for i in range(y * side + 1, (y + 1) * side - 1):
                water = src[i, 0]
                tooth = int(paper[i, 3])
                blue = src[i, 1]
                gold = src[i, 2]
                if (
                    water == 0
                    and (
                        src[i - 1, 0]
                        + src[i + 1, 0]
                        + src[i - side, 0]
                        + src[i + side, 0]
                    )
                    == 0
                ):
                    dst[i, 0] = 0
                    dst[i, 1] = 0
                    dst[i, 2] = 0
                    dst[i, 3] = src[i, 3] + blue
                    dst[i, 4] = src[i, 4] + gold
                    continue
                dw = 0
                for j in (i - 1, i + 1, i - side, i + side):
                    delta = src[j, 0] - water
                    conduct = 48 + (tooth + paper[j, 3]) // 4
                    dw += _divide(delta * conduct, 1024)
                    wet = min(water, src[j, 0])
                    mix = (wet // 256) * conduct // 256
                    upstream = j if delta > 0 else i
                    flow = _divide(delta, 1024)
                    blue += _divide((src[j, 1] - src[i, 1]) * mix, 1024)
                    blue += _divide(flow * src[upstream, 1], 1024)
                    gold += _divide((src[j, 2] - src[i, 2]) * mix, 1024)
                    gold += _divide(flow * src[upstream, 2], 1024)
                remaining = water + dw - 100 - tooth
                rate = 256 if remaining < 3500 else 2 + (255 - tooth) // 58
                p = _divide(blue * rate, 256)
                q = _divide(gold * rate, 256)
                dst[i, 0] = max(0, remaining)
                dst[i, 1] = blue - p
                dst[i, 2] = gold - q
                dst[i, 3] = src[i, 3] + p
                dst[i, 4] = src[i, 4] + q

        src, dst = dst, src
        if step == 40 or step == 160:
            frame = 1 if step == 40 else 2
            for i in range(cells):
                for j in (1, 2):
                    density = _divide(src[i, j] + src[i, j + 2], 256)
                    frames[frame, i, j - 1] = min(255, density)

    return frames.reshape(3, side, side, 2)
