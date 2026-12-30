"""Paint the Peruse example, one fresh process per workflow."""

import argparse
import json
import random
import re
import subprocess
import sys
from contextlib import nullcontext
from itertools import pairwise
from math import ceil, cos, hypot, pi, sin, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory

from shiori_pencil import ARTISTS, Harness, Painting, Timelapse

if __package__:
    from .atelier import build
    from .studies import draw_studies
else:
    from atelier import build
    from studies import draw_studies

rng = random.Random(481)
U = rng.uniform
pick = rng.choice
S = 2


def pts(p):
    if not isinstance(p, str):
        return p
    a = list(map(float, p.split()))
    return list(zip(a[::2], a[1::2]))


def curve(p, closed=False):
    p = pts(p)
    p = ([p[-1]] + p + p[:2]) if closed else ([p[0]] + p + [p[-1]])
    out = []
    for (a, b), (x, y), (u, v), (e, f) in zip(p, p[1:], p[2:], p[3:]):
        steps = max(3, ceil(hypot(u - x, v - y) / 3))
        for i in range(steps):
            t = i / steps
            out.append(
                (
                    x
                    + 0.5
                    * t
                    * (
                        u
                        - a
                        + t * (2 * a - 5 * x + 4 * u - e + t * (3 * (x - u) + e - a))
                    ),
                    y
                    + 0.5
                    * t
                    * (
                        v
                        - b
                        + t * (2 * b - 5 * y + 4 * v - f + t * (3 * (y - v) + f - b))
                    ),
                )
            )
    return out + [p[-2]]


def pen(p, c, w=1, a=1, j=0.27):
    q = curve(p)
    l = len(q) - 1
    last = q[0]
    phase = U(0, 7)
    for i, (x, y) in enumerate(q[1:]):
        r = sin(pi * (i + 0.5) / l) ** 0.52
        cur = (
            x + j * (sin(0.27 * i + phase) + U(-0.46, 0.46)),
            y + j * (cos(0.33 * i + phase) + U(-0.46, 0.46)),
        )
        seg(*last, *cur, c, w * (0.17 + 0.83 * r) * U(0.86, 1.15), a * U(0.65, 1))
        last = cur


def wash(p, c, a=1, edge=None, sharp=False):
    q = pts(p) if sharp else curve(p, True)
    rows = {}
    for (x, y), (u, v) in zip(q, q[1:] + q[:1]):
        if y > v:
            x, y, u, v = u, v, x, y
        for r in range(ceil(y * S), ceil(v * S)):
            rows.setdefault(r, []).append(x + (r / S - y) * (u - x) / (v - y))
    for r, xx in rows.items():
        xx.sort()
        for x, y in zip(xx[::2], xx[1::2]):
            seg(
                x + U(-0.25, 0.25),
                r / S,
                y + U(-0.25, 0.25),
                r / S,
                c,
                0.55,
                a * U(0.94, 1),
            )
    if edge and sharp:
        for f, g in zip(q, q[1:] + q[:1]):
            seg(*f, *g, edge, 1.55)
    elif edge:
        pen(pts(p) + pts(p)[:1], edge, 1.6)


def oval(x, y, w, h, c, a=1):
    wash(
        [(x + w * cos(i * pi / 18), y + h * sin(i * pi / 18)) for i in range(36)], c, a
    )


def rect(x, y, w, h, c, a=1):
    for j in range(int(y * S), int((y + h) * S)):
        seg(x, j / S, x + w, j / S, c, 0.5, a)


def pace(n, box=None, hold=0):
    if film:
        if hold:
            movie.capture(hold)
        if movie._canvas is not im or box != movie.box:
            movie.follow(im, every=n, box=box)
        else:
            movie.every = n


def show(name):
    im.thumbnail(640).save(name + ".png")
    if film:
        movie.capture(9)


def P(x, y):
    return (1024 + (x - 701) * 1.5, 1806 + (y - 933) * 1.5)


inside = False


