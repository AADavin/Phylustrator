"""legend(): swatches that match the marks on the tree (#129)."""

from __future__ import annotations

import re

import pytest

from phylustrator.trees import legend, loads, node_dots, plot

TREE = "((a:1,b:1):1,(c:1,d:1):1);"


def _svg(*layers):
    figure = plot(loads(TREE))
    for layer in layers:
        figure = figure + layer
    return figure.as_svg()


def test_the_default_key_is_unchanged_squares():
    svg = _svg(legend(entries={"one": "#D08C3A", "two": "#3A7DD0"}))
    assert len(re.findall(r'<rect[^>]*fill="#D08C3A"', svg)) == 1
    assert "<circle" not in svg


def test_a_round_key_matches_round_dots():
    svg = _svg(node_dots(["a", "b"], size=3, color="#D08C3A"),
               legend(entries={"Group 1": "#D08C3A"}, shape="circle"))
    dots = re.findall(r'<circle[^>]*fill="#D08C3A"', svg)
    assert len(dots) == 3                                  # two on the tree, one in the key
    assert not re.findall(r'<rect[^>]*fill="#D08C3A"', svg)


def test_one_entry_carries_its_own_mark_and_edge():
    svg = _svg(legend(entries={"Group 1": "#D08C3A",
                               "Reference": {"color": "#ffffff", "shape": "circle",
                                             "stroke": "#222222", "stroke_width": 1.2}}))
    assert re.findall(r'<rect[^>]*fill="#D08C3A"', svg)
    ring = re.findall(r'<circle[^>]*fill="#ffffff"[^>]*stroke="#222222"[^>]*stroke-width="1.2"', svg)
    assert len(ring) == 1


@pytest.mark.parametrize("bad", [{"shape": "circle"}, {"color": "#000", "size": 3}])
def test_a_bad_entry_is_said(bad):
    with pytest.raises(ValueError, match="legend: the entry"):
        legend(entries={"x": bad})


def test_an_unknown_shape_is_said():
    with pytest.raises(ValueError, match="a swatch is one of"):
        legend(entries={"x": "#000"}, shape="hexagon")
