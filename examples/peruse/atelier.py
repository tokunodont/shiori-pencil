"""PERUSE geometry in half-resolution coordinates, drawn on 2560px paper."""

import math
import random
from itertools import pairwise

import numpy as np

from shiori_pencil import artist_harness


def build(im, name, scene):
    R = random.Random(718)
    U = R.uniform
    labels = np.zeros((2560, 2560), np.uint8)
    paths = []

    def poly(k, p):
        if isinstance(p, str):
            p = scene["pts"](p)
        paths.append((k, p + [p[0]]))
        for j in range(
            max(0, int(min(y for x, y in p) * 2)),
            min(2560, math.ceil(max(y for x, y in p) * 2)),
        ):
            t = (j + 0.5) / 2
            xs = sorted(
                round(2 * (x + (u - x) * (t - y) / (v - y)))
                for (x, y), (u, v) in zip(p, p[1:] + p[:1])
                if min(y, v) <= t < max(y, v)
            )
            for l, r in zip(xs[::2], xs[1::2]):
                labels[j, max(l, 0) : max(0, r)] = k

    def circle(k, x, y, a, b):
        poly(
            k,
            [
                (x + a * math.cos(i * math.pi / 40), y + b * math.sin(i * math.pi / 40))
                for i in range(80)
            ],
        )

    poly(1, "0 933 1280 933 1280 1280 0 1280")
    poly(2, "504 933 776 933 0 1265 0 1148")
    poly(3, "0 0 516 0 0 354")
    poly(3, "0 382 558 0 599 0 0 410")
    poly(4, "483 43 797 43 797 933 483 933")
    poly(5, "483 43 797 43 768 72 512 72")
    poly(2, "483 933 512 903 768 903 797 933")
    poly(6, "512 72 768 72 768 903 512 903")
    circle(7, 597, 364, 35, 35)
    poly(8, "512 535 564 514 602 532 641 522 670 531 768 499 768 576 512 576")
    poly(9, "512 555 768 555 768 903 512 903")
    poly(5, "631 567 664 548 709 547 768 514 768 567")
    poly(10, "676 552 688 461 706 461 718 554")
    poly(11, "681 509 685 486 710 486 713 509")
    poly(5, "681 455 714 455 714 463 681 463")
    poly(16, "687 438 707 438 707 455 687 455")
    poly(11, "681 438 697 425 714 438")
    poly(12, "512 752 768 716 768 903 512 903")
    for k, key in [(10, "book"), (11, "coat"), (13, "head")]:
        poly(
            k,
            [
                (max(512, x / 2), min(903, y / 2))
                for x, y in (scene["P"](*p) for p in scene["pts"](scene[key]))
            ],
        )
    poly(16, "512 509 548 524 571 550 577 587 565 587 561 554 545 535 512 519")
    circle(13, 574, 622, 36, 45)
    circle(16, 574, 622, 32, 40)
    circle(12, 574, 622, 27, 35)
    circle(16, 574, 622, 24, 31)
    poly(
        14,
        [
            (min(768, x / 2), min(903, y / 2))
            for x, y in (scene["P"](*p) for p in scene["pts"](scene["hand"]))
        ],
    )
    poly(11, "701 868 768 846 768 903 714 903")
    poly(11, "657 847 663 845 676 889 669 879")
    # 15 reserved for glints
    palettes = {
        "monet": "c4cfbd 839f9b fff5bf 606b96 546982 364671 75adcc fffddb 968ea8 3a929c fff4d2 ef744a b48059 413856 e99d75 ffffff ffce79",
        "vangogh": "ecc34a 98a260 ffe676 254183 155387 152858 2962ae ffe661 5b8b61 147c94 fff4b3 eb561b b16c29 252245 f29e55 ffffff ffbd32",
        "hopper": "eac994 98694e fff1b2 25454b 184444 102c34 78afbe fff7c2 4f797d 20616a fff5ce b03a21 8a4a2a 231e23 e8a369 ffffff e5a549",
        "rembrandt": "513529 2e1d19 fdc475 1a1618 281819 110e0e ad8857 ffe5a0 736047 504b3d ffc779 a03819 774121 1e1614 dc8e43 ffffff f8b64f",
        "leonardo": "928676 55463b f7dca5 393632 34312e 1e2426 456c84 ffedcc 758781 375963 f7d391 973b24 774627 281d1b d4945f ffffff d49d51",
        "hokusai": "ebdbb5 c7b28c fff2c9 19426a 2b5771 102e51 93bcc5 fff1cb 7a969b 27729b fff2cd c65338 b88654 173559 e6a069 ffffff ebae5b",
        "schiele": "f0e4cd cabc9f f7eccc 756959 6a5547 292927 89abb1 ffeac4 929075 447372 f6e6bb bc3b17 83502a 292020 c77b51 ffffff d9a244",
        "turner": "efce99 b77751 fff8d9 76657a 775341 533d43 99b9ca fffddd b98972 688d9a fff9d2 d85927 b57849 443236 ffad69 ffffff ffd067",
        "cezanne": "cbd0b9 789579 f7e092 40577c 436185 283852 649dc7 fff9dc 6a8389 328794 fff1b2 ca4c27 946446 36333f e4a26b ffffff edaf57",
    }
    palettes.update(
        {
            "vermeer": "b9aa89 635844 f9e9bc 254161 283444 162332 80abd0 ffeeba 657987 285773 ffe6ab e4ae31 815130 211f27 e0a36b ffffff f5b843",
            "seurat": "e1d6a4 789b83 fff2bf 374476 39476b 253758 7fb5cb fff9e0 848ba2 48858f fffac8 e06742 9f7444 333344 e8ab73 ffffff fdb954",
            "klee": "e6ad87 904c3c ffee99 424563 474358 2d2835 4774a2 ffd371 695075 408289 f4dfbe c23822 b27b46 352837 c96a44 ffffff ecbf60",
            "munch": "ef985c 875142 f8c07a 253a48 282532 142128 53587b ffb554 555676 274753 fff5ca b32619 863221 172627 e59760 ffffff d89b4e",
            "matisse": "f6f0d8 1e42bc f9c515 1737a2 163693 0d2367 46accc fff3c6 329377 125ea0 fff9cc f45023 904024 122135 e49462 ffffff f9c515",
            "degas": "9cad96 627777 ead5b6 46415b 373647 23293c 75b9ba fffac9 8b7390 42708a feeeb7 f07143 93523d 2d293a e3a77b ffffff efb86c",
        }
    )
    pal = np.array(
        [im._color(s) for s in palettes.get(name, palettes["hopper"]).split()],
        dtype="f",
    )
    if name == "sesshu":
        pal[:] = np.array(
            [
                236,
                191,
                248,
                101,
                88,
                35,
                211,
                246,
                157,
                119,
                239,
                85,
                156,
                38,
                198,
                245,
                157,
            ]
        )[:, None] * [1, 0.99, 0.94]

    def fill(ids=range(17), a=1, p=None):
        im.flush()
        lookup = np.zeros(17, dtype="f")
        lookup[list(ids)] = a
        for i in range(0, 2560, 128):
            z = labels[i : i + 128]
            b = im._rgb[i : i + 128]
            b += ((pal if p is None else p)[z] - b) * lookup[z, None]

    def line(x, y, u, v, c, w=1, a=1):
        im.line(2 * x, 2 * y, 2 * u, 2 * v, c, 2 * w, a)

    def outline(c, w, a, ids=range(17), j=0):
        for k, path in paths:
            if k not in ids:
                continue
            for (x, y), (u, v) in pairwise(path):
                n = max(1, int(math.hypot(x - u, y - v) / 21)) if j else 1
                X, Y = x, y
                for s in range(1, n + 1):
                    A = x + (u - x) * s / n + U(-j, j)
                    B = y + (v - y) * s / n + U(-j, j)
                    line(X, Y, A, B, c, w * U(0.55, 1.5), a)
                    X, Y = A, B

    def detail(c="243341", w=1, a=0.8):
        for p in [
            "620 737 643 746 665 859",
            "571 663 551 737 586 819 563 902",
            "697 425 697 414",
            "697 438 697 456",
            "695 550 695 534 700 534 700 550",
            "700 795 712 810",
            "719 788 728 803",
            "729 784 741 799",
            "549 294 560 300 571 292",
            "620 280 626 283 633 279",
        ]:
            q = scene["pts"](p)
            for aa, bb in pairwise(q):
                line(*aa, *bb, c, w * 1.4, a)
        for i in range(13):
            for x, y in [(580 + i, 760 + 6 * i), (657 + i, 758 + 6 * i)]:
                for l in range(0, 47, 8):
                    if labels[int(2 * (y - l * 0.2)), int(2 * (x + l))] == 10:
                        line(
                            x + l,
                            y - l * 0.2,
                            x + l + U(3, 7),
                            y - l * 0.2 - 1,
                            c,
                            w * 0.76,
                            a * 0.8,
                        )

    def marks(n, size, alpha, mode="dab", ids=range(17), tone=0):
        for _ in range(n):
            x, y = (
                (U(512, 768), U(72, 903))
                if R.random() < 0.32
                else (U(0, 1280), U(0, 1280))
            )
            k = labels[int(y * 2), int(x * 2)]
            if k not in ids:
                continue
            t = U(0.45, 1.42) * size * (0.34 if 512 < x < 768 and y < 903 else 1)
            ang = U(-0.5, 0.4)
            if mode == "flow":
                ang = (
                    math.atan2(x - 597, 364 - y)
                    if k == 6
                    else 0.15 * math.sin(x / 32 + y / 76)
                    + (0.97 if k in (0, 3, 11, 13) else -0.24)
                )
            if mode == "plane":
                ang = -0.84 + 0.47 * math.sin(x / 78 + y / 140) + U(-0.15, 0.15)
            if name in ("sesshu", "schiele") and k == 4:
                ang = 1.57 + U(-0.08, 0.08)
                t *= 0.72
            if name == "sesshu" and k == 3:
                ang = -0.6
            if k == 9:
                ang *= 0.18
            dx, dy = t * math.cos(ang), t * math.sin(ang)
            color = pal[k] + U(-36, 32) + tone
            if name != "sesshu":
                color = color + np.array(
                    R.choice([(22, 8, -22), (-26, 3, 25), (6, -19, 11)])
                )
            color = np.clip(color, 0, 255)
            width = t * U(0.19, 0.56)
            line(
                x - dx * 0.5,
                y - dy * 0.5,
                x + dx * 0.5,
                y + dy * 0.5,
                color,
                width,
                alpha,
            )
            if mode == "flow":
                line(
                    x - dx * 0.45,
                    y - dy * 0.45 - width * 0.22,
                    x + dx * 0.35,
                    y + dy * 0.35 - width * 0.22,
                    np.minimum(255, color + 48),
                    width * 0.15,
                    alpha * 0.85,
                )

    def ripples(c, n=450):
        for _ in range(n):
            x, y = U(514, 762), U(565, 748)
            if labels[int(y * 2), int(x * 2)] == 9:
                line(
                    x, y, x + U(2, 14), y + U(-0.9, 0.9), c, U(0.6, 2.6), U(0.24, 0.85)
                )

    def tint(c, a):
        im.underpainting(c, a)

    def wet():
        im.wet_on_wet(strength=0.84, texture=0.39, detail=0.32, seed=137)

    def grad(k, c, a, reverse=False):
        im.flush()
        for i in range(144, 1110):
            f = (i - 144) / 966
            b = im._rgb[i, 1024:1536]
            b += (im._color(c) - b) * (
                (labels[i, 1024:1536] == k)[:, None] * a * (f if reverse else 1 - f)
            )

    def graphite():
        outline("382724", 2.3, 0.94, j=1.3)
        detail("382724", 1.6)

    def study():
        im.checkpoint("paper")
        outline("37373a", 1, 0.7, j=0.7)

    def transfer():
        im.restore("paper")
        outline("66503b", 0.7, 0.55)

    def revise():
        im.restore("paper")
        outline("533c32", 1, 0.7, j=0.45)

    def redesign():
        im.checkpoint("paper")
        outline("564436", 1, 0.7, [1, 2, 4])
        line(520, 640, 755, 640, "564436", 2)
        line(540, 640, 610, 410, "564436", 2)

    def lights():
        for x, y, r in [
            (1194, 728, 71),
            (1395, 888, 13),
            (1150, 1230, 17),
            (1310, 1580, 24),
        ]:
            im.lift(x, y, r, 0.85)

    def old():
        line(0, 480, 485, 0, "495b68", 320, 0.7)

    grey = np.repeat((pal @ np.array([0.3, 0.59, 0.11]))[:, None], 3, axis=1)
    bg = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12]
    fg = [10, 11, 13, 14, 16]

    def dots():
        for _ in range(48000):
            x, y = U(0, 1280), U(0, 1280)
            k = labels[int(2 * y), int(2 * x)]
            c = np.clip(pal[k] + [U(-70, 65) for _ in range(3)], 0, 255)
            line(x, y, x + 0.3, y + 0.3, c, U(2, 8), 0.88)

    def border():
        for i in range(0, 1280, 6):
            for j in range(3, 20, 6):
                for x, y in [(i, j), (j, i), (1280 - j, i), (i, 1280 - j)]:
                    line(
                        x,
                        y,
                        x + 0.5,
                        y + 0.5,
                        R.choice(["5b6290", "e48d49", "ffdc71"]),
                        6,
                        0.94,
                    )

    def grain():
        def ripple(x, y):
            return y + 8 * math.sin(x * 0.013 + y * 0.021) + 2 * math.sin(x * 0.041)

        for i in range(1300):
            y = U(0, 1280)
            for x in range(0, 1280, 40):
                line(
                    x,
                    ripple(x, y),
                    x + 40,
                    ripple(x + 40, y),
                    "2d1820",
                    U(0.4, 2),
                    U(0.03, 0.24),
                )
        detail()
        ripples("fed792", 120)

    def papers():
        im.checkpoint("blank")
        for i, c in enumerate(pal):
            line(0, 38 + i * 76, 1280, 38 + i * 76, c, 78)

    def cuts():
        if name == "matisse":
            im.restore("blank")
        outline("725646", 1, 0.59)

    ops = {
        "dots": dots,
        "border": border,
        "papers": papers,
        "cuts": cuts,
        "pin": lambda: fill(bg),
        "mount": lambda: (fill(fg), detail(), ripples("fffaf1", 90)),
        "plate": lambda: fill(p=grey),
        "print": lambda: tint("ffe9d1", 0.47),
        "pastel": lambda: (fill(a=0.45), marks(19000, 24, 0.45, "plane")),
        "stain": lambda: (fill(a=0.72), marks(3500, 47, 0.24), wet()),
        "coarse": lambda: (
            fill(p=np.clip(128 + (pal - 128) * 1.45, 0, 255)),
            marks(13000, 24, 0.67),
        ),
        "smooth": lambda: (fill(a=0.73), grad(6, "204073", 0.74), detail()),
        "highlights": lambda: (lights(), ripples("ffeec1", 160)),
        "blocks": lambda: fill(fg),
        "press": lambda: fill(bg),
        "grain": grain,
        "old_hill": old,
        "pale_cover": lambda: tint("f8ecdc", 0.79),
        "continuous": lambda: fill(a=0.85),
        "wet_marks": lambda: (marks(15400, 24, 0.47), wet()),
        "dry": im.dry,
        "broken_light": lambda: marks(26800, 13, 0.8),
        "glints": lambda: (ripples("fff7cb"), detail()),
        "reserve": lambda: outline("433e43", 1, 0.85, fg),
        "background": lambda: fill(bg),
        "directional": lambda: marks(26500, 26, 0.89, "flow", bg),
        "thick_subject": lambda: (fill(fg), marks(12000, 23, 0.94, "flow", fg)),
        "contours": lambda: outline("14294d", 2.8, 0.94, j=0.45),
        "pencil": lambda: outline("545453", 1, 0.7, j=0.6),
        "corrections": lambda: outline("545453", 1, 0.45, j=2.2),
        "patches": lambda: (fill(a=0.24), marks(3900, 47, 0.25, "plane")),
        "dry_again": im.dry,
        "blue_planes": lambda: marks(
            6800, 34, 0.46, "plane", [1, 3, 4, 5, 6, 8, 9, 13]
        ),
        "ochre_planes": lambda: marks(
            6800, 32, 0.41, "plane", [0, 2, 7, 10, 11, 12, 14, 16]
        ),
        "hatching": lambda: (
            outline("304556", 1.35, 0.75, j=0.8),
            detail(),
            ripples("456e84", 145),
        ),
        "warm": lambda: tint("f9c35c", 0.49),
        "cool": lambda: (grad(6, "487dab", 0.8), fill([1, 3, 4, 5, 8, 9], 0.48)),
        "diffuse": lambda: (marks(5100, 57, 0.20), wet()),
        "middle": lambda: (fill(a=0.44), marks(9000, 24, 0.27), wet()),
        "lift_water": lights,
        "scratch": lambda: (
            ripples("fff8e5"),
            detail("654439", 0.84),
            outline("744730", 0.86, 0.54, fg),
        ),
        "study": study,
        "light_notes": lambda: fill([1, 3, 4, 5], 0.84, grey),
        "transfer": transfer,
        "flat_shapes": lambda: fill(a=0.94),
        "shadows": lambda: (fill([1, 3, 4, 5]), grad(6, "276881", 0.75)),
        "sunbeam": lambda: fill([2, 7, 10]),
        "edges": lambda: (
            detail(),
            ripples("97c2b6", 165),
            outline("273131", 1, 0.7, fg),
        ),
        "brown": lambda: tint("654531", 1),
        "chalk": lambda: outline("ebd5ac", 3, 0.92, j=0.9),
        "dark_mass": lambda: fill([1, 3, 4, 5, 9, 13]),
        "local_colour": lambda: fill(a=0.72),
        "golden_light": lambda: (
            fill([2, 7, 10, 14, 16]),
            grad(6, "ffdb85", 0.81, True),
        ),
        "impasto": lambda: (
            marks(16600, 19, 0.36),
            marks(8300, 12, 0.7, "flow", [2, 7, 10, 14, 16], 29),
            detail("311e13"),
            ripples("e1b66b", 90),
        ),
        "first_design": redesign,
        "revised_design": revise,
        "grisaille": lambda: fill(p=grey),
        "model": lambda: (
            grad(6, "242424", 0.87),
            detail("27221f", 2),
            outline("392c28", 2, 0.7, fg),
        ),
        "veils": lambda: [fill(a=0.21) for _ in range(5)],
        "sfumato": lambda: (
            im.wet_on_wet(strength=0.29, texture=0.12, detail=0.73, seed=13),
            im.dry(),
            detail("432e26", 0.85, 0.65),
        ),
        "blue_sky": lambda: grad(6, "19498b", 0.83),
        "keyblock": lambda: (
            outline("14304d", 2, 0.96),
            detail("153653", 1.2),
            fill([3, 4, 5, 13], 0.96),
            ripples("123763", 165),
        ),
        "pale_blue": lambda: (fill([6], 0.23), ripples("76b3ce", 410)),
        "silver": lambda: fill([1, 8], 0.59),
        "sand": lambda: fill([0, 2, 10, 12, 14, 16], 0.69),
        "rose": lambda: (fill([11], 0.8), grad(6, "f3b591", 0.55, True)),
        "grey_bokashi": lambda: grad(6, "253c5e", 0.83),
        "mid_blue": lambda: (fill([9], 0.84), ripples("f7e8c3", 670)),
        "sky_base": lambda: fill([6], 0.18),
        "pale_ink": lambda: fill(a=0.42),
        "broad_ink": lambda: marks(3200, 51, 0.32, ids=[1, 3, 4, 5, 8, 9, 11, 13]),
        "bleed": wet,
        "dark_ink": lambda: marks(6400, 20, 0.64, ids=[3, 4, 5, 11, 13]),
        "fine_ink": lambda: (
            detail("2f302d"),
            ripples("56564e", 130),
            outline("252825", 1.3, 0.77, [10, 14, 16], 0.43),
        ),
        "graphite": graphite,
        "selective_wash": lambda: (
            fill(fg + [9, 12], 0.77),
            marks(6800, 21, 0.44, ids=fg + [8, 9]),
            im.wet_on_wet(strength=0.18, texture=0.08, detail=0.92, seed=13),
        ),
        "wet_drawing": lambda: (
            outline("392627", 1.9, 0.82, fg, 1.2),
            detail("2f2422", 1.7),
        ),
        "lettering": lambda: scene["lettering"](im),
        "review": lambda: scene["review"](im),
    }
    return artist_harness(
        im, name, {k: lambda canvas, f=f: f() for k, f in ops.items()}
    )
