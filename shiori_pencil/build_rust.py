"""Build the optional local accelerator. No third-party Rust crates."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parent
target = root / {"darwin": "marks.dylib", "win32": "marks.dll"}.get(
    sys.platform, "marks.so"
)


def main():
    rustc = shutil.which("rustc")
    if not rustc:
        raise SystemExit(
            "rustc not found. Install Rust 1.77+ to build the optional accelerator, "
            "or run Shiori Pencil without this step to use Numba."
        )
    env = os.environ.copy()
    clang = Path("/Library/Developer/CommandLineTools/usr/bin/clang")
    args = [
        rustc,
        "--crate-type=cdylib",
        "--edition=2021",
        "-O",
        str(root / "marks.rs"),
    ]
    if sys.platform == "darwin" and clang.exists():
        env.setdefault("SDKROOT", str(clang.parents[2] / "SDKs/MacOSX.sdk"))
        args += ["-C", f"linker={clang}"]
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        out = Path(tmp) / target.name
        subprocess.run([*args, "-o", str(out)], env=env, check=True)
        out.replace(target)
    print(target)


if __name__ == "__main__":
    main()
