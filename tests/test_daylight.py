"""Equal-daylight for unrooted trees (issue #71).

Equal-angle gives each subtree a wedge in proportion to its leaves, measured at the root. Further
out that wedge is no longer where the subtree sits, so a tree with a long backbone bends into a half
circle and one whole side of the picture stays empty. Felsenstein's refinement looks at each
internal node in turn and turns its subtrees until the gaps between them are equal.
"""

from __future__ import annotations

import itertools
import math
import random

import pytest

from phylustrator import Style
from phylustrator.trees import loads, plot
from phylustrator.trees.layout import _sectors, unrooted


def _ladder(k=12):
    """The tree in the issue: a long backbone of small clades, which is the shape that bends."""
    def clade(i):
        return f"((t{i}a:1,t{i}b:1):1,(t{i}c:1,t{i}d:1):1)"
    nwk = clade(0)
    for i in range(1, k):
        nwk = f"({nwk}:1,{clade(i)}:1)"
    return loads(nwk + ";")


def _shape(layout, tree):
    """How square the drawing is, and the widest empty angle around the middle of the tips."""
    xs = [layout.coords[n][0] for n in tree.walk()]
    ys = [layout.coords[n][1] for n in tree.walk()]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    tips = [layout.coords[leaf] for leaf in tree.leaves]
    cx = sum(x for x, _ in tips) / len(tips)
    cy = sum(y for _, y in tips) / len(tips)
    angles = sorted(math.atan2(y - cy, x - cx) for x, y in tips)
    gaps = [(angles[(i + 1) % len(angles)] - a) % (2 * math.pi) for i, a in enumerate(angles)]
    return min(w, h) / max(w, h), math.degrees(max(gaps))


# --- the arc each subtree covers (issue #116) ------------------------------------------------------


def _widths(sectors):
    return {side: round(width, 6) for side, _, width in sectors}


def test_each_subtree_gets_the_arc_its_own_points_span():
    sectors = _sectors([[0.0, 0.1, 0.2], [1.0, 1.3], [3.0]])
    assert _widths(sectors) == {0: 0.2, 1: 0.3, 2: 0.0}


def test_the_arcs_come_back_anticlockwise_in_their_own_order():
    """The turn that follows walks them in order, so a sort afterwards would be a second guess."""
    sectors = _sectors([[3.0], [0.0, 0.2], [1.0, 1.3]])
    assert [side for side, _, _ in sectors] == [1, 2, 0]
    assert [round(start, 6) for _, start, _ in sectors] == [0.0, 1.0, 3.0]


def test_an_arc_across_the_far_side_of_zero_is_not_the_whole_circle():
    """A set of angles has no least and no greatest. Measured as max minus min, a subtree sitting
    either side of the cut would come out as nearly the whole circle and never be moved."""
    sectors = _sectors([[3.0, -3.0], [0.0], [1.5]])
    across = next(w for side, _, w in sectors if side == 0)
    assert across == pytest.approx(2 * math.pi - 6.0), "the short way round, not the long one"


def test_a_subtree_wrapping_round_the_node_is_measured_by_its_siblings():
    """The bug in #116. A subtree spread most of the way round a node has gaps of its own, and the
    widest of them is not always the daylight. Read alone it hands back an arc with its siblings
    inside it, and the turn that follows swings them clear across the drawing."""
    wrapped = [-3.0, -2.0, -1.0, 2.0, 3.0]          # its own widest gap is 1.0 to 2.0
    sectors = _sectors([wrapped, [1.2], [1.5]])
    arc = next((start, w) for side, start, w in sectors if side == 0)
    assert arc[0] == pytest.approx(2.0), "it starts after the gap its siblings sit in"
    assert arc[1] == pytest.approx(2 * math.pi - 3.0), "round through the far side to -1.0"
    for side in (1, 2):
        start = next(st for sd, st, _ in sectors if sd == side)
        assert not (arc[0] <= start <= arc[0] + arc[1]), "a sibling is not inside it"


def test_interleaved_subtrees_have_no_arcs_and_say_so():
    """A short branch can nestle in the angular shadow of a distant subtree and cross nothing.
    There is no daylight to share out there, so the node is left alone rather than guessed at."""
    assert _sectors([[0.0, 1.0], [0.5], [2.0]]) is None


def test_one_point_each_is_three_arcs_of_no_width():
    assert _widths(_sectors([[0.0], [1.0], [2.0]])) == {0: 0.0, 1: 0.0, 2: 0.0}


# --- the drawing stays planar ---------------------------------------------------------------------


def _grown(tips, seed):
    """A random unrooted topology: a three-way star, then a leaf split in two, over and over.
    The top node has three children, so the tree is genuinely unrooted."""
    rng = random.Random(seed)
    kids = {0: [], 1: [], 2: []}
    length = {0: 1.0, 1: 1.0, 2: 1.0}
    leaves, nxt = [0, 1, 2], 3
    while len(leaves) < tips:
        old = leaves.pop(rng.randrange(len(leaves)))
        for _ in range(2):
            kids[old].append(nxt)
            kids[nxt], length[nxt] = [], rng.uniform(0.05, 1.0)
            leaves.append(nxt)
            nxt += 1

    def write(node):
        if not kids[node]:
            return f"t{node}:{length[node]:.4f}"
        return "(" + ",".join(write(k) for k in kids[node]) + f"):{length[node]:.4f}"

    return loads("(" + ",".join(write(k) for k in (0, 1, 2)) + ");")


