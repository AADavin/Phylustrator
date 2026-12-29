"""clades(avoid_other_tips=True): a hull shrinks, or becomes a bracket, rather than cover another
group's tip (#157)."""
import warnings

import phylustrator as ph
from phylustrator.trees.layers.groups import _inside

STYLE = ph.Style(width=500, height=500)
TIGHT = "((a:1,b:0.005):0.005,c:0.005,d:1);"
# the tight pair of the issue, and a group far from anything else
SPACED = "(((a:1,b:0.005):0.005,c:0.005):0.005,(x:1,y:1):2);"
# a radial tree where even a hull with no padding takes in a tip of the other group
UNSAFE = ("(((t0:0.01,(t1:0.01,(t2:1,t3:0.01):0.5):0.01):0.01,t4:0.01):0.01,"
          "(t5:0.01,(t6:2,t7:2):0.5):0.5):0.5;")


def draw(newick, groups, layout="unrooted", **kw):
    tree = ph.trees.loads(newick)
    fig = ph.trees.plot(tree, layout=layout, style=STYLE) + ph.trees.clades(groups, **kw)
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        canvas = fig._draw_on(fig._fitted_style())
    plan = next(iter(canvas._clade_plans.values()))
    return tree, canvas, plan, [str(w.message) for w in said]


def test_the_tight_hull_leaves_the_other_tip_out():
    groups = {"a": "AB", "b": "AB", "c": "C"}
    _, _, _, before = draw(TIGHT, groups)
    assert any("cover tips of other groups: AB 1" in m for m in before)
    _, _, plan, after = draw(TIGHT, groups, avoid_other_tips=True)
    assert not any("cover" in m or "bracket" in m for m in after)
    assert plan["shapes"]["AB"][0] is not None


def test_a_well_spaced_hull_keeps_its_padding():
    groups = {"a": "AB", "b": "AB", "c": "C", "x": "XY", "y": "XY"}
    _, _, off, _ = draw(SPACED, groups)
    _, _, on, _ = draw(SPACED, groups, avoid_other_tips=True)
    assert on["shapes"]["XY"][0] == off["shapes"]["XY"][0]


def test_a_shrunk_hull_still_holds_its_own_tips_and_not_the_other():
    groups = {"a": "AB", "b": "AB", "c": "C"}
    tree, _, plan, _ = draw(TIGHT, groups, avoid_other_tips=True)
    outline = plan["shapes"]["AB"][1]
    # the plan keeps every node's pixel, in the order of tree.walk()
    px = {n.name: p for n, p in zip(tree.walk(), plan["points"]) if n.is_leaf}
    assert _inside(*px["a"], outline) and _inside(*px["b"], outline)
    assert not _inside(*px["c"], outline)


def test_a_group_with_no_safe_hull_gets_a_bracket_and_its_name():
    groups = {f"t{i}": ("G" if i < 4 else "H") for i in range(8)}
    _, _, plan, before = draw(UNSAFE, groups, layout="radial")
    assert "G" in plan["shapes"] and not plan["brackets"]
    _, canvas, plan, after = draw(UNSAFE, groups, layout="radial", avoid_other_tips=True)
    assert "G" not in plan["shapes"] and "G" in plan["brackets"]
    assert any("Groups with a bracket" in m and "G 1" in m for m in after)
    assert ">G<" in canvas.as_svg()


def test_off_by_default():
    groups = {"a": "AB", "b": "AB", "c": "C"}
    _, _, _, said = draw(TIGHT, groups)
    assert any("cover" in m for m in said)
