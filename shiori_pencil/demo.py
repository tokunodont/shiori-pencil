"""Crossing — a small two-colour print drawn entirely with ColorCanvas.line."""

import itertools
from math import cos, pi, sin
from random import Random

from .color import ColorCanvas


def crossing(*, seed=83, accent="e54721", movie=None):
    """Change the sail colour or the random seed to make a different print."""
    paper = "f8f3e5"
    ink, blue, grey = "132b40", "185989", "6589a2"
    page = ColorCanvas(1600, 660, paper, seed)
    if movie is not None:
        movie.follow(page, every=240)
    rng = Random(seed)
    u, pick = rng.uniform, rng.choice

    def stroke(points, colour=ink, width=1.4, pressure=0.67, drift=1.2):
        # Small changes in angle and pressure keep long marks from looking ruled.
        x, y = points[0]
        for a, b in points[1:]:
            dx, dy = a - x, b - y
            n = 1 + int((abs(dx) + abs(dy)) / 22)
            for i in range(n):
                r = drift * sin(pi * (i + 1) / n)
                X = a - dx * (n - i - 1) / n + u(-r, r)
                Y = b - dy * (n - i - 1) / n + u(-r, r)
                page.line(
                    x, y, X, Y, colour, width * u(0.65, 1.35), pressure * u(0.5, 1)
                )
                x, y = X, Y

    def edge(points, x):
        for (a, b), (c, d) in itertools.pairwise(points):
            if a <= x <= c:
                return b + (d - b) * (x - a) / (c - a)
        return points[-1][1]

    # A distant island seen through the haze. Preserve the bare paper above it.
    horizon = [
        (920, 429),
        (1100, 409),
        (1150, 416),
        (1290, 396),
        (1350, 403),
        (1530, 352),
        (1600, 372),
    ]
    for _ in range(1100):
        x = u(920, 1600)
        top = edge(horizon, x)
        stroke([(x, top + u(-2, 6)), (x - u(0, 40), u(top, 436))], grey, u(1, 4), 0.18)
    stroke(horizon, blue, 1, 0.4, 3)
    for _ in range(18):
        x = u(30, 1520)
        y = u(426, 438)
        stroke([(x - u(8, 130), y), (x + u(35, 280), y - 2)], grey, u(1, 3), 0.64)

    # Ripples grow longer towards us. Leave a strip of light below the sails.
    for _ in range(3100):
        x, depth = u(-120, 1610), rng.random() ** 1.65
        y = 436 + depth * 242
        if abs(x - 1040 + depth * 200) < u(0, 160) and rng.random() < 0.74:
            continue
        length = u(3, 65) * (0.25 + depth * 3)
        stroke(
            [
                (x, y),
                (x + length * 0.6, y + u(-3, 3)),
                (x + length, y - depth * u(0, 20)),
            ],
            pick([blue, blue, grey, ink, paper]),
            u(1, 3 + 6 * depth),
            u(0.25, 0.86),
        )

    # The near headland. Two directions of hatching separate the rock faces.
    cliff = [
        (-10, 204),
        (69, 237),
        (84, 263),
        (165, 289),
        (202, 317),
        (284, 319),
        (315, 357),
        (394, 390),
        (407, 415),
        (563, 444),
    ]
    for _ in range(1700):
        x = u(-10, 557)
        y = edge(cliff, x) + u(-6, 12)
        length = u(0.03, 1) * (447 - y)
        shade = sin(x / 31) + cos(x / 16)
        stroke(
            [
                (x, y),
                (x - length * 0.31, y + length * 0.6),
                (x - length * 0.7, y + length),
            ],
            ink if shade < 0.68 else pick([blue, grey]),
            u(1, 6),
            u(0.2, 0.93),
            3,
        )
    for _ in range(220):
        x = u(0, 388)
        y = u(edge(cliff, x) + 18, 444)
        stroke([(x, y), (x + u(5, 67), y - u(5, 28))], pick([paper, ink]), 1, 0.7)
    for _ in range(6):
        stroke(cliff, ink, u(1, 4), 0.7, 6)
    for _ in range(90):
        x, y = u(-40, 510), u(438, 462)
        stroke([(x, y), (x + u(10, 133), y - 2)], ink, u(1, 7), 0.8)
    # A beacon and a sliver of red on its roof.
    for i in range(28):
        stroke([(236 + i, 224), (227 + 1.55 * i, 320)], ink if i < 10 else paper, 2.6)
    stroke([(227, 326), (236, 221), (264, 221), (272, 318)], ink, 2.5)
    stroke([(241, 222), (241, 203), (259, 203), (259, 221)], ink, 4)
    stroke([(231, 222), (269, 221)], ink, 5)
    stroke([(236, 202), (249, 194), (263, 203), (236, 202)], accent, 5, 1)
    stroke([(249, 190), (249, 176)])
    stroke([(253, 256), (253, 265)], ink, 5, 1)
    for x, y, size in [(616, 183, 1), (546, 222, 0.57), (700, 170, 0.46)]:
        stroke(
            [
                (x - 50 * size, y - 10 * size),
                (x - 22 * size, y - 11 * size),
                (x, y),
                (x + 12 * size, y - 17 * size),
                (x + 41 * size, y - 31 * size),
            ],
            ink,
            4 * size,
            0.95,
        )

    # Carry the sail's colour into the broken reflection.
    for _ in range(240):
        t = rng.random() ** 1.6
        x, y = 1016 - t * 118 + u(-50, 14 + t * 60), 495 + t * 180
        stroke(
            [(x, y), (x + u(5, 53), y - u(0, 7))],
            pick([accent, accent, paper, blue]),
            u(1, 6),
            u(0.3, 0.8),
        )

    # Mainsail, stays and jib. Fan the lines out from a narrow head.
    for i in range(290):
        t = i / 289
        x = 839 + t * 212
        stroke(
            [
                (1068 + t * 7, 68 + u(-3, 7)),
                (x * 0.525 + 504 - 4 * sin(pi * t), 244),
                (x, 397 + t * 40 + u(-2, 2)),
            ],
            accent if i % 11 else paper,
            u(1, 3),
            u(0.42, 0.95),
            2.1,
        )
    stroke([(837, 399), (1059, 440)], ink, 4, 1)
    stroke([(1049, 475), (1076, 45)], ink, 3.5, 1)
    stroke([(1077, 52), (920, 462)], ink, 1.1, 0.7)
    stroke([(1075, 56), (1244, 465)], ink, 1.3, 0.94)
    for i in range(186):
        t = i / 185
        stroke(
            [
                (1088, 118 + u(-2, 5)),
                (1077 + 70 * t, 306),
                (1069 + 145 * t, 447 - 15 * t),
            ],
            grey if i < 27 or i % 16 == 0 else paper,
            2.4,
            0.87,
        )
    stroke([(1089, 115), (1068, 449), (1215, 433), (1089, 115)], ink, 1.8)
    for t in (0.35, 0.62, 0.84):
        stroke(
            [(1074 - 215 * t, 68 + 328 * t), (1074 - 22 * t, 68 + 366 * t)],
            ink,
            1,
            0.45,
        )
    for i in range(32):
        stroke(
            [
                (865 + 1.8 * i, 464 + i),
                (1051, 469 + i),
                (1263 - 2.4 * i, 452 + i * 1.3),
            ],
            ink,
            u(1, 4),
            0.96,
        )
    stroke([(889, 475), (1050, 481), (1230, 466)], paper, 2, 1)
    stroke([(960, 465), (984, 442), (1073, 449), (1092, 470)], ink, 6, 1)
    stroke([(984, 451), (1067, 456)], ink, 6, 1)
    stroke([(933, 462), (922, 443), (931, 436), (950, 452)], ink, 10, 1)
    stroke([(935, 457), (930, 440), (927, 459)], ink, 8, 1)
    stroke([(947, 451), (965, 452)], ink, 3, 1)
    stroke([(929, 433), (931, 426)], ink, 12, 1)
    for _ in range(74):
        x, y = u(670, 1260), u(491, 518)
        stroke(
            [(x, y), (x + u(12, 140), y - u(0, 10))],
            pick([paper, paper, ink, blue]),
            u(1, 6),
            0.94,
        )
    return page
