"""Clade layers — shade, outline or wrap a subtree.

Shading sits *behind* the branches, so add ``highlight_clade`` **before** the colouring layer:
``plot(tree) + highlight_clade("n5") + color_branches(...)``.

The shape follows the layout, because a clade is a different shape in each: a box in the
rectangular layout, a wedge between the clade's first and last tip angles in the radial one, and a
hull wrapped around the clade's branches in the unrooted one, which has no axis to box against.
"""

from __future__ import annotations

import math

from ...render import text_width


def _subtree(node):
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(n.children)


def clade_node(tree, clade: str):
    """The node named ``clade``. Raises if the tree has none: a name that is not there drew nothing
    at all before, which reads as a clade that is not worth marking rather than as a typo."""
    node = tree.find(clade)
    if node is None:
        raise ValueError(f"no node named {clade!r} in this tree")
    return node


def _validate_start(start: float, furthest: float) -> None:
    if not math.isfinite(start) or start < 0 or start > furthest:
        raise ValueError(f"start must be a finite depth between 0 and the furthest clade tip ({furthest:g})")


def clade_extent(tree, layout, clade: str, pad: float = 0.4, *, start: float | None = None):
    """The clade's extent in *layout* coordinates: ``(x0, y0, x1, y1)`` from the clade's node to its
    furthest tip, ``pad`` tip rows to either side.

    Rectangular and diagonal layouts, the two where one axis is depth and the other is tip order —
    a clade is a box on both, and the diagonal one turns, so the padding follows the axis the tips
    are spaced along rather than always being y.

    :func:`highlight_clade` draws this, and :meth:`~phylustrator.trees.figure.Figure.clade_box` maps
    it to pixels, so the box a zoom line points at is the box on the page. ``start`` overrides the
    crown depth on the layout's distance scale; the tip-order extent is unchanged."""
    if layout.kind not in ("rectangular", "diagonal"):
        raise ValueError(f"a clade box needs a layout with a depth axis and a tip-order axis — "
                         f"rectangular or diagonal; got {layout.kind!r}. highlight_clade itself "
                         f"draws on every layout")
    node = clade_node(tree, clade)
    leaves = [n for n in _subtree(node) if n.is_leaf]
    furthest = max(layout.depth(leaf) for leaf in leaves)
    if start is not None:
        _validate_start(start, furthest)
    sign = -1.0 if layout.orientation in ("left", "up") else 1.0
    if layout.grows_along_x:                     # depth across the page, tips down it
        deep = ([layout.x(node)] + [layout.x(leaf) for leaf in leaves] if start is None
                else [sign * start, sign * furthest])
        across = [layout.y(leaf) for leaf in leaves]
        return (min(deep), min(across) - pad, max(deep), max(across) + pad)
    deep = ([layout.y(node)] + [layout.y(leaf) for leaf in leaves] if start is None
            else [sign * start, sign * furthest])
    across = [layout.x(leaf) for leaf in leaves]
    return (min(across) - pad, min(deep), max(across) + pad, max(deep))


def clade_wedge(canvas, tree, layout, clade: str, pad: float = 0.4, pad_px: float = 4.0,
                start: float | None = None):
    """The clade's wedge on a radial tree, in pixels: ``(cx, cy, inner, outer, a0, a1)``.

    :func:`highlight_clade` shades this, and
    :meth:`~phylustrator.trees.figure.Figure.clade_box` hands it back on a radial tree."""
    if layout.kind != "radial":
        raise ValueError(f"a clade wedge needs the radial layout; got {layout.kind!r}")
    node = clade_node(tree, clade)
    leaves = [n for n in _subtree(node) if n.is_leaf]
    cx, cy = canvas.px(0.0), canvas.py(0.0)

    def r_px(n):
        return abs(canvas.px(math.hypot(layout.x(n), layout.y(n))) - cx)

    angles = [layout.angle[leaf] for leaf in leaves]
    step = _tip_step(tree, layout)
    inner = max(r_px(node) - pad_px, 0.0)
    if start is not None:
        stem = float(tree.root.length or 0.0)
        _validate_start(start, max(layout.depth(leaf) for leaf in leaves) + stem)
        if start < stem:
            raise ValueError("start falls inside the root stem, which the radial layout does not draw")
        inner = abs(canvas.px(start - stem + layout.inner) - cx)
    a0, a1 = min(angles) - pad * step, max(angles) + pad * step
    # never past halfway to the next tip outside the clade, which may sit just across the seam
    # (#122): with few tips, the seam is narrower than the padding
    held = {id(leaf) for leaf in leaves}
    others = [layout.angle[leaf] for leaf in tree.leaves if id(leaf) not in held]
    if others:
        below = max((t - math.tau * math.ceil((t - min(angles)) / math.tau) for t in others))
        above = min((t + math.tau * math.ceil((max(angles) - t) / math.tau) for t in others))
        a0 = max(a0, (min(angles) + below) / 2)
        a1 = min(a1, (max(angles) + above) / 2)
    return (cx, cy, inner, max(r_px(leaf) for leaf in leaves) + pad_px, a0, a1)


