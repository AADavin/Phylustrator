"""ring(labels=True): names along the ray, and neighbouring names spread apart (#143)."""

from __future__ import annotations

import math
import random
import warnings

import pytest
from test_ring_seam import _random_tree

from phylustrator import Style
from phylustrator.render import Canvas
from phylustrator.trees import plot, ring
from phylustrator.trees.layers.tracks import _spread


def _crowded(n=1000, seed=3):
    tree = _random_tree(n, seed)
    names = [lf.name for lf in tree.leaves]
    rng = random.Random(seed)
    values, i, g = {}, 0, 0
    while i < len(names):
        size = rng.choice((4, 6, 8, 12, 20, 40))
        for name in names[i:i + size]:
            values[name] = f"group_{g:02d}"
        i += size
        g += 1
    return tree, values, g


def _draw(monkeypatch, tree, values, **kw):
    texts, lines = [], []
    for name, into in (("raw_text", texts), ("raw_line", lines)):
        original = getattr(Canvas, name)

        def spy(self, *args, _o=original, _into=into, **k):
            _into.append((args, k))
            return _o(self, *args, **k)
        monkeypatch.setattr(Canvas, name, spy)
    figure = plot(tree, layout="radial", style=Style(width=1000, height=1000))
    figure = figure + ring(values, width=14, labels=True, **kw)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        figure.as_svg()
    return texts, lines, [str(w.message) for w in caught]


def test_spread_keeps_order_and_clears_every_neighbour():
    rng = random.Random(1)
    want = sorted(rng.uniform(0, 1.0) for _ in range(30))
    spans = [(-0.02, 0.02)] * 30
    got = _spread(want, spans, 0.001)
    assert got is not None
    for a, b in zip(got, got[1:]):
        assert b - a >= 0.041 - 1e-9
    # centred where the names want to be, on average
    assert sum(got) / 30 == pytest.approx(sum(want) / 30, abs=1e-9)


def test_spread_leaves_names_that_already_clear_alone():
    want = [0.0, 1.0, 2.0, 3.0]
    assert _spread(want, [(-0.1, 0.1)] * 4, 0.01) == pytest.approx(want)


def test_spread_says_when_the_names_cannot_fit():
    assert _spread([0.1 * k for k in range(40)], [(-0.1, 0.1)] * 40, 0.0) is None


def test_radial_names_read_outward_and_never_upside_down(monkeypatch):
    tree, values, bands = _crowded()
    texts, _, said = _draw(monkeypatch, tree, values, label_orient="radial")
    names = [(a, k) for a, k in texts if str(a[2]).startswith("group_")][-bands:]
    assert len(names) == bands and not [w for w in said if "ring" in w]
    for _, k in names:
        assert -90 <= math.remainder(k["rotate"], 360) <= 90     # never upside down


def test_crowded_radial_names_are_spread_with_leaders(monkeypatch):
    tree, values, bands = _crowded()
    texts, lines, _ = _draw(monkeypatch, tree, values, label_orient="radial")
    names = [a for a, k in texts if str(a[2]).startswith("group_")][-bands:]
    xs = [a[0] for a in names]
    ys = [a[1] for a in names]
    centre = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)
    angles = sorted(math.atan2(y - centre[1], x - centre[0]) for x, y, _ in names)
    r = sum(math.dist(n[:2], centre) for n in names) / len(names)
    gaps = [(b - a) * r for a, b in zip(angles, angles[1:])]
    # a radial name takes about its font's height round the circle
    assert min(gaps) > 0.9 * Style().font_size * 0.95
    assert lines, "a moved name has a leader back to its band"


def test_names_that_cannot_fit_upright_warn(monkeypatch):
    tree, values, _ = _crowded(2000)
    _, _, said = _draw(monkeypatch, tree, values)
    assert any("do not fit round the ring" in w for w in said)


def test_a_few_names_are_written_where_they_were(monkeypatch):
    tree = _random_tree(200, 2)
    names = [lf.name for lf in tree.leaves]
    values = {n: f"g{i * 4 // len(names)}" for i, n in enumerate(names)}
    texts, lines, said = _draw(monkeypatch, tree, values)
    assert len([a for a, _ in texts if str(a[2]).startswith("g")]) >= 4
    assert not lines and not said


def test_label_orient_is_checked():
    with pytest.raises(ValueError, match="label_orient"):
        ring({}, labels=True, label_orient="sideways")
