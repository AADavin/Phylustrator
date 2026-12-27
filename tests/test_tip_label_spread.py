"""``tip_labels(spread=True)`` moves the names of neighbouring tips apart round a radial tree
(#152)."""

import math
import re
import warnings

import pytest

from phylustrator import Style
from phylustrator.trees import loads, plot, tip_labels

STYLE = Style(width=800, height=800, margin=120)


def _fan(n=300):
    return loads("(" + ",".join(f"t{i}:1" for i in range(n)) + ");")


def _names(svg):
    """``{text: (x, y)}`` of each name's anchor."""
    out = {}
    for x, y, body in re.findall(r'<text x="(-?[\d.]+)" y="(-?[\d.]+)"[^>]*>([^<]+)</text>', svg):
        out[body] = (float(x), float(y))
    return out


def _gaps(points):
    """The distance between each name and the next one round the circle."""
    centre = (STYLE.width / 2, STYLE.height / 2)
    ordered = sorted(points, key=lambda p: math.atan2(p[1] - centre[1], p[0] - centre[0]))
    return [math.dist(a, b) for a, b in zip(ordered, ordered[1:])]


def _draw(values, **kw):
    fig = plot(_fan(), layout="radial", style=STYLE) + tip_labels(values=values, size=11, **kw)
    return fig.as_svg()


def test_neighbouring_names_are_moved_apart():
    values = {f"t{i}": f"gene{i}" for i in range(40, 52)}
    crowded = _gaps(_names(_draw(values)).values())
    spread = _gaps(_names(_draw(values, spread=True)).values())
    assert min(crowded) < 11 * 0.8              # one line of text apart, at most, without it
    assert min(spread) >= 11 * 1.1


def test_a_name_with_room_stays_where_it_was():
    values = {"t10": "alone", "t150": "far", "t40": "a", "t41": "b"}
    plain, spread = _names(_draw(values)), _names(_draw(values, spread=True))
    assert spread["alone"] == pytest.approx(plain["alone"])
    assert spread["far"] == pytest.approx(plain["far"])
    assert spread["a"] != pytest.approx(plain["a"])


def test_a_moved_name_keeps_a_leader_to_its_tip():
    values = {"t40": "a", "t41": "b"}
    plain = _draw(values, leader_color="#ff00aa")
    spread = _draw(values, spread=True, leader_color="#ff00aa")
    assert "#ff00aa" not in plain
    assert spread.count('stroke="#ff00aa"') == 2


def test_too_many_names_warn_and_stay_put():
    values = {f"t{i}": f"gene{i}" for i in range(300)}
    with pytest.warns(UserWarning, match="do not fit"):
        spread = _names(_draw(values, spread=True))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert spread == _names(_draw(values))


def test_spread_is_refused_off_the_radial_layout():
    with pytest.raises(ValueError, match="radial"):
        (plot(_fan(10), layout="unrooted") + tip_labels(spread=True)).as_svg()
