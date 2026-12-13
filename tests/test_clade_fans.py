"""``clades``: named groups of tips shaded as fans and named outside the tree.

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
from phylustrator.trees.layers.groups import _fan, _hull, _inside, _rounded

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


def _fans(svg):
    """Each fan, as its list of outlines: every ``<g opacity>`` group of filled paths."""
    out = []
    for body in re.findall(r'<g opacity="[\d.]+">(.*?)</g>', svg, re.S):
        pieces = []
        for d in re.findall(r'<path d="([^"]+)"', body):
            nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", d)]
            pieces.append(list(zip(nums[::2], nums[1::2])))
        out.append(pieces)
    return out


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
    for fan in _fans(svg):
        inside = {name for name, (x, y) in tips.items() if any(_inside(x, y, p) for p in fan)}
        assert len({_GROUPS[n] for n in inside}) == 1


def test_a_fan_gives_up_a_neighbour_lying_across_its_open_side():
    """Seen from one group's crown, another group's branch can lie inside the convex outline of the
    first group's own branches. The fan has to hug its branches there instead of covering it.

    Laid out by hand: X's crown at the origin with its two tips along the axes, and a foreign tip y
    in the corner between them."""
    tree = loads("((x1:1,x2:1)X:1,y:1)r;")
    node = {n.name: n for n in tree.walk()}
    where = {"X": (0.0, 0.0), "x1": (100.0, 0.0), "x2": (0.0, 100.0), "y": (40.0, 40.0),
             "r": (-80.0, -20.0)}
    px = {id(node[k]): v for k, v in where.items()}
    plain = _rounded(_hull([where["X"], where["x1"], where["x2"]]), 6.0)
    assert _inside(40.0, 40.0, plain)              # the convex outline would cover y
    pieces, _, _ = _fan(tree, node["X"], node["r"], px, 6.0)
    assert not any(_inside(40.0, 40.0, piece) for piece in pieces)
    for tip in ("x1", "x2"):                        # and X's own tips are still shaded
        assert any(_inside(*where[tip], piece) for piece in pieces)


def test_fans_go_under_the_branches():
    svg = _svg(_figure())
    assert svg.index("<g opacity") < svg.index('stroke="#333333"')


def test_most_of_a_group_gets_a_fan_and_the_strays_are_counted():
    groups = dict(_GROUPS, b1="A")                 # one A tip sits among the Bs
    with pytest.warns(UserWarning, match=r"Tips outside their group's fan: A 1"):
        svg = _figure(groups).as_svg()
    assert "A" in _texts(svg)


def test_a_scattered_group_gets_no_fan_and_is_named():
    groups = dict(_GROUPS, a1="S", b1="S", c1="S", d1="S")
    with pytest.warns(UserWarning, match=r"too scattered.*S \(1 of 4"):
        svg = _figure(groups).as_svg()
    assert "S" not in _texts(svg)
    assert len(_fans(svg)) == 4


def test_most_decides_how_much_of_a_group_a_fan_needs():
    groups = dict(_GROUPS, a1="B", a2="B")         # B: 4 here plus 2 in A's corner — 4 of 6
    with pytest.warns(UserWarning, match="Tips outside"):
        assert "B" in _texts(_figure(groups).as_svg())
    with pytest.warns(UserWarning, match="too scattered.*B"):
        assert "B" not in _texts(_figure(groups, most=0.7).as_svg())


def test_a_group_of_one_tip_is_named_without_a_fan():
    groups = dict(_GROUPS, d4="Solo")
    with pytest.warns(UserWarning, match="Tips outside their group's fan: D 1"):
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
    fans = [piece for fan in _fans(svg) for piece in fan]
    for x0, y0, x1, y1 in boxes.values():
        corners = [(x0, y0), (x1, y0), (x0, y1), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2)]
        assert not any(_inside(x, y, piece) for x, y in corners for piece in fans)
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


def test_a_rectangular_tree_is_sent_to_highlight_clade():
    with pytest.raises(ValueError, match="highlight_clade"):
        _svg(_figure(layout="rectangular"))


def test_most_has_to_be_a_share():
    with pytest.raises(ValueError, match="most"):
        clades(_GROUPS, most=1.0)


def test_the_fan_opens_from_the_groups_crown():
    """The fan's narrow end sits on the group's own crown, not out among the tips."""
    fig = _figure()
    nodes = {id(n): n for n in fig.geometry().nodes}
    tips = _tips(fig)
    svg = _svg(fig)
    for fan in _fans(svg):
        inside = [tips[n] for n in tips if any(_inside(*tips[n], p) for p in fan)]
        cx = sum(x for x, _ in inside) / len(inside)
        cy = sum(y for _, y in inside) / len(inside)
        points = [pt for piece in fan for pt in piece]
        nearest_centre = min(math.hypot(x - 320, y - 320) for x, y in points)
        assert nearest_centre < math.hypot(cx - 320, cy - 320)
    assert nodes
