"""Locate the same notices in a checkout and in an installed distribution."""

from importlib import metadata
from pathlib import Path

NAMES = ("LICENSE", "ASSETS.md")


def notice_files() -> dict[str, Path]:
    package = Path(__file__).resolve().parent
    if not (package / "_app").is_dir():
        return {name: package.parent / name for name in NAMES}

    # PEP 639 puts license files under the wheel's .dist-info/licenses/.
    dist = metadata.distribution("shiori-pencil")
    return {
        entry.name: Path(entry.locate())
        for entry in dist.files or ()
        if len(entry.parts) == 3
        and entry.parts[0].endswith(".dist-info")
        and entry.parts[1] == "licenses"
        and entry.name in NAMES
    }
