"""Evidence-informed plans. See ARTISTS.md for sources and extrapolations."""

from .harness import Harness

ARTISTS = {
    k: v.split()
    for k, v in {
        "seurat": "continuous dots border glints",
        "matisse": "papers cuts pin mount",
        "degas": "plate print pastel glints",
        "klee": "study transfer stain hatching",
        "vermeer": "coarse smooth highlights",
        "munch": "cuts blocks press grain",
        "monet": "old_hill pale_cover continuous wet_marks dry broken_light glints",
        "vangogh": "reserve background directional thick_subject contours glints",
        "cezanne": "pencil corrections patches dry blue_planes dry_again ochre_planes hatching",
        "turner": "warm cool diffuse middle lift_water dry scratch",
        "hopper": "study light_notes transfer flat_shapes shadows sunbeam edges",
        "rembrandt": "brown chalk dark_mass local_colour golden_light impasto",
        "leonardo": "first_design revised_design grisaille model veils sfumato blue_sky",
        "hokusai": "keyblock sand silver rose sky_base grey_bokashi pale_blue mid_blue",
        "sesshu": "pale_ink broad_ink bleed dark_ink fine_ink",
        "schiele": "graphite selective_wash wet_drawing",
    }.items()
}


def artist_harness(canvas, name, operations):
    """Bind a plan to a scene's drawing operations, checking all before drawing."""
    h = Harness(canvas)
    prev = ()
    for key in [*ARTISTS[name], "lettering", "review"]:
        h.step(key, after=prev)(operations[key])
        prev = (key,)
    h.preset(name, list(h.steps))
    return h