def seg(x, y, X, Y, c, w=1, a=1):
    if mask_wall and 43 < y < 933 and 483 < x < 797 and 483 < X < 797:
        return
    if inside:
        x, y = P(x, y)
        X, Y = P(X, Y)
        if max(x, X) < 1024 or min(x, X) > 1536 or min(y, Y) > 1806:
            return
        im.line(
            max(1024, min(1536, x)),
            min(y, 1806),
            max(1024, min(1536, X)),
            min(Y, 1806),
            c,
            max(1, w * 1.5),
            a,
        )
    else:
        im.line(x * 2, y * 2, X * 2, Y * 2, c, w * 2, a)


def sketch(path, local=True):
    q = pts(path)
    for j in range(2):
        fine = []
        for (x, y), (u, v) in pairwise(q):
            n = max(1, int(hypot(u - x, v - y) / 14))
            for k in range(n):
                a = x + (u - x) * k / n + U(-1, 1)
                b = y + (v - y) * k / n + U(-1, 1)
                fine.append(P(a, b) if local else (a * 2, b * 2))
        fine.append(P(*q[-1]) if local else (2 * q[-1][0], 2 * q[-1][1]))
        im.rough_sketch(fine, pressure=0.57, width=2.7)


def ring(x, y, r):
    sketch([(x + r * cos(j * pi / 18), y + r * sin(j * pi / 18)) for j in range(37)])


harness = Harness(None)
mask_wall = False
skybox = (768, 238, 1792, 1262)
bookbox = (768, 856, 1792, 1880)
navy = "152f45"
red = "ee5022"
head = "685 410 766 437 814 509 807 587 775 646 688 662"
coat = "694 572 756 608 800 654 784 734 761 809 785 946 680 944"
book = (
    "731 730 831 711 875 726 910 705 998 680 1019 826 932 854 904 874 868 862 752 892"
)
tower = "920 465 936 341 959 341 975 469"
hand = "999 932 957 870 948 831 936 811 917 776 918 767 926 769 949 793 958 779 970 780 978 773 989 777 1004 776 1026 807 1045 870 1046 932"


@harness.step("construction", after=[])
def construction(canvas):
    rng.seed("Peruse:" + "construction")
    pace(1)
    im.construction(
        [(1280, 20), (1280, 2360)],
        [(40, 1866), (2520, 1866)],
        [(960, 76), (1600, 76), (1600, 1874), (960, 1874), (960, 76)],
        [(0, 730), (1070, 0)],
        [(1030, 1866), (0, 2310)],
        [(1540, 1866), (0, 2526)],
    )


@harness.step("rough", after=["construction"])
def rough(canvas):
    rng.seed("Peruse:" + "rough")
    pace(32)
    for p in [
        "483 43 797 43 797 933 483 933 483 43",
        "512 72 768 72 768 903 512 903 512 72",
        "0 0 516 0 0 354",
        "0 382 558 0 599 0 0 410",
        "0 933 1280 933",
        "504 933 0 1148",
        "776 933 0 1265",
        "568 1063 706 1063",
    ]:
        sketch(p, False)
    pace(7, (771, 252, 1795, 1276), 5)
    ring(831, 300, 60)
    sketch("701 478 1042 478")
    sketch("702 439 781 385 865 437 963 393 1040 438")
    sketch("860 493 907 459 961 456 1041 414")
    sketch("920 465 936 341 959 341 975 469 920 465")
    sketch("928 335 937 313 948 296 962 314 968 336 928 335")
    pace(6, (768, 856, 1792, 1880), 4)
    for p in [
        "701 410 766 437 814 509 807 587 775 646 706 662",
        "702 651 760 658 800 704 764 791 785 928",
        "731 730 831 711 875 726 910 705 998 680 1019 826 932 854 904 874 868 862 752 892 731 730",
        "875 726 904 874",
        "999 932 948 831 917 776 924 767 950 796 974 772 1007 784 1041 864",
        "699 418 752 441 783 525",
    ]:
        sketch(p)
    ring(797, 557, 62)
    show("rough")
    im.image(box=(1024, 405, 1536, 1806), size=(320, 876)).save("proof.png")


