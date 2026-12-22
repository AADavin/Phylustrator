"""``arrows`` and ``inset``: pointers with counts, and the whole tree in miniature in a corner.

An arrow has to point at its target from outside the tree, with its count readable at its tail. An
inset has to draw the same tree, mark the tips it is given, and sit where it hides least.
"""

from __future__ import annotations

import math
import re
import warnings

import pytest

from phylustrator import Style
from phylustrator.render import text_width
from phylustrator.trees import arrows, clades, inset, loads, plot, scale_bar, tip_labels

_NWK = ("(((a1:1,a2:1)A:1,(a3:1,a4:1):1):2,((b1:1,b2:1):1,(b3:1,b4:1):1):2,"
        "(((c1:1,c2:1):1,(c3:1,c4:1):1):1,((d1:1,d2:1):1,(d3:1,d4:1):1):1):2);")
_YELLOW = "#EBC915"
_TEAL = "#1A9E8F"


def _figure(*layers, size=640, layout="unrooted", nwk=_NWK):
    fig = plot(loads(nwk), layout=layout, style=Style(width=size, height=size))
    for layer in layers:
        fig = fig + layer
    return fig


def _svg(fig):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return fig.as_svg()


def _points(d):
    nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", d)]
    return list(zip(nums[::2], nums[1::2]))


def _arrows(svg):
    """Each arrow as (its point, the middle of its tail)."""
    out = []
    for d in re.findall(rf'<path d="([^"]+)"[^>]*fill="{_YELLOW}"', svg):
        p = _points(d)
        out.append((p[3], ((p[0][0] + p[6][0]) / 2, (p[0][1] + p[6][1]) / 2)))
    return out


