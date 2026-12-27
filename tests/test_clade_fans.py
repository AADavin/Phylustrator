"""``clades``: named groups of tips shaded with hulls and named outside the tree.

A gene tree comes with a table of tip -> group, not named nodes, and its root is wherever the
program that wrote it left it. The layer has to find each group's stretch of tree from the table,
shade it without taking in anyone else's branches, and name it where the name can be read.
"""

from __future__ import annotations

import math
import re
import warnings

import pytest

from phylustrator import Style
from phylustrator.render import text_width
from phylustrator.trees import clades, loads, plot
from phylustrator.trees.layers.groups import _cuts, _hits, _hull, _hull_shape, _inside, _warn

# four groups of four, joined at a three-way root the way a tool writes an unrooted tree
_NWK = ("(((a1:1,a2:1):1,(a3:1,a4:1):1):2,((b1:1,b2:1):1,(b3:1,b4:1):1):2,"
        "(((c1:1,c2:1):1,(c3:1,c4:1):1):1,((d1:1,d2:1):1,(d3:1,d4:1):1):1):2);")
_GROUPS = {f"{g}{i}": g.upper() for g in "abcd" for i in range(1, 5)}
_STYLE = Style(width=640, height=640)


def _figure(groups=_GROUPS, nwk=_NWK, layout="unrooted", **kw):
    return plot(loads(nwk), layout=layout, style=_STYLE) + clades(groups, **kw)


def _svg(fig):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return fig.as_svg()


_LEAF = "#7E9CB8"


def _sample(d):
    """An M/L/C/Z path as a polygon, each cubic sampled at ten points."""
    out: list = []
    for cmd, body in re.findall(r"([MLC])([^MLCZ]*)", d):
        nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", body)]
        pts = list(zip(nums[::2], nums[1::2]))
        if cmd in "ML":
            out += pts
        else:
            p0 = out[-1]
            c1, c2, p3 = pts
            for k in range(1, 11):
                s, m = k / 10, 1 - k / 10
                out.append((m ** 3 * p0[0] + 3 * m * m * s * c1[0] + 3 * m * s * s * c2[0] + s ** 3 * p3[0],
                            m ** 3 * p0[1] + 3 * m * m * s * c1[1] + 3 * m * s * s * c2[1] + s ** 3 * p3[1]))
    return out


def _fans(svg, fill=_LEAF):
    """Each hull drawn in ``fill``, as (its path, the path sampled into a polygon)."""
    return [(d, _sample(d)) for d in re.findall(rf'<path d="([^"]+)"[^>]*fill="{fill}"', svg)]