@harness.step("revision", after=["rough"])
def revision(canvas):
    rng.seed("Peruse:" + "revision")
    pace(5, bookbox)
    im.erase(*P(796, 556), 125, 0.98)
    ring(780, 556, 48)
    sketch("784 470 809 504 812 530")
    sketch("797 604 779 647")
    pace(5, skybox)
    im.erase(*P(831, 300), 126, 0.99)
    ring(814, 214, 47)
    pace(120)
    im.checkpoint("drawing")


@harness.step("values", after=["revision"])
def values(canvas):
    global inside
    rng.seed("Peruse:" + "values")
    # Three value block-in
    wash("0 0 516 0 0 354", "555759", 0.83, sharp=True)
    rect(0, 933, 1280, 347, "868481", 0.69)
    wash("504 933 776 933 0 1265 0 1148", "faf9f2", 0.98, sharp=True)
    rect(512, 72, 256, 831, "9b9b97", 0.68)
    inside = True
    rect(701, 478, 341, 455, "424448")
    oval(814, 214, 47, 47, "fffdf3")
    wash(tower, "ffffff", sharp=True)
    wash(book, "ffffff", sharp=True)
    wash(coat, "888888")
    wash(head, "252525")
    oval(783, 559, 45, 56, "adadad")
    wash(hand, "aaaaaa")
    im.value_study().resize((500, 500)).save("values.png")
    show("study")
    im.restore("drawing")
    del im.checkpoints["drawing"]


@harness.step("underpaint", after=["values"])
def underpaint(canvas):
    global inside
    rng.seed("Peruse:" + "underpaint")
    im.underpainting("ecdbb1", 0.14)
    inside = False
    rect(0, 0, 1280, 933, "d7dcd8", 0.78)
    rect(0, 933, 1280, 350, "adb6af", 0.84)
    wash("504 933 776 933 0 1265 0 1148", "fff9dd", 0.98, sharp=True)
    wash("0 0 516 0 0 354", "214062", 0.66, sharp=True)
    rect(512, 72, 256, 831, "93b3c2")
    pace(45, skybox)
    inside = True
    # Reserve the disc while laying in the sky
    for j in range(-350, 956):
        y = j / 2
        f = min(1, max(0, (y + 230) / 650))
        color = (int(12 + 187 * f**2), int(83 + 132 * f), int(157 + 64 * f))
        radius = sqrt(max(0, 47**2 - (y - 214) ** 2))
        if radius:
            seg(701, y, 814 - radius, y, color, 0.9)
            seg(814 + radius, y, 1041, y, color, 0.9)
        else:
            seg(701, y, 1041, y, color, 0.9)
    oval(814, 214, 46, 46, "fffbe1")
    rect(701, 478, 341, 455, "1e799a")
    pace(72, bookbox)
    rect(700, 730, 343, 210, "be8450")
    wash(book, "ffedc4", sharp=True)
    wash(coat, "d96033")
    wash(head, "483332")
    oval(783, 559, 47, 58, "e6bc87")
    wash(hand, "f2af70")
    pace(180)
    show("under")


@harness.step("wet", after=["underpaint"])
def wet(canvas):
    rng.seed("Peruse:" + "wet")
    im.wet_on_wet(strength=0.48, texture=0.26, detail=0.61, seed=117)


@harness.step("dry", after=["wet"])
def dry(canvas):
    rng.seed("Peruse:" + "dry")
    im.dry()


@harness.step("glaze", after=["dry"])
def glaze(canvas):
    rng.seed("Peruse:" + "glaze")
    im.glaze("176eb7", 0.19, (1024, 144, 1536, 1123))
    im.glaze("f7ac61", 0.095, (1024, 1510, 1536, 1806))
    show("wet")


