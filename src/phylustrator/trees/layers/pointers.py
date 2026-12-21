"""Arrows with counts — the short pointers a gene family figure uses to say "n of them are here".

A figure of a big tree often has to show where a handful of sequences fall: a few new genomes, a
set of environmental hits. A dot on each tip shows them one by one; an arrow with a number shows
where they cluster and how many there are, which is what a reader takes in at a glance.
:func:`arrows` takes ``{target: count}`` and draws each arrow from outside the tree onto its target.
"""

from __future__ import annotations

import math
import warnings

from ...render import text_width


def _leaves_of(node):
    stack, out = [node], []
    while stack:
        n = stack.pop()
        if n.is_leaf:
            out.append(n)
        else:
            stack.extend(n.children)
    return out


def _meet(a, b) -> bool:
    return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])


def _arrow(tip, d, length, grow: float = 1.0):
    """The outline of a block arrow whose point is at ``tip``, pointing along unit vector ``d``.
    ``grow`` lengthens the shaft only, so a long arrow keeps the same head."""
    nx, ny = -d[1], d[0]
    head, half_head, half_shaft = 0.48 * length, 0.36 * length, 0.15 * length
    neck = (tip[0] - d[0] * head, tip[1] - d[1] * head)
    tail = (tip[0] - d[0] * length * grow, tip[1] - d[1] * length * grow)
    return [(tail[0] + nx * half_shaft, tail[1] + ny * half_shaft),
            (neck[0] + nx * half_shaft, neck[1] + ny * half_shaft),
            (neck[0] + nx * half_head, neck[1] + ny * half_head),
            tip,
            (neck[0] - nx * half_head, neck[1] - ny * half_head),
            (neck[0] - nx * half_shaft, neck[1] - ny * half_shaft),
            (tail[0] - nx * half_shaft, tail[1] - ny * half_shaft)], tail


def arrows(targets: dict, *, color: str = "#EBC915", stroke: str | None = "#A88E00",
           length: float = 18.0, gap: float = 7.0, angle: float | None = None,
           size: float | None = None, text_color: str = "#222222", quiet: bool = False):
    """Point an arrow at each target, with its count written at the arrow's tail. Returns a layer.

    ``targets`` is ``{target: count}``. A target is a tip's name, an internal node's name (its
    clade), the name of a group that a :func:`clades` layer on the same figure shows (its leaf, or
    the piece its bracket marks), or a list of any of these; the arrow points at the one of them furthest out from the
    middle of the tree, ``gap`` pixels short of it — clear of a dot drawn on it — the end of the clade, where a reader looks. The
    count is any number or text; ``None`` draws the arrow alone.

    Each arrow comes in from outside the tree, along the line from the tree's middle through its
    target, so it never lies across the tree. ``angle`` gives them all one direction instead, in
    degrees: 0 points right, 90 straight down, 45 down and to the right. An arrow whose count would
    land on a node, a name or another arrow is turned a little, up to 45°, and then made longer, up
    to twice its length, until it is clear; one that finds no clear place is drawn where it first
    was and counted in a warning.

    ``length`` is the arrow's length in pixels, ``size`` the count's font size (default the
    style's). ``stroke=None`` draws the arrow without an outline."""
    if not isinstance(targets, dict) or not targets:
        raise ValueError("arrows: targets is a dict of {target: count}, with at least one entry")

    def layer(canvas, tree, layout, style):
        by_name: dict = {}
        for n in tree.walk():
            if n.name:
                by_name.setdefault(n.name, n)
        # the groups a clades() layer on this figure shows, by name: the tips of each one's leaf,
        # or of the piece its bracket marks
        shown: dict = {}
        for plan in canvas.__dict__.get("_clade_plans", {}).values():
            shown.update(plan.get("members", {}))
        leaf_of = {n.name: n for n in tree.leaves}
        missing, aims = [], []
        for key, count in targets.items():
            names = [key] if isinstance(key, str) else list(key)
            tips = []
            for name in names:
                node = by_name.get(name)
                if node is not None:
                    tips += _leaves_of(node)
                elif name in shown:
                    tips += [leaf_of[t] for t in shown[name] if t in leaf_of]
                else:
                    missing.append(str(name))
            if tips:
                aims.append((tips, count))
        if missing:
            listed = ", ".join(missing[:5]) + (", …" if len(missing) > 5 else "")
            raise ValueError(f"arrows: {len(missing)} name(s) are neither a node of the tree nor a "
                             f"group that clades() shows: {listed}")

        pts = {id(n): (canvas.px(layout.x(n)), canvas.py(layout.y(n))) for n in tree.walk()}
        xs = [p[0] for p in pts.values()]
        ys = [p[1] for p in pts.values()]
        centre = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        if layout.kind in ("radial", "unrooted"):
            centre = (canvas.px(layout.x(tree.root)), canvas.py(layout.y(tree.root)))
        nodes = list(pts.values())
        fs = size if size is not None else style.font_size
        family = style.label_family or style.font_family
        taken = list(canvas.obstacles())
        crowded = 0
        for tips, count in aims:
            target = max((pts[id(t)] for t in tips),
                         key=lambda p: math.hypot(p[0] - centre[0], p[1] - centre[1]))
            if angle is not None:
                base = math.radians(angle)
            else:
                out = math.atan2(target[1] - centre[1], target[0] - centre[0])
                base = out + math.pi                       # pointing back in, from outside
            text = None if count is None else (count if isinstance(count, str) else f"{count:g}")
            # measured as it is drawn, in bold, or its box comes out narrower than its ink
            wide = text_width(text, family=family, size=fs, weight="bold") if text else 0.0
            first = None
            tries = [(turn, grow) for grow in (1.0, 1.6, 2.2) for turn in (0, 15, -15, 30, -30, 45, -45)]
            for turn, grow in tries:
                a = base + math.radians(turn)
                d = (math.cos(a), math.sin(a))
                tip = (target[0] - d[0] * gap, target[1] - d[1] * gap)
                outline, tail = _arrow(tip, d, length, grow)
                ax = [p[0] for p in outline]
                ay = [p[1] for p in outline]
                body = (min(ax), min(ay), max(ax), max(ay))
                box = None
                if text:
                    reach = 0.5 * (abs(d[0]) * wide + abs(d[1]) * fs) + 0.15 * length + 2.0
                    cx, cy = tail[0] - d[0] * reach, tail[1] - d[1] * reach
                    box = (cx - wide / 2, cy - fs / 2, cx + wide / 2, cy + fs / 2)
                spot = (outline, body, box)
                if first is None:
                    first = spot
                clear = not any(_meet(b, t) for b in (body, box) if b is not None for t in taken)
                if clear and box is not None:
                    clear = not any(box[0] - 2 <= x <= box[2] + 2 and box[1] - 2 <= y <= box[3] + 2
                                    for x, y in nodes)
                if clear:
                    break
            else:
                spot = first
                crowded += 1
            outline, body, box = spot
            canvas.raw_polygon(outline, fill=color, stroke=stroke or "none",
                               stroke_width=0.6 if stroke else 0.0)
            canvas.claim_box(*body)
            canvas.obstruct(*body)
            taken.append(body)
            if box is not None:
                cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
                canvas.raw_text(cx, cy, text, anchor="middle", size=fs, color=text_color,
                                weight="bold", family=family)
                canvas.claim_text(cx, cy, wide, fs, anchor="middle")
                taken.append(box)
        if crowded and not quiet:
            warnings.warn(f"arrows: {crowded} arrow(s) found no clear place and were drawn over "
                          f"something; a larger length= or angle= may clear them", stacklevel=2)

    return layer
