"""``support``: support values written on the deep branches of a tree.

A tree program writes each branch's support as the name of the node below it. A figure of a big
tree can show only the values that matter — the ones on the backbone — and they have to be
readable: on their own branch, off every other branch, clear of each other.
"""

from __future__ import annotations

import re
import warnings

import pytest

from phylustrator import Style
from phylustrator.render import text_width
from phylustrator.trees import clades, loads, plot, support
from phylustrator.trees.layers.groups import _segment_in_box

# four groups of four at a three-way root; each node's name is the support of the branch above it
_NWK = ("(((a1:1,a2:1)71:1,(a3:1,a4:1)99:1)100:2,((b1:1,b2:1)98:1,(b3:1,b4:1)60:1)97:2,"
        "(((c1:1,c2:1)100:1,(c3:1,c4:1)90:1)88:1,((d1:1,d2:1)100:1,(d3:1,d4:1)100:1)96:1)95:2);")
_GROUPS = {f"{g}{i}": g.upper() for g in "abcd" for i in range(1, 5)}
_GREY = "#555555"


def _figure(*layers, nwk=_NWK, layout="unrooted", size=640):
    fig = plot(loads(nwk), layout=layout, style=Style(width=size, height=size))
    for layer in layers:
        fig = fig + layer
    return fig


def _values(svg):
    """Each value written, as (x, y, anchor, text)."""
    return [(float(x), float(y), anchor, text) for x, y, anchor, text in re.findall(
        rf'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*fill="{_GREY}"[^>]*text-anchor="(\w+)"[^>]*>([^<]*)<',
        svg)]


def _quiet_svg(fig):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return fig.as_svg()


def test_node_support_reads_the_number_a_tree_program_writes():
    tree = loads("((a:1,b:1)100:1,(c:1,d:1)0.98:1,(e:1,f:1)88.5/96:1,(g:1,h:1)clade:1,(i:1,j:1):1);")
    got = [n.support for n in tree.walk() if not n.is_leaf]
    assert got == [None, 100.0, 0.98, 96.0, None, None]
    assert all(leaf.support is None for leaf in loads("(1:1,2:1)99;").leaves)


def test_only_values_at_least_min_are_written():
    svg = _figure(support(95, tips=4)).as_svg()
    assert sorted(t for *_, t in _values(svg)) == ["100", "95", "96", "97"]


def test_without_min_every_deep_value_is_written():
    svg = _figure(support(tips=4)).as_svg()
    assert sorted(t for *_, t in _values(svg)) == ["100", "88", "95", "96", "97"]


def test_tips_decides_which_branches_are_deep():
    """A branch is deep when each of its two sides holds ``tips`` tips. The cherries hold two below
    them: they come in at ``tips=2`` and not at 4."""
    deep = _values(_figure(support(95, tips=4)).as_svg())
    shallow = _values(_figure(support(95, tips=2)).as_svg())
    assert len(deep) == 4
    assert sorted(t for *_, t in shallow) == sorted(["100", "95", "96", "97",
                                                      "99", "98", "100", "100", "100"])


def test_by_default_deep_means_two_percent_of_the_tips_and_at_least_two():
    assert len(_values(_figure(support(95)).as_svg())) == 9        # 2% of 16 is under 2: cherries in


def test_values_can_be_given_as_a_dict():
    nwk = ("(((a1:1,a2:1):1,(a3:1,a4:1):1)A:2,((b1:1,b2:1):1,(b3:1,b4:1):1)B:2,"
           "(((c1:1,c2:1):1,(c3:1,c4:1):1):1,((d1:1,d2:1):1,(d3:1,d4:1):1):1)CD:2);")
    svg = _figure(support(tips=4, values={"A": 61, "B": 62, "CD": 63}), nwk=nwk).as_svg()
    assert sorted(t for *_, t in _values(svg)) == ["61", "62", "63"]


def test_branches_inside_a_shaded_group_are_left_to_the_group():
    """Inside a group's hull the value is the group's own business, and the hull already says the
    group is one. The crowns, on the branches into the hulls, stay."""
    both = _quiet_svg(_figure(clades(_GROUPS), support(95, tips=2)))
    assert sorted(t for *_, t in _values(both)) == ["100", "95", "96", "97"]
    inside = _quiet_svg(_figure(clades(_GROUPS), support(95, tips=2, inside=True)))
    assert len(_values(inside)) == 9