def _side(p, q, r):
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def _crossings(tree, layout):
    """Branch pairs that cross away from their ends. Pairs sharing a node — every parent with its
    child, every pair of siblings — meet rather than cross and are left out."""
    branches = [(layout.coords[n.parent], layout.coords[n], n.parent, n)
                for n in tree.walk() if n.parent is not None]
    found = 0
    for (p1, p2, pa, pb), (q1, q2, qa, qb) in itertools.combinations(branches, 2):
        if {pa, pb} & {qa, qb}:
            continue
        if ((_side(q1, q2, p1) > 0) != (_side(q1, q2, p2) > 0)
                and (_side(p1, p2, q1) > 0) != (_side(p1, p2, q2) > 0)):
            found += 1
    return found


@pytest.mark.parametrize("tips,seed", [(40, 1), (120, 1), (120, 2), (250, 1)])
def test_no_branch_crosses_another(tips, seed):
    """Equal-daylight is a planar embedding: a crossing is a wrong drawing, not an ugly one.
    Before #116 was fixed, the three larger trees here drew 5, 2 and 46 crossing pairs."""
    tree = _grown(tips, seed)
    assert _crossings(tree, unrooted(tree, daylight=True)) == 0


def test_equal_angle_was_planar_to_begin_with():
    """So the crossings came from the refinement and from nothing else."""
    tree = _grown(120, 1)
    assert _crossings(tree, unrooted(tree)) == 0


def test_more_rounds_never_break_it():
    """Asking for more used to make it worse. They are safe now, and a large tree wants them."""
    tree = _grown(120, 1)
    for rounds in (1, 5, 20):
        assert _crossings(tree, unrooted(tree, daylight=rounds)) == 0


# --- what it does to the picture --------------------------------------------------------------


def test_the_tree_is_spread_over_the_whole_circle():
    tree = _ladder()
    flat_ratio, flat_gap = _shape(unrooted(tree, cladogram=True), tree)
    day_ratio, day_gap = _shape(unrooted(tree, cladogram=True, daylight=True), tree)
    assert flat_gap > 60.0, "equal-angle leaves a side of it empty"
    assert day_gap < 30.0, "equal-daylight fills it"
    assert day_ratio > flat_ratio, "and the drawing comes out squarer"


def test_the_tips_all_moved_somewhere():
    tree = _ladder()
    flat = unrooted(tree, cladogram=True)
    day = unrooted(tree, cladogram=True, daylight=True)
    moved = sum(1 for leaf in tree.leaves
                if math.dist(flat.coords[leaf], day.coords[leaf]) > 1e-6)
    assert moved > len(tree.leaves) / 2


def test_it_is_off_unless_asked_for():
    tree = _ladder(4)
    assert unrooted(tree).coords == unrooted(tree, daylight=False).coords


def test_the_same_tree_comes_out_the_same_way_twice():
    """A figure drawn twice has to be the same figure, and this one turns things in a loop."""
    tree = _ladder(5)
    assert unrooted(tree, daylight=True).coords == unrooted(tree, daylight=True).coords


def test_the_branch_lengths_are_not_touched():
    """It turns subtrees about their nodes, so every branch keeps the length it was drawn at."""
    tree = _ladder(5)
    flat, day = unrooted(tree), unrooted(tree, daylight=True)

    def lengths(layout):
        return sorted(round(math.dist(layout.coords[n], layout.coords[n.parent]), 9)
                      for n in tree.walk() if n.parent is not None)

    assert lengths(flat) == lengths(day)


def test_a_number_asks_for_that_many_rounds():
    tree = _ladder()
    one = unrooted(tree, cladogram=True, daylight=1)
    many = unrooted(tree, cladogram=True, daylight=8)
    assert one.coords != many.coords
    assert _shape(many, tree)[1] <= _shape(one, tree)[1] + 1.0, "more rounds do not make it worse"


def test_no_rounds_is_the_layout_it_started_from():
    tree = _ladder(4)
    assert unrooted(tree, daylight=0).coords == unrooted(tree).coords


def test_a_tree_too_small_to_have_daylight_is_left_alone():
    """Every node here has two neighbours or fewer, so there is nothing to share out."""
    tree = loads("(a:1,b:1);")
    assert unrooted(tree, daylight=True).coords == unrooted(tree).coords


# --- through the figure -------------------------------------------------------------------------


def test_the_figure_takes_it_and_draws():
    figure = plot(_ladder(), layout="unrooted", cladogram=True, daylight=True,
                  style=Style(width=600, height=600))
    assert "<path" in figure.as_svg()


def test_it_survives_adding_a_layer():
    base = plot(_ladder(4), layout="unrooted", daylight=True)
    assert (base + (lambda c, t, lay, s: None)).daylight is True