@harness.step("horizon", after=["underpaint"])
def horizon(canvas):
    global inside
    rng.seed("Peruse:" + "horizon")
    inside = True
    pace(34, skybox)

    for i in range(170):
        x = U(688, 977)
        y = rng.gauss(284, 6)
        seg(x, y, x + U(8, 74), y - 2, "fff8de", U(0.7, 4), U(0.06, 0.28))
    for j, c in enumerate(["87a8b5", "547d96", "295479"]):
        for x in range(701, 1043):
            y = 415 + 24 * j + 19 * sin(x / 39 + j * 2) + 7 * sin(x / 17 + j) + U(-2, 2)
            seg(x, y, x, 490, c, 1.2)


@harness.step("waves", after=["underpaint"])
def waves(canvas):
    global inside
    rng.seed("Peruse:" + "waves")
    inside = True
    pace(105, (768, 709, 1792, 1733))
    for i in range(4600):
        x = U(701, 1040)
        y = U(479, 787)
        seg(
            x,
            y,
            x + U(1, 32),
            y + U(-1, 1),
            pick(["e1e0b5", "104267", "5da8b0", "113c65"]),
            U(0.4, 2.8),
            U(0.2, 0.7),
        )
    for i in range(480):
        y = U(480, 705)
        x = rng.gauss(804, 8 + (y - 480) * 0.18)
        seg(x, y, x + U(1, 22), y, "fff8be", U(0.6, 2.6), U(0.3, 0.95))


@harness.step("beacon", after=["horizon", "waves"])
def beacon(canvas):
    global inside
    rng.seed("Peruse:" + "beacon")
    inside = True
    navy = "142e42"
    red = "ef471c"

    pace(18, skybox)
    wash("860 493 907 459 961 456 1048 414 1048 496", navy, sharp=True)
    wash("920 465 936 341 959 341 975 469", "fff6d6", sharp=True)
    wash("920 465 936 341 946 341 944 466", "b7ac96", sharp=True)
    wash("927 408 931 377 964 377 968 408", red, sharp=True)
    rect(927, 334, 42, 10, navy)
    rect(935, 312, 26, 22, "ffdfa0")
    for x in [935, 947, 961]:
        seg(x, 311, x, 334, navy, 3)
    wash("928 312 948 296 968 312", red, sharp=True)
    seg(948, 296, 948, 281, navy, 2)
    rect(944, 439, 8, 21, navy)
    for x, y, k in [(756, 126, 1), (828, 103, 0.52), (870, 118, 0.4)]:
        pen(
            [
                (x, y),
                (x + 12 * k, y + 3 * k),
                (x + 23 * k, y + 12 * k),
                (x + 34 * k, y),
                (x + 48 * k, y - 4 * k),
            ],
            navy,
            3 * k,
        )

    im.details([P(920, 465), P(936, 341)], color=navy, width=1.7)


@harness.step("book", after=["underpaint"])
def draw_book(canvas):
    global inside
    rng.seed("Peruse:" + "book")
    inside = True
    pace(29, bookbox)
    for i in range(350):
        x = U(701, 1041)
        y = U(731, 932)
        seg(x, y, x + U(15, 100), y, pick(["733935", "ffcf86"]), U(0.4, 2), 0.38)
    # Book
    wash("731 744 870 739 1003 693 1032 849 907 899 758 917", "142e42", sharp=True)
    wash(
        "729 736 847 727 877 740 914 716 1000 686 1023 836 904 885 754 904",
        "c5955b",
        sharp=True,
    )
    for j in range(5):
        pen(
            [
                (755, 901 - j * 2),
                (872, 872 - j * 2),
                (905, 880 - j * 2),
                (1022, 836 - j * 2),
            ],
            "ffdf9e",
            1.4,
        )
    wash(
        "731 730 831 711 875 726 910 705 998 680 1019 826 932 854 904 874 868 862 752 892",
        "fff2ca",
        sharp=True,
    )
    pen("875 726 887 801 904 874", "956544", 3.5)
    for j in range(18):
        y = 742 + j * 6.6
        x = 756 + j * 1.12
        for start, end in [(x, x + 85), (x + 144, x + 231)]:
            for k in range(9):
                if U(0, 1) < 0.12:
                    continue
                t = start + 9 * k
                v = y - (t - x) * 0.23 + (5 if start > x else 0)
                seg(t, v, t + U(3, 8), v - 1.6, "514739", U(0.7, 1.7), 0.84)
    wash(
        "892 823 902 865 922 887 929 932 914 920 906 933 902 894 891 869",
        "d32e14",
        sharp=True,
    )


