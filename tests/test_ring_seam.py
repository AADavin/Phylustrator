"""``ring`` on a radial tree: closed across the seam (#140), and held by the page (#141).

The first and last arcs used to reach out by half the spacing to their inner neighbour, whatever
the size of the seam: with few tips they overlapped across it, and with many they left it open.
And the ring claimed its bounds only on the unrooted layout, so on a lopsided radial tree the page
was fitted to the tree and the ring ran off it.
"""

from __future__ import annotations

import math
import random
import re

import pytest

from phylustrator import Style
from phylustrator.render import Canvas
from phylustrator.trees import loads, plot, ring, title


def _random_tree(n, seed=1):
    """A random binary tree with ``n`` tips ``t0…``, as Newick, with no other library."""
    rng = random.Random(seed)
    parts = [f"t{i}:{rng.uniform(0.2, 1.0):.3f}" for i in range(n)]
    while len(parts) > 1:
        i, j = sorted(rng.sample(range(len(parts)), 2))
        right, left = parts.pop(j), parts.pop(i)
        parts.append(f"({left},{right}):{rng.uniform(0.2, 1.0):.3f}")
    return loads(parts[0][: parts[0].rindex(":")] + ";")


def _sectors(monkeypatch, figure):
    """Every sector of the finished ring, as (a0, a1, cx, cy, r_out), read where it is drawn.

    The figure draws itself a few times to fit its margins, and every tip here is coloured, so the
    finished ring is the last sector per tip."""
    drawn = []
    original = Canvas.raw_annulus_sector

    def record(self, cx, cy, r_in, r_out, a0, a1, **kw):
        drawn.append((a0, a1, cx, cy, r_out))
        return original(self, cx, cy, r_in, r_out, a0, a1, **kw)

    monkeypatch.setattr(Canvas, "raw_annulus_sector", record)
    figure.as_svg()
    return drawn[-len(figure.tree.leaves):]


def _ring(tree, layout="radial", style=None, **kw):
    values = {lf.name: ("A" if i % 2 else "B") for i, lf in enumerate(tree.leaves)}
    return (plot(tree, layout=layout, style=style or Style(width=600, height=600))
            + ring(values, palette={"A": "#1b9e77", "B": "#d95f02"}, **kw))


# --- #140: closed across the seam -----------------------------------------------------------------

@pytest.mark.parametrize("n", [3, 4, 8, 40, 300])
@pytest.mark.parametrize("layout", ["radial", "unrooted"])
def test_the_ring_goes_once_round_at_any_number_of_tips(monkeypatch, n, layout):
    """No hole at the seam with many tips, no overlap across it with few: one turn exactly."""
    sectors = _sectors(monkeypatch, _ring(_random_tree(n), layout=layout))
    assert len(sectors) == n
    assert all(a1 > a0 for a0, a1, *_ in sectors)
    assert sum(a1 - a0 for a0, a1, *_ in sectors) == pytest.approx(math.tau)
    ordered = sorted(sectors)
    for (_, end, *_), (start, *_) in zip(ordered, ordered[1:]):
        assert start == pytest.approx(end), "each sector starts where the one before it ends"
    assert ordered[-1][1] - ordered[0][0] == pytest.approx(math.tau), "and the last meets the first"


@pytest.mark.parametrize("n", [4, 40])
def test_the_end_arcs_meet_halfway_across_the_seam(monkeypatch, n):
    """The radial layout puts the tips over 0 to 350 degrees, so the seam's middle is at 355."""
    sectors = sorted(_sectors(monkeypatch, _ring(_random_tree(n))))
    first, last = sectors[0], sectors[-1]
    assert math.degrees(last[1]) % 360 == pytest.approx(355.0)
    assert math.degrees(first[0]) % 360 == pytest.approx(355.0)


def test_a_band_across_the_seam_is_named_once():
    """Forty tips, so the half-spacing is narrower than the seam: the old ring was open there."""
    tree = _random_tree(40)
    names = [lf.name for lf in tree.leaves]
    values = {name: ("one" if name in (names[0], names[-1]) else "two") for name in names}
    svg = (plot(tree, layout="radial", style=Style(width=600, height=600))
           + ring(values, palette={"one": "#2B64A8", "two": "#2E7D3A"}, labels=True)).as_svg()
    assert svg.count(">one</text>") == 1, "the first and last tips are one band now"
    assert svg.count(">two</text>") == 1


# --- #141: the page holds the ring ----------------------------------------------------------------

_LOPSIDED = "(((a:1,b:1):1,(c:1,d:1):1):1,((e:1,f:1):1,(g:1,h:6):1):1);"


def _outermost(sector, steps=64):
    a0, a1, cx, cy, r = sector
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / steps),
             cy + r * math.sin(a0 + (a1 - a0) * k / steps)) for k in range(steps + 1)]


@pytest.mark.parametrize("layout", ["radial", "unrooted"])
def test_a_lopsided_tree_s_ring_stays_on_the_page(monkeypatch, layout):
    side = 500
    sectors = _sectors(monkeypatch, _ring(loads(_LOPSIDED), layout=layout,
                                          style=Style(width=side, height=side)))
    assert sectors
    for sector in sectors:
        for x, y in _outermost(sector):
            assert -0.5 <= x <= side + 0.5 and -0.5 <= y <= side + 0.5, (x, y)


def test_a_ring_that_already_fits_leaves_the_page_alone(monkeypatch):
    """A claim only grows a margin the ring would cross, so a balanced tree is drawn as before."""
    tree = loads("(((a:1,b:1):1,(c:1,d:1):1):1,((e:1,f:1):1,(g:1,h:1):1):1);")
    style = Style(width=600, height=600)
    bare = plot(tree, layout="radial", style=style).geometry()
    ringed = _ring(tree, style=style, width=4, gap=2).geometry()
    assert [v for p in ringed.tips for v in (p.x, p.y)] == pytest.approx(
        [v for p in bare.tips for v in (p.x, p.y)])


def test_a_title_goes_above_the_ring_s_band_names():
    """The band at the top names itself above the ring, where the title used to land on it."""
    tree = loads(_LOPSIDED)
    values = {x: "Group A" if x in "abcd" else "Group B" for x in "abcdefgh"}
    style = Style(width=500, height=500)
    svg = (plot(tree, layout="radial", style=style)
           + ring(values, palette={"Group A": "#1b9e77", "Group B": "#d95f02"}, labels=True)
           + title("A lopsided tree")).as_svg()

    def height(name):
        return float(re.search(r'<text x="[-\d.]+" y="([-\d.]+)"[^>]*>' + name + "</text>", svg)[1])

    title_size, band_size = style.font_size * 1.4, style.font_size * 0.95
    assert height("A lopsided tree") + title_size / 2 <= height("Group B") - band_size / 2
    assert height("A lopsided tree") - title_size / 2 >= 0, "and the page still holds the title"