def _texts(svg):
    return {m.group(3): (float(m.group(1)), float(m.group(2)))
            for m in re.finditer(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*>([^<]*)</text>', svg)}


def _tips(fig):
    return {n.name: (n.x, n.y) for n in fig.geometry().nodes if n.name}


def test_every_group_gets_one_fan_and_its_name():
    svg = _svg(_figure())
    assert len(_fans(svg)) == 4
    assert set("ABCD") <= set(_texts(svg))


def test_the_table_can_be_given_three_ways(tmp_path):
    """``{tip: group}``, ``{group: [tips]}`` and a file draw the same figure."""
    by_group: dict = {}
    for tip, group in _GROUPS.items():
        by_group.setdefault(group, []).append(tip)
    named = tmp_path / "named.tsv"
    named.write_text("id\tnote\tclade\n" + "".join(f"{t}\tx\t{g}\n" for t, g in _GROUPS.items()))
    plain = tmp_path / "plain.csv"
    plain.write_text("tip,group\n" + "".join(f"{t},{g}\n" for t, g in _GROUPS.items()))
    first = _svg(_figure())
    assert _svg(_figure(by_group)) == first
    assert _svg(_figure(str(named), columns=("id", "clade"))) == first
    assert _svg(_figure(plain)) == first          # header skipped on its own, first two columns


def test_a_missing_column_says_which_columns_there_are(tmp_path):
    table = tmp_path / "t.tsv"
    table.write_text("tip\tfamily\na1\tA\n")
    with pytest.raises(ValueError, match="no column 'group'.*tip, family"):
        _svg(_figure(str(table), columns=("tip", "group")))


def test_a_group_across_the_written_root_is_still_one_fan():
    """A rooted reading finds the whole tree as the common ancestor of a group that straddles the
    root a program left in the file. The unrooted tree has that group as one side of one branch."""
    straddling = {**_GROUPS, **{t: "AB" for t in ("a1", "a2", "a3", "a4", "b1", "b2", "b3", "b4")}}
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        svg = _figure(straddling).as_svg()
    assert len(_fans(svg)) == 3 and "AB" in _texts(svg)
    assert not [w for w in said if "scattered" in str(w.message)]


def test_no_fan_covers_a_tip_of_another_group():
    fig = _figure()
    tips = _tips(fig)
    svg = _svg(fig)
    for _, outline in _fans(svg):
        inside = {name for name, (x, y) in tips.items() if _inside(x, y, outline)}
        assert len({_GROUPS[n] for n in inside}) == 1


def test_a_leaf_is_one_smooth_shape_from_a_point_at_the_crown():
    """Your eye reads a hull as a group because it is one shape: a point where the group begins,
    two straight sides, and a round end. The path starts on the crown, runs straight out, and is
    curved from there on."""
    fig = _figure()
    crowns = {(round(n.x, 1), round(n.y, 1)) for n in fig.geometry().nodes if not n.is_leaf}
    for d, _ in _fans(_svg(fig)):
        start = re.match(r"M(-?[\d.]+),(-?[\d.]+) L", d)
        assert start, d[:40]
        assert (round(float(start.group(1)), 1), round(float(start.group(2)), 1)) in crowns
        assert d.count("C") >= 2 and d.endswith("Z")


def test_a_leaf_holds_every_branch_of_its_group():
    """The round end must not cut off a tip: the curve passes through its control points and bulges
    outward between them, so every node of the group sits inside the hull."""
    fig = _figure()
    tips = _tips(fig)
    for _, outline in _fans(_svg(fig)):
        inside = {n for n, (x, y) in tips.items() if _inside(x, y, outline)}
        group = {_GROUPS[n] for n in inside}
        assert len(group) == 1
        assert inside == {n for n, g in _GROUPS.items() if g in group}


def _crossing(poly) -> bool:
    """Whether two edges of a closed polygon that do not share a corner cross each other."""
    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    edges = [(poly[i - 1], poly[i]) for i in range(len(poly)) if poly[i - 1] != poly[i]]
    for i, (a, b) in enumerate(edges):
        for c, d in edges[i + 2:len(edges) - (1 if i == 0 else 0)]:
            if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
                return True
    return False


def test_random_fans_keep_every_node_inside_one_clean_outline():
    """Fans of every width and ragged length, as gene trees make them. The rim is thinned to a few
    control points to be round, and that must cost nothing: every node stays inside its hull, and
    the outline never loops back over itself."""
    import random
    rng = random.Random(7)
    for _ in range(120):
        width = rng.uniform(0.05, 1.6)
        points = []
        for _ in range(rng.randint(3, 60)):
            a = rng.uniform(-width / 2, width / 2)
            r = rng.uniform(20, 300) * rng.choice((1, 1, 1, 0.3))
            points.append((r * math.cos(a), r * math.sin(a)))
        drawn = _hull_shape(points, (0.0, 0.0), 3.0)
        assert drawn is not None
        outline = drawn[1]
        assert all(_inside(x, y, outline) for x, y in points)
        assert not _crossing(outline)


def _past(q, poly) -> float:
    """How far ``q`` lies outside a convex polygon, 0 inside it."""
    if _inside(*q, poly):
        return 0.0
    best = math.inf
    for a, b in zip(poly, poly[1:] + poly[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = dx * dx + dy * dy
        s = 0.0 if length == 0 else max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / length))
        best = min(best, math.dist(q, (a[0] + dx * s, a[1] + dy * s)))
    return best


def test_a_hull_stays_close_to_its_branches():
    """#144: the round end used to swing far out past the branches where the outline turned a
    sharp corner, 107 px on these fans. Now it stands at most a few pixels past ``pad``."""
    import random
    rng = random.Random(11)
    for _ in range(150):
        width = rng.uniform(0.05, 1.6)
        points = []
        for _ in range(rng.randint(3, 80)):
            a = rng.uniform(-width / 2, width / 2)
            r = rng.uniform(20, 300) * rng.choice((1, 1, 1, 0.3))
            points.append((r * math.cos(a), r * math.sin(a)))
        outline = _hull_shape(points, (0.0, 0.0), 3.0)[1]
        grown = _hull([(0.0, 0.0)] + [(x + 3 * math.cos(k * math.pi / 32), y + 3 * math.sin(k * math.pi / 32))
                                      for x, y in points for k in range(64)])
        assert max(_past(q, grown) for q in outline) < 10.0


def test_a_leaf_that_covers_another_groups_tip_is_said():
    """A hull is the round outline of its group's branches. Laid out by hand with a foreign tip in
    the corner between two of the group's tips, it covers it — and the warning has to say so."""
    points = [(100.0, 0.0), (0.0, 100.0)]
    _, outline, _, _ = _hull_shape(points, (0.0, 0.0), 3.0)
    assert _inside(40.0, 40.0, outline)
    with pytest.warns(UserWarning, match=r"Leaves that cover tips of other groups: X 1\."):
        _warn([], {}, {}, {"X": 1})


def test_an_equal_angle_tree_has_no_covered_tips():
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        _figure().as_svg()
    assert not [w for w in said if "cover tips" in str(w.message)]


def test_one_layer_in_two_figures_draws_each_at_its_own_size():
    """The plan a layer makes — where the hulls are, where the names go — belongs to one drawing.
    Kept by ``id()`` of the canvas, it outlived the canvas: CPython hands a freed canvas's id to the
    next one, and a second figure using the same layer was drawn with the first one's positions."""
    layer = clades(_GROUPS)
    wrong = 0
    for size in (400, 900) * 60:
        fig = plot(loads(_NWK), layout="unrooted", style=Style(width=size, height=size)) + layer
        fresh = plot(loads(_NWK), layout="unrooted", style=Style(width=size, height=size)) + clades(_GROUPS)
        wrong += _svg(fig) != _svg(fresh)
    assert wrong == 0


def test_names_start_their_leaders_on_their_own_hull():
    long = {g: f"{g} group with a long descriptive name" for g in "ABCD"}
    svg = _svg(_figure(labels=long))
    rims = [pt for _, outline in _fans(svg) for pt in outline]
    leaders = re.findall(r'<path d="M(-?[\d.]+),(-?[\d.]+) L[^"]+" stroke="#9a9a9a"', svg)
    assert len(leaders) == 4
    for x, y in leaders:
        assert min(math.hypot(float(x) - a, float(y) - b) for a, b in rims) < 3.0


def test_a_name_never_sits_on_a_thin_hull():
    """A hull one branch wide can cross a name's box without any corner of the box, or any point
    of the hull, falling inside the other. Its edges are what cross."""
    box = (0.0, 0.0, 100.0, 12.0)
    sliver = [(40.0, -50.0), (44.0, -50.0), (44.0, 60.0), (40.0, 60.0)]
    assert _hits(box, [], [sliver])
    assert not _hits(box, [], [[(140.0, -50.0), (144.0, -50.0), (144.0, 60.0), (140.0, 60.0)]])


def test_leaves_go_under_the_branches():
    svg = _svg(_figure())
    assert svg.index(f'fill="{_LEAF}"') < svg.index('stroke="#333333"')


def test_most_of_a_group_gets_a_fan_and_the_strays_are_counted():
    groups = dict(_GROUPS, b1="A")                 # one A tip sits among the Bs
    with pytest.warns(UserWarning, match=r"Tips outside their group's hull: A 1"):
        svg = _figure(groups).as_svg()
    assert "A" in _texts(svg)


_BRACKET = "#8a8a8a"


def _brackets(svg):
    """Each bracket, as its three points: start, control, end."""
    return [[(float(a), float(b)) for a, b in re.findall(r"(-?[\d.]+),(-?[\d.]+)", d)]
            for d in re.findall(rf'<path d="(M[^"]+Q[^"]+)"[^>]*stroke="{_BRACKET}"', svg)]


def test_a_scattered_group_gets_no_fan_and_is_named_with_a_bracket():
    groups = dict(_GROUPS, a1="S", b1="S", c1="S", d1="S")
    with pytest.warns(UserWarning, match=r"too scattered.*named with a bracket.*S \(1 of 4"):
        svg = _figure(groups).as_svg()
    assert "S" in _texts(svg)
    assert len(_fans(svg)) == 4
    assert len(_brackets(svg)) == 1


def test_scattered_none_leaves_a_scattered_group_out():
    groups = dict(_GROUPS, a1="S", b1="S", c1="S", d1="S")
    with pytest.warns(UserWarning, match=r"too scattered.*get none"):
        svg = _figure(groups, scattered="none").as_svg()
    assert "S" not in _texts(svg) and not _brackets(svg)
    with pytest.raises(ValueError, match="scattered is 'bracket' or 'none'"):
        clades(groups, scattered="split")


def test_the_bracket_lies_just_past_its_piece_and_bows_outward():
    """B is four tips here and two in A's corner. Asked for 70%, it is scattered, and its bracket
    goes on the four: across them, past the furthest, curving away from them like ``(``."""
    groups = dict(_GROUPS, a1="B", a2="B")
    fig = _figure(groups, most=0.7)
    svg = _svg(fig)
    (start, control, end), = _brackets(svg)
    tips = _tips(fig)
    four = [tips[n] for n in ("b1", "b2", "b3", "b4")]
    root = (fig.geometry().nodes[0].x, fig.geometry().nodes[0].y)
    middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    reach = max(math.dist(root, p) for p in four)
    assert math.dist(root, middle) > reach                  # past the furthest of them
    assert math.dist(root, control) > math.dist(root, middle)   # bowed outward
    # wide enough to span them: each tip is within the bracket's sweep seen from the crown
    span = math.dist(start, end)
    assert span >= max(math.dist(p, q) for p in four for q in four) * 0.5
    # and the name's leader ends on it
    leaders = re.findall(r'<path d="M(-?[\d.]+),(-?[\d.]+) L[^"]+" stroke="#9a9a9a"', svg)
    pts = [(float(x), float(y)) for x, y in leaders]
    assert min(math.dist(p, (control[0] * 0.5 + middle[0] * 0.5, control[1] * 0.5 + middle[1] * 0.5))
               for p in pts) < 2.0


def test_a_leader_never_crosses_another_groups_hull():
    """A leader drawn across a hull reads as pointing at that group. Here the straight way out for
    the scattered group's long name crosses one; its name has to take another place."""
    groups = dict(_GROUPS, a1="S", b2="S", b3="S")
    labels = {g: g + " with a much longer name" for g in ("A", "B", "C", "D", "S")}
    fig = plot(loads(_NWK), layout="unrooted", style=Style(width=420, height=420))
    svg = _svg(fig + clades(groups, labels=labels))
    hulls = [outline for _, outline in _fans(svg)]
    leaders = [((float(a), float(b)), (float(c), float(d))) for a, b, c, d in re.findall(
        r'<path d="M(-?[\d.]+),(-?[\d.]+) L(-?[\d.]+),(-?[\d.]+)" stroke="#9a9a9a"', svg)]
    assert len(leaders) == 5
    for start, end in leaders:
        # each leader starts on its own hull's rim; any other hull it crosses is a fault
        others = [o for o in hulls if min(math.dist(start, q) for q in o) > 2]
        assert not any(_cuts(start, end, o) for o in others)


def test_most_decides_how_much_of_a_group_a_fan_needs():
    groups = dict(_GROUPS, a1="B", a2="B")         # B: 4 here plus 2 in A's corner — 4 of 6
    with pytest.warns(UserWarning, match="Tips outside"):
        svg = _figure(groups).as_svg()
    assert "B" in _texts(svg) and len(_fans(svg)) == 4 and not _brackets(svg)
    with pytest.warns(UserWarning, match="too scattered.*B"):
        svg = _figure(groups, most=0.7).as_svg()
    assert "B" in _texts(svg) and len(_fans(svg)) == 3 and len(_brackets(svg)) == 1


def test_a_group_of_one_tip_is_named_without_a_fan():
    groups = dict(_GROUPS, d4="Solo")
    with pytest.warns(UserWarning, match="Tips outside their group's hull: D 1"):
        svg = _figure(groups).as_svg()
    assert "Solo" in _texts(svg)
    assert len(_fans(svg)) == 4


def _name_boxes(svg, names):
    fs = _STYLE.font_size
    boxes = {}
    for m in re.finditer(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*text-anchor="(\w+)"[^>]*>([^<]*)<', svg):
        x, y, anchor, name = float(m.group(1)), float(m.group(2)), m.group(3), m.group(4)
        if name not in names:
            continue
        wide = text_width(name, family=_STYLE.font_family, size=fs)
        x0 = x if anchor == "start" else x - wide
        boxes[name] = (x0, y - fs / 2, x0 + wide, y + fs / 2)
    return boxes


def test_names_clear_the_tree_the_fans_and_each_other():
    """With no gap asked for, each name starts on its own fan's rim, so only the push clears it."""
    fig = _figure(gap=0.0)
    svg = _svg(fig)
    boxes = _name_boxes(svg, set("ABCD"))
    assert len(boxes) == 4
    hulls = [outline for _, outline in _fans(svg)]
    for x0, y0, x1, y1 in boxes.values():
        corners = [(x0, y0), (x1, y0), (x0, y1), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2)]
        assert not any(_inside(x, y, hull) for x, y in corners for hull in hulls)
        assert not any(x0 <= x <= x1 and y0 <= y <= y1 for hull in hulls for x, y in hull)
        assert not any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in _tips(fig).values())
    listed = list(boxes.values())
    for i, a in enumerate(listed):
        for b in listed[i + 1:]:
            assert not (a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3])


