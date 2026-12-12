"""#115: ``tip_track`` naming its ring on a round layout.

The chips were drawn and the ``label`` was thrown away with a warning, so two or more concentric
tracks could not be told apart from the figure itself. A key names the colours, not the rings.
"""

from __future__ import annotations

import math
import re
import warnings

import pytest

from phylustrator import Style
from phylustrator.render import label_box, text_width
from phylustrator.trees import loads, plot, tip_track
from phylustrator.trees.layers.tracks import _gap, _gaps

_NWK = "(((A:1,B:1):1,(C:1,D:1):1):1,((E:1,F:1):1,(G:1,H:1):1):1)root;"
_TIPS = list("ABCDEFGH")
_ONE = {n: ("yes" if i % 2 else "no") for i, n in enumerate(_TIPS)}
_TWO = {n: ("high" if i < 4 else "low") for i, n in enumerate(_TIPS)}
_PAL_ONE = {"yes": "#B5413F", "no": "#EDEBE6"}
_PAL_TWO = {"high": "#2B64A8", "low": "#5E7A8C"}


def _figure(kind="radial"):
    """Short names on a roomy page, so nothing but the test below has to overrun its seam."""
    return (plot(loads(_NWK), layout=kind, style=Style(width=620, height=620))
            + tip_track(_ONE, palette=_PAL_ONE, label="wet", offset=8)
            + tip_track(_TWO, palette=_PAL_TWO, label="warm", offset=22))


def _centre(figure):
    """Where the tree's origin lands: the root of a round layout is its centre."""
    root = next(n for n in figure.geometry().nodes if n.name == "root")
    return root.x, root.y


_TEXT = re.compile(r'<text x="([-\d.]+)" y="([-\d.]+)"([^>]*)>([^<]*)</text>')


def _headers(svg, *names):
    """Each named track's header, as (x, y, rotation, anchor). Defaults to this file's two."""
    wanted = set(names) or {"wet", "warm"}
    out = {}
    for x, y, rest, text in _TEXT.findall(svg):
        if text in wanted:
            turn = re.search(r"rotate\(([-\d.]+)", rest)
            anchor = re.search(r'text-anchor="(\w+)"', rest)
            out[text] = (float(x), float(y), float(turn.group(1)) if turn else 0.0,
                         anchor.group(1) if anchor else "start")
    return out


_RECT = re.compile(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)"'
                   r'[^>]*fill="(#[0-9A-Fa-f]{6})"')


def _chips(svg):
    """Every chip, as the box it covers. By fill, so the page's own backdrop is left out."""
    inks = {c.upper() for c in list(_PAL_ONE.values()) + list(_PAL_TWO.values())}
    return [(float(x), float(y), float(x) + float(w), float(y) + float(h))
            for x, y, w, h, fill in _RECT.findall(svg) if fill.upper() in inks]


def _angle(point, centre):
    return math.atan2(point[1] - centre[1], point[0] - centre[0]) % (2 * math.pi)


# --- it is drawn at all ---------------------------------------------------------------------------

def test_a_radial_track_is_named_without_a_warning():
    """It used to be dropped, with a warning saying so, which left two rings indistinguishable."""
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        svg = _figure().as_svg()
    assert set(_headers(svg)) == {"wet", "warm"}


@pytest.mark.parametrize("kind", ["radial", "unrooted"])
def test_both_round_layouts_name_their_rings(kind):
    assert len(_headers(_figure(kind).as_svg())) == 2


# --- where it goes --------------------------------------------------------------------------------

def test_the_rings_are_named_from_the_inside_out():
    """Two tracks at two offsets are two rings, each named at its own radius — which is the whole
    point: a key would name the two colours and leave the rings unidentified."""
    figure = _figure()
    cx, cy = _centre(figure)
    spots = _headers(figure.as_svg())
    inner = math.hypot(*(v - c for v, c in zip(spots["wet"][:2], (cx, cy))))
    outer = math.hypot(*(v - c for v, c in zip(spots["warm"][:2], (cx, cy))))
    assert inner < outer, "the inner ring's name sits inside the outer ring's"
    assert outer - inner > 10, "far enough apart to read as two"


def test_the_name_goes_in_the_seam():
    """A radial tree spreads its tips over 0-350 degrees, so the last ten are empty. The header
    goes there: the same wedge whatever the tree, which is what a reader can rely on."""
    figure = _figure()
    cx, cy = _centre(figure)
    tips = {t.name: _angle((t.x, t.y), (cx, cy)) for t in figure.geometry().tips}
    span = (tips["A"] - tips["H"]) % (2 * math.pi)      # the seam: past the last tip, up to the first
    for name, (x, y, _, _) in _headers(figure.as_svg()).items():
        here = (_angle((x, y), (cx, cy)) - tips["H"]) % (2 * math.pi)
        assert 0 < here <= span, f"{name} is not in the seam"


