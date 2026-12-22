"""``time_marker`` on a turned tree (#123): the line crosses the tree at its depth whichever way it
grows. It used to treat the time as a page x, so three of the four orientations were wrong."""

from __future__ import annotations

import re

import pytest

from phylustrator import Style
from phylustrator.trees import loads, plot, time_marker

_TREE = "((A:1,B:1)n:1,C:2)r;"       # the root at depth 0, node n at depth 1
_LINE = re.compile(r'<path d="M([-\d.]+),([-\d.]+) L([-\d.]+),([-\d.]+)" stroke="#444444"')


@pytest.mark.parametrize("layout", ["rectangular", "diagonal"])
@pytest.mark.parametrize("orientation", ["right", "left", "up", "down"])
def test_the_line_sits_at_its_depth(layout, orientation):
    figure = plot(loads(_TREE), layout=layout, orientation=orientation) + time_marker(0.5)
    at = {n.name: (n.x, n.y) for n in figure.geometry().nodes if n.name}
    x0, y0, x1, y1 = (float(v) for v in _LINE.search(figure.as_svg()).groups())
    along = 0 if orientation in ("right", "left") else 1
    want = at["r"][along] + 0.5 * (at["n"][along] - at["r"][along])
    assert (x0, y0)[along] == pytest.approx(want) and (x1, y1)[along] == pytest.approx(want)
    across = 1 - along
    tips = [at[name][across] for name in "ABC"]
    ends = sorted(((x0, y0)[across], (x1, y1)[across]))
    assert ends[0] <= min(tips) and ends[1] >= max(tips), "and it crosses the whole tree"


@pytest.mark.parametrize("orientation", ["up", "down"])
def test_on_a_vertical_tree_the_label_goes_before_the_line(orientation):
    figure = (plot(loads(_TREE), orientation=orientation, style=Style(width=500, height=400))
              + time_marker(0.5, label="K-Pg"))
    svg = figure.as_svg()
    x0, y0, x1, y1 = (float(v) for v in _LINE.search(svg).groups())
    x, y = (float(v) for v in re.search(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*>K-Pg<', svg).groups())
    assert y == pytest.approx(y0), "level with the line"
    assert x < min(x0, x1), "before it, on the left"
    assert x > 0, "and on the page"