def test_each_name_has_a_leader_back_to_its_fan():
    svg = _svg(_figure())
    leaders = re.findall(r'<path d="M[^"]+" stroke="#9a9a9a"', svg)
    assert len(leaders) == 4


def test_names_stay_on_the_page():
    svg = _svg(_figure())
    width = float(re.search(r'<svg[^>]*width="([\d.]+)"', svg).group(1))
    for name, (x, _) in _texts(svg).items():
        if name in "ABCD":
            assert 0 <= x <= width


def test_labels_can_be_renamed_or_left_out():
    svg = _svg(_figure(labels={"A": "Alpha group"}))
    texts = _texts(svg)
    assert "Alpha group" in texts and not set("BCD") & set(texts)
    assert not set("ABCD") & set(_texts(_svg(_figure(labels=False))))


def test_a_palette_colours_some_fans_and_their_names():
    svg = _svg(_figure(palette={"C": "#D55E00"}))
    assert svg.count('fill="#D55E00"') >= 2
    assert re.search(r'fill="#D55E00"[^>]*>C</text>|>C</text>', svg)


def test_names_in_the_table_that_are_not_tips_are_said():
    with pytest.warns(UserWarning, match=r"1 name\(s\) in the table are not tips.*ghost"):
        _figure(dict(_GROUPS, ghost="A")).as_svg()


def test_a_table_that_names_no_tip_of_the_tree_raises():
    with pytest.raises(ValueError, match="no tip of this tree"):
        _svg(_figure({"x": "A"}))


def test_quiet_says_nothing():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        _figure(dict(_GROUPS, a1="S", b1="S", c1="S", d1="S"), quiet=True).as_svg()


def test_the_radial_layout_draws_fans_too():
    svg = _svg(_figure(layout="radial"))
    assert len(_fans(svg)) >= 3
    assert {"C", "D"} <= set(_texts(svg))


def test_a_rectangular_tree_gets_a_strip_not_a_fan():
    # the groups become bars beside the tips (#147), with no hull drawn behind the branches
    svg = _svg(_figure(layout="rectangular"))
    assert not re.search(r'<path[^>]*fill="#7E9CB8"', svg)
    assert re.search(r'<rect[^>]*fill="#7E9CB8"', svg)


def test_most_has_to_be_a_share():
    with pytest.raises(ValueError, match="most"):
        clades(_GROUPS, most=1.0)