def test_a_name_that_fits_the_seam_covers_no_chip():
    """It starts past the chip the seam begins at, by that chip's own half-width, and a short name
    on a roomy page ends before the chip on the other side."""
    figure = (plot(loads(_NWK), layout="radial", style=Style(width=620, height=620))
              + tip_track(_ONE, palette=_PAL_ONE, label="wet", offset=8))
    svg = figure.as_svg()
    (x, y, turn, anchor), = _headers(svg, "wet").values()
    box = label_box(x, y, text_width("wet", family="Helvetica", size=12.0), 12.0,
                    anchor=anchor, rotate=turn)
    for chip in _chips(svg):
        apart = (box[0] > chip[2] or chip[0] > box[2] or box[1] > chip[3] or chip[1] > box[3])
        assert apart, "the name is written over a chip"


def test_a_name_too_long_for_the_seam_says_so():
    """The seam is a fixed ten degrees, which is 30 to 85 px across the usual page sizes. A longer
    name runs on over the chips past it, and the figure says so rather than quietly covering
    them — ``plot`` has no way to widen the seam, so the advice has to be advice that works."""
    figure = (plot(loads(_NWK), layout="radial", style=Style(width=480, height=480))
              + tip_track(_ONE, palette=_PAL_ONE, label="habitat", offset=8)
              + tip_track(_TWO, palette=_PAL_TWO, label="genome size", offset=22))
    with pytest.warns(UserWarning, match="runs .* px over the chips") as caught:
        figure.as_svg()
    said = [str(w.message) for w in caught]
    assert any("genome size" in m for m in said) and any("habitat" in m for m in said)
    assert all("label_at=" in m and "larger" in m for m in said)


def test_label_at_puts_it_where_it_is_asked_to():
    figure = (plot(loads(_NWK), layout="radial", style=Style(width=480, height=480))
              + tip_track(_ONE, palette=_PAL_ONE, label="habitat", offset=8, label_at=0.0))
    cx, cy = _centre(figure)
    x, y, _, _ = _headers(figure.as_svg(), "habitat")["habitat"]
    assert abs(y - cy) < 0.5 and x > cx, "zero degrees is three o'clock"


# --- how it is turned -----------------------------------------------------------------------------

def test_the_name_runs_round_with_its_ring():
    """A ring is about one chip wide, so a name written across it runs over its neighbour at once.
    It is turned to follow the ring, the way a column's header is turned to follow the column."""
    figure = _figure()
    cx, cy = _centre(figure)
    for name, (x, y, turn, _) in _headers(figure.as_svg()).items():
        along = math.degrees(_angle((x, y), (cx, cy))) + 90.0     # the ring's own direction here
        off = abs((turn - along + 180.0) % 360.0 - 180.0)
        assert min(off, abs(off - 180.0)) < 1.0, f"{name} does not follow its ring"


@pytest.mark.parametrize("at", [0.0, 60.0, 120.0, 190.0, 250.0, 300.0])
def test_it_is_never_written_upside_down(at):
    figure = (plot(loads(_NWK), layout="radial", style=Style(width=520, height=520))
              + tip_track(_ONE, palette=_PAL_ONE, label="habitat", offset=8, label_at=at))
    _, _, turn, _ = _headers(figure.as_svg(), "habitat")["habitat"]
    assert -90.0 <= turn <= 90.0, "past upright it is anchored at the other end instead"


def test_label_angle_zero_writes_it_flat_and_away_from_the_tree():
    figure = (plot(loads(_NWK), layout="radial", style=Style(width=480, height=480))
              + tip_track(_ONE, palette=_PAL_ONE, label="habitat", offset=8,
                          label_angle=0.0, label_at=170.0))
    cx, _ = _centre(figure)
    x, _, turn, anchor = _headers(figure.as_svg(), "habitat")["habitat"]
    assert turn == 0.0
    assert x < cx and anchor == "end", "on the left it has to grow leftward to clear the tree"


# --- the page -------------------------------------------------------------------------------------

def test_the_name_is_given_room_on_the_page():
    """It claims its box like any other label, so the automatic margin makes room for it (#89)."""
    figure = (plot(loads(_NWK), layout="radial", style=Style(width=320, height=320))
              + tip_track(_ONE, palette=_PAL_ONE, label="a rather long trait name", offset=8,
                          label_at=0.0))
    width, height = figure.geometry().size
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        svg = figure.as_svg()
    x, y, _, _ = _headers(svg, "a rather long trait name")["a rather long trait name"]
    assert 0 < x < width and 0 < y < height


# --- which wedge ------------------------------------------------------------------------------------

def test_a_radial_tree_takes_its_seam_over_a_wider_gap():
    """Eight tips over 350 degrees leave 50-degree gaps and a 10-degree seam. The seam still wins:
    the wide gaps are all the same width, so the widest is whichever the sort put first, and the
    header would jump on adding a tip."""
    spots = [math.radians(a) for a in (0, 50, 100, 150, 200, 250, 300, 350)]
    start, width = _gap(spots, "radial")
    assert start == pytest.approx(math.radians(350))
    assert round(math.degrees(width)) == 10
    widest = max(_gaps(spots), key=lambda g: g[1])
    assert round(math.degrees(widest[1])) == 50, "and it is not the widest, which is 50 wide"


def test_an_unrooted_tree_takes_the_widest_gap_it_has():
    """Nothing orders an unrooted tree's tips around the circle, so there is no seam to take."""
    spots = [math.radians(a) for a in (0, 20, 40, 300, 320)]
    start, width = _gap(spots, "unrooted")
    assert start == pytest.approx(math.radians(40))
    assert round(math.degrees(width)) == 260
