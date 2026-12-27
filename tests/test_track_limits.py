"""``ring``, ``tip_track`` and ``rubberband`` take ``limits``, as ``color_branches`` does, so one
value keeps one colour across figures that hold different values (#156)."""

import re

import pytest

from phylustrator.color import map_values
from phylustrator.trees import colorbar, loads, plot, ring, rubberband, tip_track

TREE = "((a:1,b:1):1,(c:1,d:1):1);"
FULL = {"a": 0.0, "b": 0.4, "c": 0.8, "d": 1.0}
SUBSET = {"b": 0.4, "c": 0.8}
LAYERS = [(ring, "radial"), (tip_track, "rectangular"), (rubberband, "radial")]


def _colours(svg: str) -> set[str]:
    return {c.lower() for c in re.findall(r'(?:fill|stroke)="(#[0-9A-Fa-f]{6})"', svg)}


@pytest.mark.parametrize("layer,layout", LAYERS, ids=lambda x: getattr(x, "__name__", x))
def test_a_value_keeps_its_colour_in_a_figure_holding_fewer_values(layer, layout):
    expected, _ = map_values(FULL, limits=(0, 1))
    for values in (FULL, SUBSET):
        svg = (plot(loads(TREE), layout=layout) + layer(values, limits=(0, 1))).as_svg()
        for tip in values:
            assert expected[tip].lower() in _colours(svg), f"{tip} changed colour"


@pytest.mark.filterwarnings("ignore:colorbar")      # the tiny tree runs under the bar
@pytest.mark.parametrize("layer,layout", LAYERS, ids=lambda x: getattr(x, "__name__", x))
def test_the_colour_bar_follows_the_fixed_range(layer, layout):
    svg = (plot(loads(TREE), layout=layout) + layer(SUBSET, limits=(0, 1))
           + colorbar("value", labels=None)).as_svg()
    assert ">0.00<" in svg and ">1.00<" in svg


def test_without_limits_the_range_still_comes_from_the_values():
    """The ends of the subset take the end colours, as before."""
    lowest, _ = map_values({"x": 0.0, "y": 1.0})
    svg = (plot(loads(TREE)) + tip_track(SUBSET)).as_svg()
    assert lowest["x"].lower() in _colours(svg)


def test_labels_ignore_limits_and_keep_their_palette():
    palette = {"one": "#E69F00", "two": "#56B4E9"}
    svg = (plot(loads(TREE)) + tip_track({"a": "one", "b": "two"}, palette=palette,
                                         limits=(0, 1))).as_svg()
    assert {"#e69f00", "#56b4e9"} <= _colours(svg)
