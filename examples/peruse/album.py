import subprocess, sys
from pathlib import Path
from shiori_pencil import ARTISTS

tracks = "Peruse Cogitate Precept Lucidity Construe Elucidate Mnemonic Exegesis Epiphany Axiom Abstruse Synthesis Erudition Dialectic Ruminate Etude".split()
orders = "hopper leonardo hokusai monet cezanne vermeer klee schiele vangogh matisse rembrandt seurat degas munch sesshu turner".split()
assert len(tracks) == len(set(orders)) == len(ARTISTS) and set(orders) == set(ARTISTS)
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
