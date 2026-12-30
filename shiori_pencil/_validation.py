"""Shared checks for pixel coordinates and dimensions."""

from operator import index


def _integers(values, length, message):
    try:
        values = tuple(values)
        if len(values) == length and not any(isinstance(i, bool) for i in values):
            return tuple(index(i) for i in values)
    except TypeError:
        pass
    raise ValueError(message)


def dimensions(size):
    message = "Expected two positive integer dimensions"
    width, height = _integers(size, 2, message)
    if width <= 0 or height <= 0:
        raise ValueError(message)
    return width, height


def point(origin):
    return _integers(origin, 2, "Expected two integer pixel coordinates")


def crop(box, width, height):
    box = _integers(box, 4, "Expected (left, top, right, bottom) in integer pixels")
    left, top, right, bottom = box
    if not (0 <= left < right <= width and 0 <= top < bottom <= height):
        raise ValueError("Crop must be nonempty and inside the canvas")
    return box
