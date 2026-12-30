"""Three small value studies of the light through the window."""

from shiori_pencil import ColorCanvas, Painting


def draw_studies(path):
    sheet = ColorCanvas(948, 316, "f6f4eb")
    for i, (x, r, y) in enumerate([(150, 31, 138), (150, 39, 164), (150, 45, 118)]):
        p = Painting(300, 300, "eeece4")
        for j in range(300):
            if j > 218:
                p.line(0, j, 300, j, "a6a6a0")
            if j < 84:
                p.line(0, j, 126 - 1.5 * j, j, "414140")
            if 10 < j < 218:
                p.line(x - r, j, x + r, j, "747474" if j < y else "303030")
            if j > 218:
                p.line(x - r - 2.3 * (j - 218), j, x + r - 2.3 * (j - 218), j, "ffffff")
        p.erase(x - r * 0.35, y - 40, 12, 1)
        p.line(x + r * 0.52, y - 24, x + r * 0.52, y, "ffffff", 7)
        p.line(x - r * 0.55, y + 6, x - r * 0.55, 213, "161616", r * 0.85)
        p.line(x - r * 0.12, 197, x + r * 0.65, 190, "ffffff", 22)
        p.line(132, 256, 168, 256, "272727", 6)
        sheet.inset(p, (8 + i * 316, 8))
    sheet.save(path)


if __name__ == "__main__":
    draw_studies("studies.png")
