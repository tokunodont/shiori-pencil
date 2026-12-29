import subprocess, sys
from pathlib import Path
from shiori_pencil.album import tracks, orders

out = Path(sys.argv[1] if len(sys.argv) > 1 else "renders/album").resolve()
for t, k in zip(tracks, orders):
    d = out / k
    d.mkdir(exist_ok=True, parents=True)
    subprocess.run(
        [
            sys.executable,
            str(Path(__file__).with_name("paint.py").resolve()),
            "--worker",
            "--order",
            k,
            "--title",
            t,
        ],
        cwd=d,
        check=True,
    )
    (out / (t + ".jpg")).write_bytes((d / (t + ".jpg")).read_bytes())
    print(t, k, flush=True)
