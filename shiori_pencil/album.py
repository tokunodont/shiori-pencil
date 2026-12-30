"""Default drawing workflow for each track in the sample album."""

from .artists import ARTISTS

_album = {
    "Peruse": "hopper",
    "Cogitate": "leonardo",
    "Precept": "hokusai",
    "Lucidity": "monet",
    "Construe": "cezanne",
    "Elucidate": "vermeer",
    "Mnemonic": "klee",
    "Exegesis": "schiele",
    "Epiphany": "vangogh",
    "Axiom": "matisse",
    "Abstruse": "rembrandt",
    "Synthesis": "seurat",
    "Erudition": "degas",
    "Dialectic": "munch",
    "Ruminate": "sesshu",
    "Etude": "turner",
}

tracks = list(_album)
orders = list(_album.values())
assert len(tracks) == len(ARTISTS) and set(orders) == set(ARTISTS)
