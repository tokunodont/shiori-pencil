"""Stream real drawing states to an atomic, silent H.264 export."""

from pathlib import Path
from PIL import Image
import tempfile, subprocess
from contextlib import contextmanager


class Timelapse:
    def __init__(self, path, *, size=(960, 960), fps=24, hold=2, grain=5):
        if len(size) != 2 or any(type(n) != int or n <= 0 or n % 2 for n in size):
            raise ValueError("Expected two positive even dimensions")
        if type(fps) != int or fps < 1 or hold < 0:
            raise ValueError("Invalid timing")
        self.path = Path(path)
        self.size = size
        self.fps = fps
        self.hold = hold
        self.grain = grain
        self._canvas = None
        self._pipe = None
        self.frames = 0

    def __enter__(self):
        if self._pipe:
            raise RuntimeError("Already recording")
        self._tmp = tempfile.TemporaryDirectory(dir=self.path.parent)
        self._file = Path(self._tmp.name) / "movie.mp4"
        w, h = self.size
        try:
            self._pipe = subprocess.Popen(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    f"{w}x{h}",
                    "-r",
                    str(self.fps),
                    "-i",
                    "pipe:0",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "16",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(self._file),
                ],
                stdin=subprocess.PIPE,
            )
        except Exception:
            self._tmp.cleanup()
            raise
        self.frames = 0
        return self

    def follow(self, canvas, *, every=100, box=None):
        if self._pipe is None:
            raise RuntimeError("Use with Timelapse(...)")
        if type(every) != int or every < 1:
            raise ValueError("Invalid stroke interval")
        if canvas._recorder not in (None, self):
            raise RuntimeError("Canvas already recording")
        h, w = canvas._tooth.shape
        if box is not None:
            l, t, r, b = box
            if not (0 <= l < r <= w and 0 <= t < b <= h):
                raise ValueError("Crop outside canvas")
        if self._canvas is not None:
            self._canvas._recorder = None
        self._canvas = canvas
        self.box = box
        self.every = every
        self._last = canvas.marks
        canvas._recorder = self
        self.capture()

    def tick(self):
        if self._canvas.marks - self._last >= self.every:
            self.capture()

    def capture(self, repeat=1):
        if self._canvas is None:
            raise RuntimeError("Use follow first")
        if type(repeat) != int or repeat < 1:
            raise ValueError("Invalid repeat")
        self._last = self._canvas.marks
        im = self._canvas.image(grain=self.grain, box=self.box)
        w, h = self.size
        scale = min(w / im.width, h / im.height)
        im = im.resize(
            (max(1, round(im.width * scale)), max(1, round(im.height * scale))),
            Image.Resampling.LANCZOS,
        )
        if im.size != self.size:
            matte = Image.new("RGB", self.size, "#191c21")
            matte.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
            im = matte
        data = im.tobytes()
        for _ in range(repeat):
            self._pipe.stdin.write(data)
            self.frames += 1

    def __exit__(self, kind, value, tb):
        try:
            try:
                if kind is None:
                    self.capture(max(1, round(self.hold * self.fps)))
            finally:
                if self._canvas is not None:
                    self._canvas._recorder = None
                self._canvas = None
                try:
                    self._pipe.stdin.close()
                finally:
                    status = self._pipe.wait()
                    self._pipe = None
            if kind is None:
                if status:
                    raise RuntimeError(f"ffmpeg exited {status}")
                self._file.replace(self.path)
        finally:
            self._tmp.cleanup()


@contextmanager
def record(canvas, path, *, every=100, box=None, **options):
    with Timelapse(path, **options) as movie:
        movie.follow(canvas, every=every, box=box)
        yield movie
