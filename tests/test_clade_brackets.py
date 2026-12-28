"""``clades(shape="bracket")`` marks every group with a bracket past its tips, an arc on a radial
tree, instead of a hull behind its branches (#136)."""

import math
import re
import warnings

import pytest

from phylustrator import Style
from phylustrator.trees import clades, loads, plot, tip_track

NWK = "(((a:1,b:1):1,(c:1,d:1):1):1,((e:1,f:1):1,(g:1,h:1):1):1);"
GROUPS = {"a": "A", "b": "A", "c": "C", "d": "C", "e": "E", "f": "E"}
STYLE = Style(width=600, height=600)


def _svg(fig):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return fig.as_svg()


def test_brackets_replace_the_hulls():
    svg = _svg(plot(loads(NWK), layout="radial", style=STYLE)
               + clades(GROUPS, shape="bracket", bracket_color="#ff00aa"))
    assert not re.search(r'<path[^>]*fill="#7E9CB8"', svg)            # no hull
    arcs = re.findall(r'<path d="M[^"]* A[^"]*"[^>]*stroke="#ff00aa"', svg)
    assert len(arcs) == 3
    assert sorted(re.findall(r">([ACE])<", svg)) == ["A", "C", "E"]


def test_the_leaf_shape_is_still_the_default():
    svg = _svg(plot(loads(NWK), layout="radial", style=STYLE) + clades(GROUPS))
    assert re.search(r'<path[^>]*fill="#7E9CB8"', svg)


def test_a_bracket_stands_outside_a_ring_added_before_it():
    base = (plot(loads(NWK), layout="radial", style=STYLE)
            + tip_track({t: 1.0 for t in "abcdefgh"}, size=14))
    fig = base + clades(GROUPS, shape="bracket", bracket_color="#ff00aa")
    radius = float(re.search(r'<path d="M[^"]* A([\d.]+),', _svg(fig)).group(1))
    root = next(n for n in fig.geometry().nodes if not n.is_leaf)
    # the chips' boxes, on the page the figure with the brackets is drawn on
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        boxes = base._draw_on(fig._fitted_style()).obstacles()
    corners = [(x, y) for x0, y0, x1, y1 in boxes for x in (x0, x1) for y in (y0, y1)]
    assert radius > max(math.hypot(x - root.x, y - root.y) for x, y in corners) + 3


def test_an_unknown_shape_is_refused():
    with pytest.raises(ValueError, match="shape"):
        clades(GROUPS, shape="box")