@harness.step("reader", after=["book", "waves", "horizon"])
def reader(canvas):
    global inside
    rng.seed("Peruse:" + "reader")
    inside = True
    # shoulder and headphones

    wash("694 572 756 608 800 654 784 734 761 809 785 946 680 944", "b92c12")
    wash("688 608 748 632 792 672 772 694 724 686 686 713", "fa5818")
    wash("685 410 766 437 814 509 807 587 775 646 688 662", "302629")

    pace(165, bookbox)
    for i in range(75):
        t = U(0, 1)
        pen(
            [
                (700, 415 + t * 78),
                (769 + t * 30, 504),
                (748 + 57 * t, 602),
                (696 + 81 * t, 660 - 21 * t),
            ],
            pick(["ad6845", "171c26", "4a3231"]),
            U(0.7, 2.4),
            0.63,
        )

    pace(23, bookbox)
    pen("696 406 749 438 777 490 779 556", "f0bc71", 16)
    for w, h, c in [
        (48, 60, "29232a"),
        (44, 57, "cf9058"),
        (40, 51, "ffe2a4"),
        (36, 47, "ad7042"),
        (34, 45, "ecca8b"),
    ]:
        oval(783, 559, w, h, c)
    pen("778 515 803 521 816 550", "fffacb", 3)
    pen("779 620 740 711 801 820 770 944", navy, 3)
    # tracing a line on the page
    wash(
        "999 932 957 870 948 831 936 811 917 776 918 767 926 769 949 793 958 779 970 780 978 773 989 777 1004 776 1026 807 1045 870 1046 932",
        "e3a069",
        edge="84412a",
    )
    pen("918 773 926 777 948 803 964 819", "ffe3ae", 4)
    for x, y in [(947, 796), (969, 785), (988, 784)]:
        pen([(x, y), (x + 11, y + 10), (x + 15, y + 23)], "964c38", 2)
    wash("947 881 976 859 1048 835 1057 939 979 955", "ec4616", sharp=True)
    for j in range(18):
        x = 953 + 5 * j
        y = 883 - j * 2.3
        seg(x, y, x + 14, y + 31, "852319", 1.5, 0.7)


@harness.step("wall", after=["underpaint"])
def wall(canvas):
    global inside, mask_wall
    rng.seed("Peruse:" + "wall")
    pace(140, None, 12)
    inside = False
    mask_wall = True
    # Panel joints and tie holes
    for x in (-184, 228, 640, 1052):
        for y in (-82, 434):
            rect(x, y, 412, 516, pick(["b3b6b4", "989d99", "f1f2ef"]), 0.13)
            seg(x, y, x, y + 516, "777e7b", 1, 0.46)
            seg(x + 1, y, x + 1, y + 516, "ffffff", 1, 0.79)
            seg(x, y, x + 412, y, "696e6f", 1.2, 0.42)
            seg(x, y + 2, x + 412, y + 2, "ffffff", 1, 0.78)
            for u in (x + 69, x + 343):
                for v in (y + 137, y + 379):
                    if 0 < u < 1280:
                        oval(u, v + 1, 6, 6, "f9f9f4")
                        oval(u, v, 6, 6, "878e90")
                        oval(u + 0.5, v + 1, 5, 4.5, "bcbeb9")

    pace(2900)
    for j in range(31000):
        x = U(0, 1280)
        y = U(0, 933)
        seg(
            x,
            y,
            x + U(-1, 1),
            y + U(0, 3),
            pick(["ffffff", "4b4d4c"]),
            U(0.4, 2),
            U(0.02, 0.21),
        )

    mask_wall = False
    pace(93)
    wash("0 0 516 0 0 354", "1e3954", 0.84, sharp=True)
    wash("0 382 558 0 599 0 0 410", "1e3954", 0.84, sharp=True)

    seg(0, 933, 1280, 933, "263439", 1.2, 0.6)

    wash("483 43 797 43 768 72 512 72", "19282e", sharp=True)
    wash("483 43 512 72 512 903 483 933", "364653", sharp=True)
    wash("483 933 512 903 768 903 797 933", "f8f6df", sharp=True)
    wash("797 43 768 72 768 903 797 933", "768994", sharp=True)
    seg(512, 72, 768, 72, navy, 4)
    seg(513, 72, 513, 902, red, 2)

    show("details")