def _counts(svg):
    return [(float(x), float(y), t) for x, y, t in re.findall(
        r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*font-weight="bold"[^>]*>([^<]*)<', svg)]


def _where(fig, nwk=_NWK):
    tree = loads(nwk)
    return {n.name: (p.x, p.y) for n, p in zip(tree.walk(), fig.geometry().nodes) if n.name}


def _root(fig):
    p = fig.geometry().nodes[0]
    return p.x, p.y


# --- arrows ------------------------------------------------------------------------------------

def test_an_arrow_points_at_its_tip_from_outside_the_tree():
    fig = _figure(arrows({"c3": 4}))
    (tip, tail), = _arrows(fig.as_svg())
    target, root = _where(fig)["c3"], _root(fig)
    assert math.dist(tip, target) == pytest.approx(7.0, abs=0.01)
    # the tail is further out than the point: the arrow comes in from outside
    assert math.dist(tail, root) > math.dist(tip, root) > math.dist(target, root) - 7.01


def test_the_count_is_written_at_the_tail():
    svg = _figure(arrows({"c3": 4, "a2": "new"})).as_svg()
    counts = {t: (x, y) for x, y, t in _counts(svg)}
    assert set(counts) == {"4", "new"}
    tails = [tail for _, tail in _arrows(svg)]
    style = Style()
    for text, (x, y) in counts.items():
        # just past the tail: half the count's own size, a little of the arrow's length, 2 px.
        # Measured with the fonts at hand, since a count's width differs between machines.
        wide = text_width(text, family=style.label_family or style.font_family,
                          size=style.font_size, weight="bold")
        most = 0.5 * math.sqrt(2) * max(wide, style.font_size) + 0.15 * 18.0 + 2.0
        assert min(math.dist((x, y), t) for t in tails) <= most + 0.01


def test_a_clade_or_a_list_is_aimed_at_its_outermost_tip():
    fig = _figure(arrows({"A": 2, ("b1", "b3"): 5}))
    tips = [tip for tip, _ in _arrows(fig.as_svg())]
    where, root = _where(fig), _root(fig)
    for names in (("a1", "a2"), ("b1", "b3")):
        far = max(names, key=lambda n: math.dist(where[n], root))
        assert min(math.dist(t, where[far]) for t in tips) == pytest.approx(7.0, abs=0.01)


_GROUPS = {f"{g}{i}": g.upper() + "-group" for g in "abcd" for i in range(1, 5)}


def _at_outermost(tip, tips, root):
    """Whether an arrow's point is ``gap`` short of one of the tips furthest from the root — the
    layout is symmetric, so two tips can tie."""
    reach = max(math.dist(p, root) for p in tips)
    far = [p for p in tips if math.dist(p, root) > reach - 0.5]
    return any(abs(math.dist(tip, p) - 7.0) < 0.01 for p in far)


def test_a_group_of_clades_is_a_target_by_its_name():
    """With clades() on the figure, an arrow takes a group's name and points at the outermost tip
    of its leaf."""
    fig = _figure(clades(_GROUPS), arrows({"C-group": 12}))
    (tip, _), = _arrows(_svg(fig))
    where, root = _where(fig), _root(fig)
    assert _at_outermost(tip, [where[f"c{i}"] for i in range(1, 5)], root)


def test_a_group_is_aimed_at_its_leaf_not_at_its_strays():
    """B has its hull on b1-b4 and two strays in A's corner, which lie further out. The arrow is
    for the hull the reader sees."""
    nwk = _NWK.replace("a1:1", "a1:4")                   # a stray far out on a long branch
    groups = dict(_GROUPS, a1="B-group", a2="B-group")
    fig = _figure(clades(groups), arrows({"B-group": 4}), nwk=nwk)
    (tip, _), = _arrows(_svg(fig))
    where, root = _where(fig, nwk), _root(fig)
    assert max(math.dist(where[n], root) for n in ("a1", "a2")) > max(
        math.dist(where[f"b{i}"], root) for i in range(1, 5))
    assert _at_outermost(tip, [where[f"b{i}"] for i in range(1, 5)], root)


def test_a_scattered_group_is_aimed_at_the_piece_its_bracket_marks():
    groups = dict(_GROUPS, a1="B-group", a2="B-group")      # B: b1-b4 here, a1-a2 elsewhere
    fig = _figure(clades(groups, most=0.7), arrows({"B-group": 4}))
    (tip, _), = _arrows(_svg(fig))
    where, root = _where(fig), _root(fig)
    assert _at_outermost(tip, [where[f"b{i}"] for i in range(1, 5)], root)


def test_a_group_name_without_clades_is_refused():
    with pytest.raises(ValueError, match="neither a node of the tree nor a group"):
        _figure(arrows({"C-group": 1})).as_svg()


def test_none_draws_the_arrow_without_a_count():
    svg = _figure(arrows({"c3": None})).as_svg()
    assert len(_arrows(svg)) == 1 and not _counts(svg)


def test_angle_gives_every_arrow_one_direction():
    for tip, tail in _arrows(_figure(arrows({"a1": 1, "c3": 2, "d4": 3}, angle=90)).as_svg()):
        assert tail[0] == pytest.approx(tip[0], abs=0.01) and tail[1] < tip[1]   # pointing down


def test_a_count_keeps_off_the_names():
    """Each tip's name sits just outside the tip, which is where the arrow's count first goes."""
    svg = _svg(_figure(tip_labels(), arrows({n: 9 for n in ("a1", "b2", "c3", "d4")})))
    names = re.findall(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*font-weight="normal"[^>]*>(\w\d)<',
                       svg)
    assert len(names) == 16
    for x, y, _ in _counts(svg):
        for nx, ny, _ in names:
            assert math.dist((x, y), (float(nx), float(ny))) > 9


@pytest.mark.filterwarnings("ignore:the automatic margin")
def test_an_arrow_with_no_clear_place_is_said():
    crowd = {f"{g}{i}": i for g in "abcd" for i in range(1, 5)}
    with pytest.warns(UserWarning, match=r"arrows: \d+ arrow\(s\) found no clear place"):
        _figure(arrows(crowd, length=30), size=120).as_svg()


def test_unknown_names_and_an_empty_dict_are_refused():
    with pytest.raises(ValueError, match="1 name\\(s\\) are neither a node of the tree nor a group that clades\\(\\) shows: zz"):
        _figure(arrows({("a1", "zz"): 1})).as_svg()
    with pytest.raises(ValueError, match="at least one entry"):
        arrows({})


# --- inset -------------------------------------------------------------------------------------

_PATCH = re.compile(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)" '
                    r'fill="white"')


def _patch(svg):
    """The inset's own square: a rectangle in the page colour that is not the page itself."""
    return next(m for m in _PATCH.finditer(svg) if (float(m[1]), float(m[2])) != (0.0, 0.0))


def _frame(svg):
    x, y, w, h = map(float, _patch(svg).groups())
    return x, y, x + w, y + h


def _mini_lines(svg):
    return [_points(d) for d in re.findall(r'<path d="([^"]+)" stroke="#A0A0A0"', svg)]


def test_the_inset_draws_every_branch_inside_its_frame():
    svg = _svg(_figure(inset()))
    x0, y0, x1, y1 = _frame(svg)
    lines = _mini_lines(svg)
    assert len(lines) == 29                          # every node but the root has a branch
    assert all(x0 <= x <= x1 and y0 <= y <= y1 for line in lines for x, y in line)


def test_the_inset_marks_its_tips_and_writes_its_key():
    svg = _svg(_figure(inset(["a1", "b2", "c3"], label="References")))
    assert len(re.findall(rf'<circle [^>]*fill="{_TEAL}"', svg)) == 4     # three tips and the key
    assert ">References<" in svg


def test_the_inset_is_drawn_over_everything():
    svg = _svg(_figure(inset(), tip_labels()))
    assert _patch(svg).start() > svg.rindex(">d4<")


def test_the_inset_takes_a_free_corner():
    fig = plot(loads(_NWK), layout="unrooted", style=Style(width=900, height=500, margin_right=360))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        svg = (fig + inset()).as_svg()
    x0, y0, x1, y1 = _frame(svg)
    assert all(not (x0 <= x <= x1 and y0 <= y <= y1) for x, y in _where(fig).values())


def test_the_inset_shrinks_rather_than_cover_the_tree():
    """On this page a corner holds an inset 128 pixels wide and no wider. Asked for 160, the inset
    shrinks to fit, and says nothing, since it hides nothing."""
    fig = _figure(inset(size=0.25))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        svg = fig.as_svg()
    x0, y0, x1, y1 = _frame(svg)
    assert x1 - x0 == pytest.approx(0.8 * 160)
    assert all(not (x0 <= x <= x1 and y0 <= y <= y1) for x, y in _where(fig).values())


def test_the_inset_never_covers_the_scale_bar_when_a_corner_is_free():
    """The top-left corner is free of the tree, and the first the inset would take; with the bar
    in it, the inset goes elsewhere."""
    fig = plot(loads(_NWK), layout="unrooted", style=Style(width=900, height=500, margin_right=360))
    svg = _svg(fig + scale_bar(loc="top-left") + inset())
    x0, y0, x1, y1 = _frame(svg)
    # branches share the bar's colour and width; the bar is the one drawn last
    bar = re.findall(r'<path d="M([-\d.]+),([-\d.]+) L([-\d.]+),[-\d.]+" stroke="#333333" '
                     r'stroke-width="1.6"', svg)[-1]
    bx0, by, bx1 = float(bar[0]), float(bar[1]), float(bar[2])
    assert bx1 < x0 or bx0 > x1 or by < y0 or by > y1


def test_an_inset_that_must_cover_the_tree_says_so():
    with pytest.warns(UserWarning, match="inset: every corner covers part of the figure"):
        _figure(inset(size=0.5)).as_svg()


def test_loc_puts_the_inset_where_it_is_told():
    x0, y0, x1, y1 = _frame(_svg(_figure(inset(loc="bottom-left"))))
    assert x0 == pytest.approx(10) and y1 == pytest.approx(630)


@pytest.mark.parametrize("layout", ["rectangular", "radial", "diagonal"])
def test_every_layout_has_an_inset(layout):
    svg = _svg(_figure(inset(), layout=layout))
    x0, y0, x1, y1 = _frame(svg)
    lines = _mini_lines(svg)
    assert lines and all(x0 <= x <= x1 and y0 <= y <= y1 for line in lines for x, y in line)


def test_bad_inset_arguments_are_refused():
    with pytest.raises(ValueError, match="not tips of this tree: zz"):
        _figure(inset(["a1", "zz"])).as_svg()
    with pytest.raises(ValueError, match="loc must be"):
        inset(loc="middle")
    with pytest.raises(ValueError, match="size is a share"):
        inset(size=0.9)