def test_a_value_sits_beside_its_branch_and_off_every_other():
    """On a small page every value's first place lies across some other branch; each has to move
    along its own branch, or to its other side, until it is clear."""
    fig = _figure(support(tips=1, size=10, quiet=True), size=260)
    svg = fig.as_svg()
    tree = loads(_NWK)
    at = {id(n): (p.x, p.y) for n, p in zip(tree.walk(), fig.geometry().nodes)}
    edges = [(at[id(n.parent)], at[id(n)]) for n in tree.walk() if n.parent is not None]
    boxes = []
    for x, y, anchor, text in _values(svg):
        style = Style()
        wide = text_width(text, family=style.label_family or style.font_family, size=10)
        x0 = x - (wide / 2 if anchor == "middle" else wide if anchor == "end" else 0)
        box = (x0, y - 4, x0 + wide, y + 4)
        assert not any(_segment_in_box(a, b, box) for a, b in edges), text
        near = min(_distance((x, y), a, b) for a, b in edges)
        assert near < 15, (text, near)
        boxes.append(box)
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            assert a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]


def _distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    s = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return ((p[0] - a[0] - s * dx) ** 2 + (p[1] - a[1] - s * dy) ** 2) ** 0.5


def test_a_crowded_value_is_left_out_and_counted():
    with pytest.warns(UserWarning, match=r"support: \d+ of 13 value\(s\) found no clear place"):
        _figure(support(tips=1, size=14), size=140).as_svg()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        _figure(support(tips=1, size=14, quiet=True), size=140).as_svg()


def test_the_deepest_values_are_kept_when_space_runs_out():
    """Written deepest first, so a crowded figure keeps the backbone and loses the twigs: every
    value a page has room for on its deep branches alone is still there with all the twigs."""
    def written(tips):
        fig = _figure(support(tips=tips, size=14), size=140)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return sorted(t for *_, t in _values(fig.as_svg()))
    deep, every = written(4), written(1)
    assert deep and all(every.count(v) >= deep.count(v) for v in deep)
    assert len(every) < 13
    # 95 is on the deepest branch of all, eight tips a side: whatever room there is, it gets some
    for size in (140, 180, 220):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            assert "95" in [t for *_, t in _values(_figure(support(tips=1, size=14), size=size).as_svg())]


def test_an_unrooted_two_way_root_is_one_branch_written_once():
    nwk = "(((a:1,b:1)90:1,(c:1,d:1)91:1)99:1,((e:1,f:1)92:1,(g:1,h:1)93:1)99:1);"
    assert [t for *_, t in _values(_figure(support(tips=4), nwk=nwk).as_svg())] == ["99"]
    assert [t for *_, t in _values(_figure(support(tips=4), nwk=nwk, layout="radial").as_svg())] == [
        "99", "99"]


@pytest.mark.parametrize("layout", ["rectangular", "radial", "diagonal"])
def test_every_layout_gets_its_values(layout):
    assert len(_values(_figure(support(95, tips=4), layout=layout).as_svg())) == 4


def test_bad_arguments_are_refused():
    with pytest.raises(TypeError, match="min is the smallest value"):
        support("95")
    with pytest.raises(ValueError, match="at least 1"):
        support(tips=0)


def test_a_value_clears_a_mark_another_layer_recorded():
    """#146: a mark drawn at a branch's middle and recorded with ``obstruct`` used to get the
    value written over it."""
    from phylustrator.render import Canvas
    from phylustrator.trees.layout import along_branch

    tree = loads("((A:1,B:1)100:0.4,(C:1,D:1)100:0.4,(E:1,F:1)100:0.4);")
    boxes = []

    def mark(canvas, tree, layout, style):
        boxes.clear()
        for node in tree.walk():
            if node.parent is not None and not node.is_leaf:
                x, y = along_branch(layout, node, 0.5)
                px, py = canvas.px(x), canvas.py(y)
                canvas.raw_marker(px, py, "circle", "#B3261E", 7.0)
                canvas.obstruct(px - 9, py - 9, px + 9, py + 9)
                boxes.append((px - 9, py - 9, px + 9, py + 9))

    written = []
    original = Canvas.raw_text

    def spy(self, x, y, text, **kw):
        written.append((x, y, text, kw))
        return original(self, x, y, text, **kw)

    Canvas.raw_text = spy
    try:
        style = Style()
        (plot(tree, layout="unrooted", style=style) + mark + support(95, tips=1)).as_svg()
    finally:
        Canvas.raw_text = original
    values = [w for w in written if w[2] == "100"][-3:]
    assert len(values) == 3
    for x, y, text, kw in values:
        fs = kw["size"]
        wide = text_width(text, family=style.label_family or style.font_family, size=fs)
        x0 = {"start": x, "end": x - wide}.get(kw["anchor"], x - wide / 2)
        box = (x0, y - fs / 2, x0 + wide, y + fs / 2)
        assert not any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3]
                       for b in boxes), "a value sits on a recorded mark"
