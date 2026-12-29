from .artists import ARTISTS

tracks = "Peruse Cogitate Precept Lucidity Construe Elucidate Mnemonic Exegesis Epiphany Axiom Abstruse Synthesis Erudition Dialectic Ruminate Etude".split()
orders = "hopper leonardo hokusai monet cezanne vermeer klee schiele vangogh matisse rembrandt seurat degas munch sesshu turner".split()
assert len(tracks) == len(set(orders)) == len(ARTISTS) and set(orders) == set(ARTISTS)
