"""Create the offline, illustrated first page of the source bundle."""

import base64
import html
import json
import re
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]


def showcase_html(*, standalone: bool) -> str:
    def asset(relative: str) -> str:
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(relative)
        if not standalone:
            return relative
        return "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode(
            "ascii"
        )

    source = ROOT / "examples/peruse/sources.json"
    cards = []
    for i, row in enumerate(json.loads(source.read_text(encoding="utf-8")), 1):
        key, name, _, _, _, description, steps = row
        if not re.fullmatch("[a-z]+", key):
            raise ValueError("Invalid artist key")
        src = asset(f"studio/previews/{key}.webp")
        cards.append(
            f'<button class="work" data-note="{html.escape(description)}" '
            f'data-steps="{html.escape(" → ".join(steps.split()))}" aria-haspopup="dialog">'
            f'<span><img width="800" height="800" alt="" src="{src}"></span>'
            f"<small>{i:02}</small> <strong>{html.escape(name)}</strong></button>"
        )
    template = Template(Path(__file__).with_suffix(".html").read_text(encoding="utf-8"))
    return template.substitute(
        crossing=asset("docs/images/crossing.webp"),
        cards="\n".join(cards),
        license=html.escape((ROOT / "LICENSE").read_text(encoding="utf-8")),
        terms=base64.b64encode((ROOT / "ASSETS.md").read_bytes()).decode("ascii"),
    )


if __name__ == "__main__":
    (ROOT / "START.html").write_text(showcase_html(standalone=False), encoding="utf-8")
