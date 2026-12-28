"""The radial seam: ``plot(start=, end=)`` reaches the layout, a ring stays open across a seam
widened on purpose, and a clade's wedge stops short of the tip across it (#122)."""

import math

import pytest

from phylustrator import Style
from phylustrator.render import Canvas
from phylustrator.trees import highlight_clade, loads, plot, ring
from phylustrator.trees.layers.tracks import seam_open

NWK = "(((a:1,b:1)Petals:1,(c:1,d:1)Stems:1)Plant:1,((e:1,f:1)Fins:1,g:2)Fish:1);"
BIG = "(" + ",".join(f"t{i}:1" for i in range(40)) + ");"


def _tip_angles(fig):
    geo = fig.geometry()
    root = next(n for n in geo.nodes if not n.is_leaf)       # the root comes first
    return [math.degrees(math.atan2(n.y - root.y, n.x - root.x)) % 360
            for n in geo.nodes if n.is_leaf]


def test_start_and_end_reach_the_layout():
    fig = plot(loads(BIG), layout="radial", start=30, end=300, style=Style(width=600, height=600))
    angles = sorted(_tip_angles(fig))
    assert angles[0] == pytest.approx(30, abs=0.5)
    assert angles[-1] == pytest.approx(300, abs=0.5)


def test_start_and_end_survive_adding_a_layer_and_a_new_style():
    fig = plot(loads(BIG), layout="radial", end=300) + ring({"t1": 1.0})
    assert (fig.start, fig.end) == (None, 300)
    assert fig.with_size(500, 500).end == 300


def test_start_and_end_are_for_the_radial_layout_only():
    with pytest.raises(ValueError, match="radial"):
        plot(loads(NWK), end=300)


@pytest.mark.parametrize("start,end", [(0, 0), (10, 5), (0, 360), (0, float("nan"))])
def test_a_span_that_leaves_no_seam_is_refused(start, end):
    with pytest.raises(ValueError, match="seam"):
        plot(loads(NWK), layout="radial", start=start, end=end)


def _ring_reach(monkeypatch, **kw):
    """How far round the circle the ring's sectors reach, in radians."""
    seen = []
    real = Canvas.raw_annulus_sector

    def spy(self, cx, cy, r0, r1, a0, a1, **k):
        seen.append((a0, a1))
        return real(self, cx, cy, r0, r1, a0, a1, **k)

    monkeypatch.setattr(Canvas, "raw_annulus_sector", spy)
    values = {f"t{i}": "x" if i < 20 else "y" for i in range(40)}
    (plot(loads(BIG), layout="radial", **kw) + ring(values)).as_svg()
    return max(a1 for _, a1 in seen) - min(a0 for a0, _ in seen)


def test_the_default_seam_keeps_the_ring_closed(monkeypatch):
    assert _ring_reach(monkeypatch) == pytest.approx(math.tau)


def test_a_widened_seam_leaves_the_ring_open(monkeypatch):
    reach = _ring_reach(monkeypatch, end=300)
    step = math.radians(300 / 39)
    assert reach == pytest.approx(math.radians(300) + step)


def test_a_seam_narrower_than_the_tip_spacing_stays_closed():
    tree = loads("(a:1,b:1,c:1,d:1);")
    fig = plot(tree, layout="radial", end=320)
    layout = fig._lay_out()
    angles = sorted(layout.angle[leaf] for leaf in tree.leaves)
    assert not seam_open(layout, angles)            # a 40-degree seam, tips 107 degrees apart


def test_a_wedge_stops_halfway_to_the_tip_across_the_seam():
    # a and g are the first and last tips, ten degrees apart across the seam
    fig = plot(loads(NWK), layout="radial") + highlight_clade("Petals")
    wedge = fig.clade_box("Petals")
    tips = {n.name: (n.x, n.y) for n in fig.geometry().nodes if n.is_leaf}
    g = math.atan2(tips["g"][1] - wedge.cy, tips["g"][0] - wedge.cx)
    g += math.tau * round((wedge.mid - g) / math.tau)
    assert not wedge.start <= g <= wedge.end