@harness.step("lift", after=["reader", "beacon", "wall", "glaze"])
def lift(canvas):
    rng.seed("Peruse:" + "lift")
    pace(8, skybox)
    im.lift(*P(814, 214), 74, 0.83)
    for i in range(16):
        im.lift(*P(U(811, 846), U(484, 629)), U(2, 6), 0.7)
    pace(10, bookbox, 6)
    im.lift(*P(786, 539), 17, 0.44)
    im.lift(*P(971, 743), 22, 0.15)


@harness.step("lettering", after=["lift"])
def lettering(canvas):
    global inside
    rng.seed("Peruse:" + "lettering")
    inside = False
    pace(3, None, 8)
    letters = {
        "A": "0 100 20 0 40 100|9 58 31 58",
        "B": "0 0 30 0 40 10 40 40 30 50 0 50 30 50 40 60 40 90 30 100 0 100 0 0",
        "C": "40 12 31 0 9 0 0 10 0 90 9 100 32 100 40 88",
        "D": "0 0 26 0 40 14 40 86 26 100 0 100 0 0",
        "E": "36 0 0 0 0 100 36 100|0 48 30 48",
        "F": "0 100 0 0 40 0|0 48 30 48",
        "G": "40 12 31 0 9 0 0 10 0 90 10 100 40 100 40 55 21 55",
        "H": "0 0 0 100|40 0 40 100|0 50 40 50",
        "I": "20 0 20 100|4 0 36 0|4 100 36 100",
        "J": "0 0 40 0 40 89 30 100 10 100 0 89 0 78",
        "K": "0 0 0 100|40 0 0 51 40 100",
        "L": "0 0 0 100 40 100",
        "M": "0 100 0 0 20 52 40 0 40 100",
        "N": "0 100 0 0 40 100 40 0",
        "O": "10 0 30 0 40 10 40 90 30 100 10 100 0 90 0 10 10 0",
        "P": "0 100 0 0 28 0 39 10 39 39 28 49 0 49",
        "Q": "10 0 30 0 40 10 40 90 30 100 10 100 0 90 0 10 10 0|23 74 43 104",
        "R": "0 100 0 0 28 0 39 10 39 39 28 49 0 49|19 49 42 100",
        "S": "39 16 39 10 29 0 10 0 0 10 0 33 39 68 39 90 29 100 10 100 0 90 0 80",
        "T": "0 0 40 0|20 0 20 100",
        "U": "0 0 0 89 10 100 29 100 39 89 39 0",
        "V": "0 0 20 100 40 0",
        "W": "0 0 8 100 20 48 32 100 40 0",
        "X": "0 0 40 100|0 100 40 0",
        "Y": "0 0 20 50 40 0|20 50 20 100",
        "Z": "0 0 40 0 0 100 40 100",
    }
    rect(573, 1063, 34, 6, "e3491f")
    ink = (
        "ffedc8"
        if order in ("rembrandt", "matisse", "leonardo", "munch", "vermeer")
        else "101e2a"
    )
    rect(611, 1063, 97, 6, ink)
    for i, g in enumerate(title.upper()):
        if g == " ":
            continue
        for path in letters[g].split("|"):
            q = pts(path)
            for (x, y), (u, v) in pairwise(q):
                seg(
                    573 - 12 * (len(title) - 6) + 24 * i + x * 0.38,
                    1081 + y * 0.26,
                    573 - 12 * (len(title) - 6) + 24 * i + u * 0.38,
                    1081 + v * 0.26,
                    ink,
                    5.2,
                )


