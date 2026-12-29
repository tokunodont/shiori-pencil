"""Build the optional local accelerator. No third-party Rust crates."""

from pathlib import Path
import os, sys, subprocess, tempfile

root = Path(__file__).resolve().parent
target = root / ("marks.dylib" if sys.platform == "darwin" else "marks.so")


def main():
    env = os.environ.copy()
    clang = Path("/Library/Developer/CommandLineTools/usr/bin/clang")
    args = [
        "rustc",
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
