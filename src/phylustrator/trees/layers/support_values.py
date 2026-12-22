"""Support values — written on the deep branches, where a reader looks for them.

A tree program writes a branch's support as the name of the node below it: ``)100:0.2`` from
IQ-TREE's ultrafast bootstrap, ``)0.98:0.2`` from a posterior, ``)88.5/100:0.2`` from IQ-TREE's
SH-aLRT and bootstrap together. :attr:`Node.support <phylustrator.trees.tree.Node.support>` reads that
name as a number, and :func:`support` writes the values that matter on the figure.

**Which values matter.** A tree of a thousand tips carries a thousand values, and a figure that
writes them all shows none. The ones a reader wants are on the **deep** branches — the backbone that
joins the groups, whose support says whether the groups' order can be trusted. A branch is deep when
both of its sides hold at least ``tips`` tips. Inside a group that :func:`clades` shades, the support
is the group's own business, and its hull already says the group is one: those branches are skipped.
"""

from __future__ import annotations

import builtins
import warnings

from ...render import text_width
from ..layout import along_branch
from .groups import _hits, _inside, _recorded, _segment_in_box
from .markers import _label_side


def support(min: float | None = None, *, tips: int | None = None, inside: bool = False,
            values: dict | None = None, at: float = 0.5, size: float | None = None,
            color: str = "#555555", offset: float = 3.0, fmt: str = "{:g}",
            quiet: bool = False):
    """Write support values on the deep branches of the tree. Returns a layer.

    ``support(95)`` writes every value of at least 95; ``min=None`` writes them all. The values are
    read from the internal nodes' names (:attr:`Node.support`), or given as ``values={node name:
    number}``.

    ``tips`` is how deep a branch must be: at least that many tips on **each** of its two sides. By
    default it is 2% of the tips, and at least 2 — enough to keep the backbone and drop the twigs.
    ``tips=1`` writes on every internal branch. On a rooted layout one side of a branch is the
    clade below it and the other is everything else, as on an unrooted one.

    A branch inside a hull that :func:`clades` draws is skipped; ``inside=True`` writes there too.

    The value goes beside the branch, ``at`` of the way along it from the parent (0) to the node
    (1), and ``offset`` pixels off it on the side away from the middle of the tree — above it on a
    rectangular tree. A value that would land on a branch, a node, a hull or a value already written
    is moved along its branch, and dropped if no place is clear; the deepest branches are written first, so a
    crowded spot keeps the value that matters most. So is one that would land on a mark another
    layer added before ``support`` drew and recorded with ``canvas.obstruct``: a ``tip_track`` chip,
    a tip name, a mark of your own. ``fmt`` formats the number."""
    if min is not None and not isinstance(min, (int, float)):
        raise TypeError(f"support: min is the smallest value written, a number; got {min!r}")
    if tips is not None and tips < 1:
        raise ValueError(f"support: tips is a number of tips on each side of a branch, at least 1; "
                         f"got {tips}")

    def read(node):
        if values is not None:
            got = values.get(node.name) if node.name else None
            return float(got) if got is not None else None
        return node.support

    def layer(canvas, tree, layout, style):
        total = 0
        below: dict[int, int] = {}
        for node in tree.walk("postorder"):
            below[id(node)] = 1 if node.is_leaf else sum(below[id(c)] for c in node.children)
            total += node.is_leaf
        need = tips if tips is not None else builtins.max(2, round(0.02 * total))
        hulls = [] if inside else [plan["shapes"][g][1]
                                    for plan in canvas.__dict__.get("_clade_plans", {}).values()
                                    for g in plan["shapes"] if plan["shapes"][g][1] is not None]

        chosen = []
        for node in tree.walk():
            if node.is_leaf or node.parent is None:
                continue
            if layout.kind == "unrooted" and node.parent.parent is None and len(
                    node.parent.children) == 2 and node is node.parent.children[1]:
                continue    # an unrooted tree drawn from a two-way root: one branch, written once
            value = read(node)
            if value is None or (min is not None and value < min):
                continue
            side = builtins.min(below[id(node)], total - below[id(node)])
            if side < need:
                continue
            mx, my = along_branch(layout, node, 0.5)
            if any(_inside(canvas.px(mx), canvas.py(my), hull) for hull in hulls):
                continue
            chosen.append((side, node, value))
        chosen.sort(key=lambda c: -c[0])

        fs = size if size is not None else style.font_size * 0.75
        nodes = [(canvas.px(layout.x(n)), canvas.py(layout.y(n))) for n in tree.walk()]
        # every branch as drawn, in pixels: a value must not sit across one
        edges = []
        for n in tree.walk():
            if n.parent is not None:
                a = along_branch(layout, n, 0.0)
                b = along_branch(layout, n, 1.0)
                edges.append(((canvas.px(a[0]), canvas.py(a[1])), (canvas.px(b[0]), canvas.py(b[1]))))
        cx0, cy0 = canvas.px(0.0), canvas.py(0.0)
        # what the layers before this one recorded: marks on the branches, chips, tip names (#146)
        blocked = _recorded(canvas)
        placed: list[tuple[float, float, float, float]] = []
        crowded = 0
        for _, node, value in chosen:
            text = fmt.format(value)
            a, b = along_branch(layout, node, 0.0), along_branch(layout, node, 1.0)
            own = ((canvas.px(a[0]), canvas.py(a[1])), (canvas.px(b[0]), canvas.py(b[1])))
            wide = text_width(text, family=style.label_family or style.font_family, size=fs)
            spot = None
            for flip in (1.0, -1.0):
                for shift in (0.0, -0.12, 0.12, -0.25, 0.25, -0.38, 0.38):
                    f = builtins.min(builtins.max(at + shift, 0.08), 0.92)
                    bx, by = along_branch(layout, node, f)
                    px_, py_ = canvas.px(bx), canvas.py(by)
                    ox, oy = _label_side(canvas, layout, node, px_, py_, cx0, cy0)
                    ox, oy = ox * flip, oy * flip
                    anchor = "middle" if abs(oy) > abs(ox) else ("start" if ox > 0 else "end")
                    reach = offset + (fs * 0.5 if abs(oy) > abs(ox) else 1.0)
                    # an upright box beside a slanted branch clips it with a corner: move it out
                    # until it clears its own branch, then `offset` more is not needed
                    while True:
                        tx, ty = px_ + ox * reach, py_ + oy * reach
                        x0 = tx - (wide / 2 if anchor == "middle" else wide if anchor == "end" else 0.0)
                        box = (x0, ty - fs / 2, x0 + wide, ty + fs / 2)
                        if not _segment_in_box(*own, box) or reach > offset + 2 * wide:
                            break
                        reach += 1.0
                    if not (_hits(box, nodes, hulls, clear=1.0) or blocked(box)
                            or any(_segment_in_box(a, b, box) for a, b in edges)
                            or any(_meet(box, other) for other in placed)):
                        spot = (tx, ty, anchor, box)
                        break
                if spot is not None:
                    break
            if spot is None:
                crowded += 1
                continue
            tx, ty, anchor, box = spot
            placed.append(box)
            canvas.raw_text(tx, ty, text, anchor=anchor, size=fs, color=color,
                            family=style.label_family)
            canvas.claim_text(tx, ty, wide, fs, anchor=anchor)
        if crowded and not quiet:
            warnings.warn(f"support: {crowded} of {len(chosen)} value(s) found no clear place beside "
                          f"their branch and were left out. A larger page, a smaller size= or a "
                          f"larger tips= makes room.", stacklevel=2)

    return layer


def _meet(a, b) -> bool:
    return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])