@harness.step("review", after=["lettering"])
def review(canvas):
    rng.seed("Peruse:" + "review")
    im.final_review(800)[0].save("preview.png")
    im.save(title + ".png", grain=8)
    im.image(grain=8).save(title + ".jpg", quality=94, subsampling=0)
    im.save("Window.png", box=(1024, 144, 1536, 1806), grain=8)


def render_worker(name, caption, *, until=None, record=False):
    """Bind the steps above to one sheet. Each worker paints exactly one order."""
    global im, order, film, movie, title
    order, title, film = name, caption, record
    im = Painting(2560, 2560, "fcfaf2", seed=719)
    artist = order in ARTISTS
    drawing = build(im, order, globals()) if artist else harness
    drawing.canvas = im
    recorder = (
        Timelapse("Peruse.mp4", size=(1080, 1080), fps=24, hold=3, grain=8)
        if film
        else nullcontext()
    )

    with recorder as movie:
        if artist and movie:
            movie.follow(im, every=1500)

        def save_step(step, canvas):
            if artist:
                canvas.thumbnail(480).save(step + ".png")
                if movie:
                    movie.capture(14)

        drawing.run(order, until=until, on_step=save_step)
        if until:
            im.thumbnail(640).save("stop.png")
    Path("steps.json").write_text(json.dumps(drawing.history), encoding="utf-8")


def render_workflow(name, folder, caption, *, until=None, record=False):
    """Do not overwrite earlier images if the worker fails partway through."""
    cmd = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--worker",
        "--order",
        name,
        "--title",
        caption,
    ]
    if record:
        cmd.append("--film")
    if until:
        cmd.extend(["--until", until])
    with TemporaryDirectory(dir=folder) as tmp:
        subprocess.run(cmd, cwd=tmp, check=True)
        for file in sorted(Path(tmp).iterdir(), key=lambda f: f.name == "steps.json"):
            file.replace(folder / file.name)
    return folder / ("stop.png" if until else caption + ".png")


def load_plans():
    source = Path(__file__).with_name("orders.json")
    for name, steps in json.loads(source.read_text(encoding="utf-8")).items():
        if name in ARTISTS:
            raise ValueError(f"orders.json の名前が画家と重複しています ({name})")
        harness.preset(name, steps)
    return {
        **harness.orders,
        **{k: v + ["lettering", "review"] for k, v in ARTISTS.items()},
    }


def check_title(caption, selected):
    # The lettering is also the filename. Prevent collisions on case-insensitive
    # filesystems, and reserve Windows device names on all platforms.
    if caption != caption.strip() or not re.fullmatch(r"[A-Za-z ]{1,48}", caption):
        raise ValueError(
            "タイトルは半角英字と単語間のスペースで 1〜48 文字にしてください"
        )
    reserved = {"con", "prn", "aux", "nul", "window", "preview", "stop"}
    for key in selected:
        if key in ARTISTS:
            reserved.update(ARTISTS[key], ("lettering", "review"))
        else:
            reserved.update(
                ("rough", "proof", "values", "study", "under", "wet", "details")
            )
    if caption.lower() in reserved:
        raise ValueError(f"「{caption}」は予約済みです。別のタイトルを指定してください")