def test_the_layout_is_only_worked_out_once():
    """The figure is laid out for a measuring pass, for the drawing, and again for a geometry. At
    a couple of seconds on a thousand tips, paying that three times would show."""
    figure = plot(_ladder(4), layout="unrooted", daylight=True)
    assert figure._lay_out() is figure._lay_out()


def test_the_layouts_that_have_no_daylight_to_share_refuse_it():
    for layout in ("rectangular", "radial", "diagonal"):
        with pytest.raises(ValueError, match="no daylight to share out"):
            plot(_ladder(3), layout=layout, daylight=True)


# --- daylight="backbone": spread the backbone, keep each family's shape ---------------------------


def _families(k=10, size=8):
    """A long backbone of ``k`` families. Each family is a caterpillar of ``size`` tips, so no node
    inside it has three sides of any size — the shape of a gene family hanging off a backbone."""
    rng = random.Random(3)

    def family(i):
        nwk = f"f{i}t0:{rng.uniform(0.2, 1):.3f}"
        for j in range(1, size):
            nwk = f"({nwk},f{i}t{j}:{rng.uniform(0.2, 1):.3f}):{rng.uniform(0.05, 0.3):.3f}"
        return nwk

    nwk = family(0)
    for i in range(1, k):
        nwk = f"({nwk},{family(i)}):0.5"
    return loads(nwk + ";")


def _members(tree, i):
    """The nodes of family ``i``: those whose every tip belongs to it."""
    def tips(node):
        return [node] if node.is_leaf else [t for c in node.children for t in tips(c)]
    return [n for n in tree.walk() if all(t.name.startswith(f"f{i}t") for t in tips(n))]


def _need(layout, tree, aspect):
    xs = [layout.coords[n][0] for n in tree.walk()]
    ys = [layout.coords[n][1] for n in tree.walk()]
    return max((max(xs) - min(xs)) / aspect, max(ys) - min(ys))


def test_backbone_moves_each_family_as_one_piece():
    """Every distance inside a family is what equal-angle drew. Full equal-daylight changes them:
    it turns the nodes inside a family too, which fans it open."""
    tree = _families()
    flat, backbone, full = (unrooted(tree), unrooted(tree, daylight="backbone"),
                            unrooted(tree, daylight=True))
    opened = 0.0
    for i in range(10):
        inside = _members(tree, i)
        for a, b in itertools.combinations(inside, 2):
            was = math.dist(flat.coords[a], flat.coords[b])
            assert math.dist(backbone.coords[a], backbone.coords[b]) == pytest.approx(was, abs=1e-9)
            opened = max(opened, abs(math.dist(full.coords[a], full.coords[b]) - was))
    assert opened > 0.1


def test_backbone_spreads_the_tree_over_the_circle():
    tree = _families()
    _, flat_gap = _shape(unrooted(tree), tree)
    _, gap = _shape(unrooted(tree, daylight="backbone"), tree)
    assert flat_gap > 60.0
    assert gap < flat_gap / 2


@pytest.mark.parametrize("tips,seed", [(120, 1), (250, 1)])
def test_backbone_never_draws_one_branch_across_another(tips, seed):
    tree = _grown(tips, seed)
    assert _crossings(tree, unrooted(tree, daylight="backbone")) == 0


@pytest.mark.parametrize("aspect", [0.5, 1.0, 2.0])
def test_backbone_turns_the_drawing_to_fill_the_page(aspect):
    """No other angle needs less scaling down to fit a page of that shape."""
    tree = _families()
    layout = unrooted(tree, daylight="backbone", aspect=aspect)
    need = _need(layout, tree, aspect)
    for degree in range(0, 180, 3):
        a = math.radians(degree)
        turned = {n: (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))
                  for n, (x, y) in layout.coords.items()}
        xs = [turned[n][0] for n in tree.walk()]
        ys = [turned[n][1] for n in tree.walk()]
        assert need <= max((max(xs) - min(xs)) / aspect, max(ys) - min(ys)) + 1e-9


def test_plot_hands_the_page_shape_to_the_backbone_turn():
    """The same tree comes out wider on a wide page and taller on a tall one. It is nearly round,
    so the difference is small: 1.17, 0.98 and 0.85 wide per unit of height."""
    tree = _families()

    def ratio(width, height):
        fig = plot(tree, layout="unrooted", daylight="backbone",
                   style=Style(width=width, height=height))
        xs, ys = [t.x for t in fig.geometry().tips], [t.y for t in fig.geometry().tips]
        return (max(xs) - min(xs)) / (max(ys) - min(ys))
    assert ratio(1000, 500) > ratio(800, 800) + 0.1 > ratio(500, 1000) + 0.2


def test_backbone_refuses_other_words_and_a_flat_page():
    tree = _families()
    with pytest.raises(ValueError, match="True, a number of rounds, or 'backbone'"):
        unrooted(tree, daylight="spread")
    with pytest.raises(ValueError, match="aspect= is the page's width over its height"):
        unrooted(tree, daylight="backbone", aspect=0)
    with pytest.raises(ValueError, match="daylight= is the equal-daylight refinement"):
        plot(tree, daylight="backbone")
