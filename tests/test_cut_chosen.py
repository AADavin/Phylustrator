"""plot(cut={node: length}): shorten chosen branches only (#145)."""

from __future__ import annotations

import pytest

from phylustrator.render import Canvas
from phylustrator.trees import loads, plot

NWK = "((A:0.3,B:1.2)X:2.0,(C:0.3,D:0.3)Y:2.0)R;"


@pytest.mark.parametrize("layout", ["rectangular", "radial", "unrooted"])
def test_only_the_named_branches_are_shortened(layout):
    lay = plot(loads(NWK), layout=layout, cut={"X": 0.3, "Y": 0.3})._lay_out()
    assert {n.name for n in lay.cut_at} == {"X", "Y"}          # B keeps its true 1.2


def test_the_drawn_depths_follow_the_chosen_lengths():
    lay = plot(loads(NWK), cut={"X": 0.3})._lay_out()
    depth = {n.name: lay.depths[n] for n in lay.coords} if lay.depths else None
    x = {n.name: lay.x(n) for n in lay.coords}
    # X drawn at 0.3, Y at its true 2.0; B at its true 1.2 past X
    assert x["X"] - x["R"] == pytest.approx(0.3)
    assert x["Y"] - x["R"] == pytest.approx(2.0)
    assert x["B"] - x["X"] == pytest.approx(1.2)
    assert depth is None or depth["B"] == pytest.approx(depth["X"] + 1.2)


def test_a_chosen_branch_gets_a_break_and_its_true_length(monkeypatch):
    written = []
    original = Canvas.raw_text

    def spy(self, x, y, text, **kw):
        written.append(text)
        return original(self, x, y, text, **kw)

    monkeypatch.setattr(Canvas, "raw_text", spy)
    plot(loads(NWK), cut={"X": 0.3}).as_svg()
    assert written.count("2") == 1 and "1.2" not in written


def test_a_name_the_tree_lacks_is_said():
    with pytest.raises(ValueError, match="no node called Z"):
        plot(loads(NWK), cut={"Z": 0.3})


def test_a_length_must_be_positive():
    with pytest.raises(ValueError, match="positive"):
        plot(loads(NWK), cut={"X": 0})


def test_one_number_still_caps_every_branch():
    lay = plot(loads(NWK), cut=0.3)._lay_out()
    assert {n.name for n in lay.cut_at} == {"X", "Y", "B"}
