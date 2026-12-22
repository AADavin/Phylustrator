"""Keys paint the page colour behind themselves (#137), and keys placed right make one column (#131)."""

from __future__ import annotations

import re
import warnings

import pytest

from phylustrator import Style
from phylustrator.trees import color_branches, colorbar, inset, legend, loads, note, plot, tip_track

_TREE = "((A:1,B:1):1,(C:1,D:1):1);"
_PAGE = "#faf9f5"


def _patches(svg):
    """The fill of every rectangle that is not the page itself."""
    return [fill for x, y, fill in re.findall(r'<rect x="([-\d.]+)" y="([-\d.]+)"[^>]*fill="([^"]+)"',
                                              svg) if (float(x), float(y)) != (0.0, 0.0)]


# --- #137: the page colour ------------------------------------------------------------------------

@pytest.mark.parametrize("key", [
    lambda figure: figure + legend("kind", entries={"x": "#2f4858", "y": "#e08050"}),
    lambda figure: (figure + color_branches({"A": 0.0, "B": 1.0, "C": 0.5, "D": 0.2})
                    + colorbar("rate")),
])
def test_a_key_paints_the_page_colour_behind_itself(key):
    svg = key(plot(loads(_TREE), style=Style(background=_PAGE))).as_svg()
    assert _PAGE in _patches(svg)
    assert "#ffffff" not in _patches(svg) and "white" not in _patches(svg)


def test_the_inset_square_is_the_page_colour():
    tree = loads("(((a:1,b:1):1,(c:1,d:1):1):1,((e:1,f:1):1,(g:1,h:1):1):1);")
    svg = (plot(tree, style=Style(width=600, height=400, background=_PAGE)) + inset()).as_svg()
    assert _PAGE in _patches(svg)


def test_a_transparent_page_keeps_a_white_patch():
    svg = (plot(loads(_TREE), style=Style(background=None))
           + legend("kind", entries={"x": "#2f4858"})).as_svg()
    assert "#ffffff" in _patches(svg)


# --- #131: one column on the right ----------------------------------------------------------------

def _title_x_y(svg, text):
    x, y = re.search(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*>' + text + "<", svg).groups()
    return float(x), float(y)


def _two_keys(dy=0.0, **kw):
    vals = {"A": "one", "B": "one", "C": "two", "D": "two"}
    return (plot(loads(_TREE))
            + tip_track(vals, palette={"one": "#507090", "two": "#e08050"})
            + legend("first", entries={"alpha": "#507090"}, loc="right")
            + legend("second", entries={"gamma": "#e08050"}, loc="right", dy=dy, **kw)).as_svg()


@pytest.mark.parametrize("dy", [0.0, 60.0])
def test_two_keys_on_the_right_share_a_left_edge(dy):
    svg = _two_keys(dy)
    (x1, y1), (x2, y2) = _title_x_y(svg, "first"), _title_x_y(svg, "second")
    assert x1 == pytest.approx(x2)
    assert y2 > y1 + 30 + dy, "the second goes under the first, then its own nudge"


def test_a_note_and_a_key_on_the_right_stack_too():
    svg = (plot(loads(_TREE)) + note("Note", loc="right")
           + legend("key", entries={"x": "#2f4858"}, loc="right")).as_svg()
    (xn, yn), (xk, yk) = _title_x_y(svg, "Note"), _title_x_y(svg, "key")
    assert xn == pytest.approx(xk) and yk > yn


def test_inset_beside_the_panel_says_it_is_ignored():
    with pytest.warns(UserWarning, match="inset"):
        legend("kind", entries={"x": "#2f4858"}, loc="right", inset=20)


def test_a_column_past_the_bottom_of_the_page_warns():
    many = {f"entry {i}": "#2f4858" for i in range(12)}
    figure = (plot(loads(_TREE), style=Style(width=500, height=240))
              + legend("first", entries=many, loc="right")
              + legend("second", entries=many, loc="right"))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        figure.as_svg()
    assert any("run off the bottom" in str(w.message) for w in caught)