def past_recorded(canvas, lo: float, hi: float, edge: float, sign: float) -> float:
    """The pixel x past everything recorded on the page between pixel rows ``lo`` and ``hi``,
    starting from ``edge`` and going right (``sign`` 1) or left (-1): where a name beside a clade
    can stand without landing on a tip name, a chip or a key drawn before it."""
    out = edge
    for x0, y0, x1, y1 in canvas.obstacles():
        if y1 <= lo or y0 >= hi:
            continue
        if sign > 0 and x1 > out:
            out = x1
        elif sign < 0 and x0 < out:
            out = x0
    return out


def spread_line(want: list, half: list, gap: float) -> list:
    """Centres near ``want`` along a line at which no two blocks overlap; block ``i`` reaches
    ``half[i]`` either side of its centre. Order is kept; neighbours that would overlap are set
    edge to edge, centred where they want to be on average."""
    order = sorted(range(len(want)), key=lambda i: want[i])

    def place(run):
        offs = [0.0]
        for a, b in zip(run, run[1:]):
            offs.append(offs[-1] + half[a] + half[b] + gap)
        base = sum(want[i] - o for i, o in zip(run, offs)) / len(run)
        return [base + o for o in offs]

    runs: list[list[int]] = []
    for i in order:
        runs.append([i])
        while len(runs) > 1:
            before, last = place(runs[-2]), place(runs[-1])
            if last[0] - before[-1] >= half[runs[-2][-1]] + half[runs[-1][0]] + gap:
                break
            runs[-2:] = [runs[-2] + runs[-1]]
    out = [0.0] * len(want)
    for run in runs:
        for i, centre in zip(run, place(run)):
            out[i] = centre
    return out


def _hull(points):
    """The convex hull of ``points``, counter-clockwise (Andrew's monotone chain)."""
    pts = sorted(set(points))
    if len(pts) <= 2:
        return pts

    def half(seq):
        out: list = []
        for p in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out

    lower, upper = half(pts), half(reversed(pts))
    return lower[:-1] + upper[:-1]


