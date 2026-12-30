"""Build a wheel, sdist, and double-clickable source ZIP without publishing."""

import hashlib
import subprocess
import tarfile
import tempfile
import tomllib
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from showcase import showcase_html

ROOT = Path(__file__).resolve().parents[1]
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"][
    "version"
]
NAME = f"shiori_pencil-{VERSION}"


def check_notices(read, metadata=None):
    """Check actual contents, including the installed wheel's PEP 639 paths."""
    names = ["LICENSE", "ASSETS.md"]
    if metadata is not None:
        headers = BytesParser().parsebytes(metadata, headersonly=True)
        if headers.get_all("License-Expression") != [
            "MIT AND LicenseRef-ShioriPencil-Assets"
        ]:
            raise ValueError("Unexpected License-Expression")
        if sorted(headers.get_all("License-File", [])) != sorted(names):
            raise ValueError("Unexpected License-File entries")
    for name in names:
        if read(name) != (ROOT / name).read_bytes():
            raise ValueError(f"Distribution notice differs from {name}")


def check(names, prefix):
    paths = {PurePosixPath(name) for name in names}
    for path in paths:
        if (
            path.is_absolute()
            or ".." in path.parts
            or set(path.parts)
            & {".git", ".venv", ".env", "__pycache__", "renders", ".cache"}
            or path.suffix
            in {".so", ".dylib", ".dll", ".pyc", ".mp4", ".png", ".nbc", ".nbi"}
        ):
            raise ValueError(f"Unexpected distribution file: {path}")
    for file in (
        "studio/app.js",
        "studio/style.css",
        "studio/index.html",
        "studio/server.py",
        "examples/peruse/paint.py",
        "examples/peruse/atelier.py",
        "examples/peruse/orders.json",
        "examples/peruse/sources.json",
    ):
        if prefix / file not in paths:
            raise ValueError(f"Missing asset: {file}")
    if (
        sum(
            p.parent == prefix / "studio/previews" and p.suffix == ".webp"
            for p in paths
        )
        != 16
    ):
        raise ValueError(
            "Generate the 16 previews with studio/build_previews.py first."
        )


def make_zip(archive, destination):
    with tarfile.open(archive, "r:gz") as src, ZipFile(destination, "w") as out:
        check(src.getnames(), PurePosixPath(NAME))

        def read(name):
            return src.extractfile(f"{NAME}/{name}").read()

        check_notices(read, read("PKG-INFO"))
        required = [
            "START.html",
            "run",
            "Shiori Pencil.command",
            "uv.lock",
            "docs/images/crossing.webp",
            "tools/showcase.html",
        ]
        for name in required:
            src.getmember(f"{NAME}/{name}")
        for entry in src:
            if entry.isdir():
                continue
            if not entry.isfile():
                raise ValueError(f"Unexpected archive member: {entry.name}")
            relative = PurePosixPath(entry.name).relative_to(NAME)
            if str(relative) == "PKG-INFO":
                continue
            info = ZipInfo(f"shiori-pencil-{VERSION}/{relative}")
            info.create_system = 3
            info.external_attr = (0o100000 | entry.mode & 0o777) << 16
            info.compress_type = ZIP_DEFLATED
            out.writestr(info, src.extractfile(entry).read())


def main():
    start = (ROOT / "START.html").read_text(encoding="utf-8")
    if start != showcase_html(standalone=False):
        raise ValueError("Refresh START.html with python tools/showcase.py")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dist) as tmp:
        subprocess.run(
            ["uv", "build", "--no-sources", "--out-dir", tmp], cwd=ROOT, check=True
        )
        wheel = Path(tmp) / f"{NAME}-py3-none-any.whl"
        archive = Path(tmp) / f"{NAME}.tar.gz"
        bundle = Path(tmp) / f"shiori-pencil-{VERSION}.zip"
        with ZipFile(wheel) as z:
            check(z.namelist(), PurePosixPath("shiori_pencil/_app"))
            info = f"{NAME}.dist-info"
            check_notices(
                lambda name: z.read(f"{info}/licenses/{name}"),
                z.read(f"{info}/METADATA"),
            )
        make_zip(archive, bundle)
        with ZipFile(bundle) as z:
            check_notices(lambda name: z.read(f"shiori-pencil-{VERSION}/{name}"))
        gallery = Path(tmp) / "Shiori-Pencil.html"
        gallery.write_text(showcase_html(standalone=True), encoding="utf-8")
        sums = []
        for item in (bundle, wheel, archive, gallery):
            digest = hashlib.sha256(item.read_bytes()).hexdigest()
            sums.append(f"{digest}  {item.name}\n")
            item.replace(dist / item.name)
        (dist / "SHA256SUMS").write_text("".join(sums), encoding="utf-8")
        print("".join(sums), end="")


if __name__ == "__main__":
    main()
