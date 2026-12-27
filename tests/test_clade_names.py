"""Naming clades: ``highlight_clade(label=...)`` (#134), ``clade_box`` on a radial tree (#124) and
``clades`` beside a rectangular tree (#147)."""

import math
import re

import pytest

from phylustrator.trees import clades, highlight_clade, loads, plot, tip_labels
from phylustrator.trees.figure import CladeBox, CladeWedge
from phylustrator.trees.layers.clades import spread_line

NWK = "(((a:1,b:1)Petals:1,(c:1,d:1)Stems:1)Plant:1,((e:1,f:1)Fins:1,g:2)Fish:1);"
GROUPS = {"a": "red", "b": "red", "c": "blue", "d": "blue", "e": "green", "f": "green", "g": "blue"}


def _texts(svg):
    return {body: (float(x), float(y))
            for x, y, body in re.findall(r'<text x="(-?[\d.]+)" y="(-?[\d.]+)"[^>]*>([^<]+)</text>', svg)}


@pytest.mark.parametrize("orientation", ["right", "left"])
def test_a_highlighted_clade_is_named_past_the_tip_names(orientation):
    # the tip names are added after the shading, and the name still clears them
    fig = (plot(loads(NWK), orientation=orientation) + highlight_clade("Petals", label="the petals")
           + tip_labels())
    at = _texts(fig.as_svg())
    box = fig.clade_box("Petals")
    assert box.y0 < at["the petals"][1] < box.y1
    if orientation == "right":
        assert at["the petals"][0] > at["a"][0] + 8
    else:
        assert at["the petals"][0] < at["a"][0] - 8


def test_without_a_label_nothing_is_written():
    svg = (plot(loads(NWK)) + highlight_clade("Petals")).as_svg()
    assert "<text" not in svg


def test_clade_box_gives_the_wedge_on_a_radial_tree():
    # Stems, away from the seam where the first and last tips meet
    fig = plot(loads(NWK), layout="radial") + highlight_clade("Stems")
    wedge = fig.clade_box("Stems")
    assert isinstance(wedge, CladeWedge)
    tips = {n.name: (n.x, n.y) for n in fig.geometry().nodes if n.is_leaf}
    for name in "cd":
        x, y = tips[name]
        r = math.hypot(x - wedge.cx, y - wedge.cy)
        a = math.atan2(y - wedge.cy, x - wedge.cx)
        a += math.tau * round((wedge.mid - a) / math.tau)
        assert wedge.r0 < r < wedge.r1
        assert wedge.start < a < wedge.end
    for name in "abefg":
        x, y = tips[name]
        a = math.atan2(y - wedge.cy, x - wedge.cx)
        a += math.tau * round((wedge.mid - a) / math.tau)
        assert not wedge.start < a < wedge.end


def test_clade_box_is_still_a_box_on_a_rectangular_tree():
    assert isinstance((plot(loads(NWK)) + highlight_clade("Petals")).clade_box("Petals"), CladeBox)


def test_a_wedge_is_named_outside_the_tip_names():
    fig = plot(loads(NWK), layout="radial") + highlight_clade("Fish", label="the fish") + tip_labels()
    at = _texts(fig.as_svg())
    wedge = fig.clade_box("Fish")
    r_name = math.dist(at["the fish"], (wedge.cx, wedge.cy))
    assert r_name > max(math.dist(at[t], (wedge.cx, wedge.cy)) for t in "efg") + 5


def test_the_unrooted_layout_refuses_both():
    fig = plot(loads(NWK), layout="unrooted") + highlight_clade("Petals", label="x")
    with pytest.raises(ValueError, match="clades"):
        fig.as_svg()
    with pytest.raises(ValueError):
        fig.clade_box("Petals")


def test_clades_draws_a_strip_beside_a_rectangular_tree():
    pal = {"red": "#d62728", "blue": "#1f77b4", "green": "#2ca02c"}
    svg = (plot(loads(NWK)) + tip_labels() + clades(GROUPS, palette=pal)).as_svg()
    # one bar per run: red, blue, green, then blue again for g
    bars = re.findall(r'<rect[^>]*fill="(#[0-9a-f]{6})"', svg)
    assert sorted(bars) == sorted(["#d62728", "#1f77b4", "#2ca02c", "#1f77b4"])
    names = re.findall(r">(red|blue|green)<", svg)
    assert sorted(names) == ["blue", "green", "red"]            # each group named once
    at = _texts(svg)
    assert at["blue"][1] == pytest.approx((at["c"][1] + at["d"][1]) / 2)   # at its largest run
    assert at["blue"][0] > at["c"][0] + 8


def test_clades_on_a_rectangular_tree_can_leave_the_names_out():
    svg = (plot(loads(NWK)) + clades(GROUPS, labels=False)).as_svg()
    assert not re.findall(r">(red|blue|green)<", svg)


def test_clades_refuses_a_tree_growing_down():
    with pytest.raises(ValueError, match="right or left"):
        (plot(loads(NWK), orientation="down") + clades(GROUPS)).as_svg()


def test_crowded_names_are_moved_apart_in_order():
    out = spread_line([10.0, 11.0, 12.0, 50.0], [3.0] * 4, 1.0)
    assert out[3] == 50.0
    assert out[0] < out[1] < out[2]
    assert all(b - a >= 7.0 - 1e-9 for a, b in zip(out, out[1:3]))
    assert sum(out[:3]) / 3 == pytest.approx(11.0)