def highlight_clade(clade: str, *, color: str = "#FDBF6F", opacity: float = 0.35, pad: float = 0.4,
                    stroke: str | None = None, stroke_width: float = 0.8, pad_px: float = 4.0,
                    start: float | None = None, label: str | None = None,
                    label_size: float | None = None, label_color: str | None = None):
    """Mark the clade rooted at the node named ``clade``: a box (rectangular or diagonal), a wedge
    (radial) or a hull around its branches (unrooted). Returns a layer.

    ``color`` fills it and ``stroke`` outlines it. ``color="none"`` with a ``stroke`` leaves an
    outline alone, which is the usual mark for "this clade is drawn enlarged in the next panel";
    :meth:`~phylustrator.trees.figure.Figure.clade_box` gives the pixel corners to run zoom lines to.

    ``pad`` is in tip rows (rectangular) or tip angles (radial), the spacing each layout has.
    ``pad_px`` is the room left in the direction that has no such spacing: outwards from the wedge,
    and all the way around the hull.

    ``start`` sets an exact starting depth instead of the clade's crown. It uses the same scale as
    ``time_marker``: layout depth on flat trees, stem-inclusive time on radial trees (whose centre
    is the crown). The radial inner edge is not padded when ``start`` is given. The value must be
    finite, nonnegative and no deeper than the furthest clade tip. Unrooted trees have no depth
    axis and reject ``start``.

    ``label`` names the clade beside its shading, with a bar in the clade's colour along its tips:
    past the tips on a rectangular tree, and past the rim of the wedge on a radial one, at its
    middle. The name stands clear of the tip names, chips and anything else drawn on the tree,
    whichever order the layers were added in. ``label_size`` and ``label_color`` set the text. On
    an unrooted tree, name a group with :func:`clades` instead."""

    def layer(canvas, tree, layout, style):
        node = clade_node(tree, clade)
        leaves = [n for n in _subtree(node) if n.is_leaf]
        if not leaves:
            return
        edge = {"stroke": stroke, "stroke_width": stroke_width} if stroke else {}
        if layout.kind in ("rectangular", "diagonal"):
            x0, y0, x1, y1 = clade_extent(tree, layout, clade, pad, start=start)
            canvas.region(x0, y0, x1, y1, fill=color, opacity=opacity, **edge)
            return
        if layout.kind == "radial":
            cx, cy, inner, outer, a0, a1 = clade_wedge(canvas, tree, layout, clade, pad, pad_px,
                                                       start)
            canvas.raw_annulus_sector(cx, cy, inner, outer, a0, a1, fill=color, opacity=opacity,
                                      stroke=stroke or "none",
                                      stroke_width=stroke_width if stroke else 0.0)
            return
        # unrooted: no axis to box against, so wrap the clade's own branches
        if start is not None:
            raise ValueError("start needs a depth axis; the unrooted layout has none")
        pts = [(canvas.px(layout.x(n)), canvas.py(layout.y(n))) for n in _subtree(node)]
        hull = _hull(pts)
        if len(hull) < 3:
            return
        mx = sum(p[0] for p in hull) / len(hull)
        my = sum(p[1] for p in hull) / len(hull)
        grown = []
        for x, y in hull:                      # push each corner away from the middle, to leave room
            dx, dy = x - mx, y - my
            d = math.hypot(dx, dy) or 1.0
            grown.append((x + dx / d * pad_px, y + dy / d * pad_px))
        canvas.raw_polygon(grown, fill=color, opacity=opacity,
                           stroke=stroke or "none", stroke_width=stroke_width if stroke else 0.0)

    def after(canvas, tree, layout, style):
        paint = color if color != "none" else (stroke or style.label_color)
        fs = label_size if label_size is not None else style.font_size
        ink = label_color or style.label_color
        wide = text_width(str(label), family=style.label_family or style.font_family, size=fs)
        if layout.kind in ("rectangular", "diagonal"):
            if not layout.grows_along_x:
                raise ValueError(f"highlight_clade(label=...) writes the name beside the tips, "
                                 f"which needs a tree growing right or left; got "
                                 f"orientation={layout.orientation!r}")
            x0, y0, x1, y1 = clade_extent(tree, layout, clade, pad, start=start)
            sign = -1.0 if layout.orientation == "left" else 1.0
            xs = (canvas.px(x0), canvas.px(x1))
            top, bottom = sorted((canvas.py(y0), canvas.py(y1)))
            bar = past_recorded(canvas, top, bottom, max(xs) if sign > 0 else min(xs), sign)
            bar += sign * 5.0
            canvas.raw_line(bar, top + 1, bar, bottom - 1, paint, 2.5)
            canvas.obstruct(bar - 1.5, top, bar + 1.5, bottom)
            canvas.claim_box(bar - 1.5, top, bar + 1.5, bottom)
            tx, ty = bar + sign * 6.0, (top + bottom) / 2
            anchor = "start" if sign > 0 else "end"
            canvas.raw_text(tx, ty, str(label), anchor=anchor, size=fs, color=ink,
                            family=style.label_family)
            canvas.claim_text(tx, ty, wide, fs, anchor=anchor)
            return
        if layout.kind != "radial":
            raise ValueError("highlight_clade(label=...) names a box or a wedge; on an unrooted "
                             "tree, clades() names a group of tips")
        cx, cy, _, outer, a0, a1 = clade_wedge(canvas, tree, layout, clade, pad, pad_px, start)
        reach = outer
        for bx0, by0, bx1, by1 in canvas.obstacles():
            for qx, qy in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
                a = math.atan2(qy - cy, qx - cx)
                a += math.tau * round((a0 - a) / math.tau)      # into the wedge's own turn
                if a < a0 - 1e-9:
                    a += math.tau
                if a0 <= a <= a1:
                    reach = max(reach, math.hypot(qx - cx, qy - cy))
        r = reach + 5.0
        canvas.raw_annulus_sector(cx, cy, r, r + 2.5, a0, a1, fill=paint, opacity=1.0,
                                  stroke="none", stroke_width=0.0)
        mid = (a0 + a1) / 2
        ux, uy = math.cos(mid), math.sin(mid)
        tx, ty = cx + (r + 8.0) * ux, cy + (r + 8.0) * uy
        anchor = "start" if ux >= 0 else "end"
        ty += uy * fs * 0.45                     # clear the arc with the text's own height
        canvas.raw_text(tx, ty, str(label), anchor=anchor, size=fs, color=ink,
                        family=style.label_family)
        # the arc is recorded a few pixels at a time, so the page holds all of it and a name or an
        # arc drawn later keeps off it without being pushed off a whole box round it
        steps = max(2, int((a1 - a0) * r / 6.0))
        for k in range(steps + 1):
            t = a0 + (a1 - a0) * k / steps
            qx, qy = cx + (r + 1.25) * math.cos(t), cy + (r + 1.25) * math.sin(t)
            canvas.claim_box(qx - 1.5, qy - 1.5, qx + 1.5, qy + 1.5)
            canvas.obstruct(qx - 1.5, qy - 1.5, qx + 1.5, qy + 1.5)
        canvas.claim_text(tx, ty, wide, fs, anchor=anchor)

    if label:
        layer.after = after  # type: ignore[attr-defined]
    return layer


def _tip_step(tree, layout) -> float:
    """The angle between neighbouring tips, so ``pad`` means the same thing it means in a box."""
    angles = sorted(layout.angle[leaf] for leaf in tree.leaves)
    gaps = [b - a for a, b in zip(angles, angles[1:])]
    return min(gaps) if gaps else 0.1
