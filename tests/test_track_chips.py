"""``tip_track`` chips: pushed along their own branch on an unrooted tree (#119), and recorded so a
group's name from ``clades`` does not land on them (#135)."""

from __future__ import annotations

import math
import random
import warnings

import pytest

from phylustrator import Style
from phylustrator.render import Canvas, text_width
from phylustrator.trees import clades, loads, plot, tip_track


def _random_tree(n, seed):
    """A random binary tree with tips ``t0…`` and internal nodes ``n0…``, as Newick."""
    rng = random.Random(seed)
    parts = [f"t{i}:{rng.uniform(0.2, 1.0):.3f}" for i in range(n)]
    k = 0
    while len(parts) > 1:
        i, j = sorted(rng.sample(range(len(parts)), 2))
        right, left = parts.pop(j), parts.pop(i)
        parts.append(f"({left},{right})n{k}:{rng.uniform(0.2, 1.0):.3f}")
        k += 1
    return loads(parts[0][: parts[0].rindex(":")] + ";")


def _record(monkeypatch, name):
    """Every call to a Canvas method, as its arguments."""
    seen = []
    original = getattr(Canvas, name)

    def spy(self, *args, **kw):
        seen.append((args, kw))
        return original(self, *args, **kw)

    monkeypatch.setattr(Canvas, name, spy)
    return seen


# --- #119: along the branch -----------------------------------------------------------------------

@pytest.mark.parametrize("daylight", [False, True])
def test_an_unrooted_chip_sits_on_past_its_tip_along_its_branch(monkeypatch, daylight):
    tree = _random_tree(60, seed=1)
    marks = _record(monkeypatch, "raw_marker")
    figure = (plot(tree, layout="unrooted", daylight=daylight, style=Style(width=900, height=900))
              + tip_track({lf.name: "a" for lf in tree.leaves}, palette={"a": "#00aa00"},
                          offset=6.0, shape="circle"))
    figure.as_svg()
    at = {n.name: (n.x, n.y) for n in figure.geometry().nodes}
    # one chip per tip, drawn in the order of the tips (a neighbour's chip can be nearer)
    chips = [args[:2] for args, _ in marks[-len(tree.leaves):]]
    for leaf, (cx, cy) in zip(tree.leaves, chips):
        tx, ty = at[leaf.name]
        px, py = at[leaf.parent.name]
        branch = math.atan2(ty - py, tx - px)
        push = math.atan2(cy - ty, cx - tx)
        off = abs(math.atan2(math.sin(push - branch), math.cos(push - branch)))
        assert math.degrees(off) < 1.0, f"{leaf.name}'s chip is {math.degrees(off):.0f} degrees off"
        assert math.dist((cx, cy), (tx, ty)) == pytest.approx(6.0, abs=0.01)


# --- #135: names clear the chips ------------------------------------------------------------------

def test_a_group_name_never_sits_on_a_chip(monkeypatch):
    tree = _random_tree(200, seed=4)
    names = [lf.name for lf in tree.leaves]
    groups = {n: f"Group {i * 8 // len(names)}" for i, n in enumerate(names)}
    values = {n: ("yes" if i % 3 else "no") for i, n in enumerate(names)}
    marks = _record(monkeypatch, "raw_marker")
    texts = _record(monkeypatch, "raw_text")
    style = Style(width=700, height=700, font_size=10)
    figure = plot(tree, layout="radial", style=style)
    for i in range(3):
        figure = figure + tip_track(values, palette={"yes": "#2f4858", "no": "#c9c3b8"},
                                    size=6, offset=6 + i * 8)
    figure = figure + clades(groups, quiet=True)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure.as_svg()
    chips = [(x - r, y - r, x + r, y + r)
             for (x, y, _, _, r), _ in marks[-3 * len(names):]]
    written = [(args, kw) for args, kw in texts if str(args[2]).startswith("Group ")][-8:]
    assert len(written) == 8
    for (x, y, text), kw in written:
        wide = text_width(text, family=style.label_family or style.font_family, size=kw["size"])
        x0 = x if kw["anchor"] == "start" else x - wide
        box = (x0, y - kw["size"] / 2, x0 + wide, y + kw["size"] / 2)
        assert not any(box[0] < c[2] and c[0] < box[2] and box[1] < c[3] and c[1] < box[3]
                       for c in chips), f"{text} sits on a chip"