def choose(args, plans):
    if args.pick or args.list:
        for i, (name, steps) in enumerate(plans.items(), 1):
            print(i, name, " > ".join(steps))
        if args.list:
            return []
        try:
            answer = input("番号をスペース区切りで選択 (例 1 3) > ")
        except EOFError:
            raise ValueError(
                "非対話で描くには --order hopper などを指定してください"
            ) from None
        numbers = answer.replace(",", " ").split()
        names = {str(i): name for i, name in enumerate(plans, 1)}
        if not numbers or any(k not in names for k in numbers):
            raise ValueError(f"1 から {len(names)} の番号を選んでください")
        selected = [names[k] for k in numbers]
    elif args.artists:
        selected = list(ARTISTS)
    elif args.all:
        selected = list(plans)
    else:
        selected = args.order or ["watercolor"]

    for key in selected:
        if key not in plans:
            raise ValueError(
                f"描き順「{key}」がありません。--list で一覧を確認してください"
            )
        if args.until and args.until not in plans[key]:
            steps = ", ".join(plans[key])
            raise ValueError(f"{key} の --until には次の工程が使えます（{steps}）")
    check_title(args.title, selected)
    return selected


def main():
    parser = argparse.ArgumentParser(
        description="窓辺の読書風景を、異なる描き順と配色で描きます。",
        epilog="最初は ./run --study または ./run --order hopper をお試しください。",
        allow_abbrev=False,
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--study", action="store_true", help="小さな明暗の習作3点を1枚に保存"
    )
    group.add_argument(
        "--order",
        nargs="+",
        action="extend",
        metavar="NAME",
        help="描き順を1つ以上指定（既定は watercolor）",
    )
    group.add_argument("--artists", action="store_true", help="画家別の全16種を描画")
    group.add_argument("--all", action="store_true", help="すべての描き順で描画")
    group.add_argument("--pick", action="store_true", help="番号を入力して選択")
    group.add_argument("--list", action="store_true", help="描き順と工程の一覧を表示")
    parser.add_argument(
        "--title", default="Peruse", help="タイトルとファイル名（半角英字と空白）"
    )
    parser.add_argument(
        "--out", type=Path, default=Path("renders"), help="保存先（既定は renders）"
    )
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument(
        "--until", metavar="STEP", help="指定工程で止めて stop.png を保存"
    )
    parser.add_argument(
        "--film", action="store_true", help="無音の制作過程を MP4 でも保存"
    )
    args = parser.parse_args()

    try:
        if args.study:
            if args.film or args.until or args.title != "Peruse" or args.worker:
                parser.error("--study と組み合わせられるのは --out だけです")
            args.out.mkdir(parents=True, exist_ok=True)
            path = args.out / "studies.png"
            with TemporaryDirectory(dir=args.out) as tmp:
                file = Path(tmp) / path.name
                draw_studies(file)
                file.replace(path)
            print(path.resolve())
            return

        plans = load_plans()
        selected = choose(args, plans)
        if not selected:
            return
        if args.film:
            from shiori_pencil.timelapse import find_ffmpeg

            if not find_ffmpeg():
                parser.error(
                    "録画には FFmpeg が必要です。uv sync --extra video を実行してください"
                )
        if args.worker:
            if len(selected) != 1:
                parser.error("1つのプロセスにつき1つの描き順を指定してください")
            render_worker(selected[0], args.title, until=args.until, record=args.film)
            return

        batch = Harness(None)
        for name in plans:
            batch.preset(name, [])

        def render(name, folder):
            print(f"{name} を描画中…", flush=True)
            path = render_workflow(
                name, folder, args.title, until=args.until, record=args.film
            )
            print(path, flush=True)
            if args.film:
                print(folder / "Peruse.mp4", flush=True)

        batch.run_many(*selected, output=args.out, runner=render)
    except (ValueError, RuntimeError, OSError) as exc:
        parser.error(str(exc))
    except subprocess.CalledProcessError as exc:
        parser.exit(1, f"描画を中止しました（終了コード {exc.returncode}）。\n")
    except KeyboardInterrupt:
        parser.exit(130, "\n描画を中止しました。\n")


if __name__ == "__main__":
    main()
