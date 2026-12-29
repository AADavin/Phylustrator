"""plot(layout="radial", inner=...) draws the root on a circle, and depths keep counting from it
(#125)."""

import math

import pytest

from phylustrator import Style
from phylustrator.render import Canvas
from phylustrator.trees import highlight_clade, loads, plot, time_marker

NWK = "((a:1,b:1)left:0.03,(c:1,d:1)right:0.03)root;"
STYLE = Style(width=500, height=500)


def _by_name(tree):
    return {n.name: n for n in tree.walk()}


def test_inner_moves_the_root_onto_a_circle():
    tree = loads(NWK)
    layout = plot(tree, layout="radial", inner=0.5, style=STYLE)._lay_out()
    nodes = _by_name(tree)
    assert math.hypot(*layout.coords[nodes["root"]]) == pytest.approx(0.5 * 1.03)
    assert math.hypot(*layout.coords[nodes["a"]]) == pytest.approx(1.5 * 1.03)
    # depths still count from the root
    assert layout.depth(nodes["root"]) == pytest.approx(0.0)
    assert layout.depth(nodes["a"]) == pytest.approx(1.03)


def test_no_inner_keeps_the_root_at_the_centre():
    tree = loads(NWK)
    layout = plot(tree, layout="radial", style=STYLE)._lay_out()
    assert layout.coords[_by_name(tree)["root"]] == pytest.approx((0.0, 0.0))
    assert layout.inner == 0.0


def test_inner_survives_adding_layers_and_resizing():
    fig = plot(loads(NWK), layout="radial", inner=0.4, style=STYLE)
    assert (fig + time_marker(0.5)).inner == 0.4
    assert fig.with_size(300, 300).inner == 0.4


def test_inner_is_for_radial_trees_only():
    with pytest.raises(ValueError, match="radial"):
        plot(loads(NWK), layout="rectangular", inner=0.3)


@pytest.mark.parametrize("bad", [-0.1, float("nan"), float("inf")])
def test_inner_must_be_a_finite_proportion(bad):
    with pytest.raises(ValueError, match="proportion"):
        plot(loads(NWK), layout="radial", inner=bad)


def test_a_time_marker_sits_at_its_depth_past_the_circle(monkeypatch):
    radii = []
    real = Canvas.data_ring

    def spy(self, r, *args, **kwargs):
        radii.append(r)
        return real(self, r, *args, **kwargs)

    monkeypatch.setattr(Canvas, "data_ring", spy)
    plot(loads(NWK), layout="radial", inner=0.5, style=STYLE).__add__(time_marker(0.5)).as_svg()
    assert radii and all(r == pytest.approx(0.5 + 0.5 * 1.03) for r in radii)


def test_a_highlight_start_is_a_depth_past_the_circle(monkeypatch):
    seen = []
    real = Canvas.raw_annulus_sector

    def spy(self, cx, cy, r_in, *args, **kwargs):
        seen.append((self, cx, r_in))
        return real(self, cx, cy, r_in, *args, **kwargs)

    monkeypatch.setattr(Canvas, "raw_annulus_sector", spy)
    fig = plot(loads(NWK), layout="radial", inner=0.5, style=STYLE) + highlight_clade(
        "left", start=0.5)
    fig.as_svg()
    canvas, cx, r_in = seen[-1]
    assert r_in == pytest.approx(abs(canvas.px(0.5 + 0.5 * 1.03) - cx))


def test_a_node_interval_runs_between_its_depths_past_the_circle(monkeypatch):
    from phylustrator.trees import node_intervals

    lines = []
    real = Canvas.line

    def spy(self, x0, y0, x1, y1, *args, **kwargs):
        lines.append((math.hypot(x0, y0), math.hypot(x1, y1)))
        return real(self, x0, y0, x1, y1, *args, **kwargs)

    fig = plot(loads(NWK), layout="radial", inner=0.5, style=STYLE) + node_intervals(
        {"left": (0.01, 0.05)})
    monkeypatch.setattr(Canvas, "line", spy)
    fig.as_svg()
    hole = 0.5 * 1.03
    assert any(r0 == pytest.approx(0.01 + hole) and r1 == pytest.approx(0.05 + hole)
               for r0, r1 in lines)
