"""An inset — the whole tree in miniature, in a corner, marking a second set of tips.

A gene family figure often has two stories about the same tree: the sequences the paper is about,
dotted on the big tree, and where some other set — the references, a second source — falls. The
second story goes in a small copy of the tree in a free corner, so it does not crowd the first.
:func:`inset` draws that copy with the same branch drawer as the tree itself, so it has the same
shape on every layout.
"""

from __future__ import annotations

import warnings

from ...render import text_width
from ..skeleton import draw_branches
from .guides import backdrop

_CORNERS = ("top-left", "top-right", "bottom-left", "bottom-right")


class _Mini:
    """The part of a canvas the branch drawer uses, mapped into the inset's box."""

    def __init__(self, canvas, scale: float, ox: float, oy: float) -> None:
        self._canvas, self._s, self._ox, self._oy = canvas, scale, ox, oy

    def px(self, x: float) -> float:
        return self._ox + self._s * x

    def py(self, y: float) -> float:
        return self._oy + self._s * y

    def line(self, x1, y1, x2, y2, color, width, *, dash=False, opacity=1.0, cap=None) -> None:
        self._canvas.raw_line(self.px(x1), self.py(y1), self.px(x2), self.py(y2), color, width)

    def gradient_line(self, x1, y1, x2, y2, color1, color2, width) -> None:
        self.line(x1, y1, x2, y2, color2, width)


def inset(tips=(), *, color: str = "#1A9E8F", label: str | None = None, size: float = 0.3,
          loc: str = "auto", branch_color: str = "#A0A0A0", branch_width: float = 0.5,
          dot: float = 3.0, frame: str | None = "#333333", frame_width: float = 1.0,
          margin: float = 10.0, quiet: bool = False):
    """Draw the whole tree again, small, in a corner, with ``tips`` marked. Returns a layer.

    ``tips`` is the tip names to mark, as dots of ``color`` and radius ``dot``. ``label`` writes what they are, beside
    a dot of the same colour, at the top of the inset: a key that lives where its dots are.

    ``size`` is the inset's side, as a proportion of the page's shorter side — 0.3 by default. ``loc`` is
    a corner, or ``"auto"`` (the default) to take the corner that covers least of the figure: its
    nodes, the hulls of its groups, its names, its keys. An inset that still covers some of the tree says so in a
    warning; a larger page, a wider margin on that side or a smaller ``size`` makes room.

    The inset is drawn last, over everything else, on a white ground inside a ``frame``
    (``None`` for none). Its branches are thin and grey, ``branch_color`` and ``branch_width``,
    so the marked tips are what it shows."""
    if loc not in _CORNERS + ("auto",):
        raise ValueError(f"inset: loc must be 'auto' or one of {', '.join(_CORNERS)}, not {loc!r}")
    if not 0.05 <= size <= 0.6:
        raise ValueError(f"inset: size is a share of the page's shorter side, 0.05 to 0.6; got {size}")
    marked = set(tips)

    def layer(canvas, tree, layout, style):
        names = {leaf.name for leaf in tree.leaves}
        missing = sorted(marked - names)
        if missing:
            shown = ", ".join(missing[:5]) + (", …" if len(missing) > 5 else "")
            raise ValueError(f"inset: {len(missing)} name(s) are not tips of this tree: {shown}")
        w, h = canvas.size
        nodes = [(canvas.px(layout.x(n)), canvas.py(layout.y(n))) for n in tree.walk()]
        hulls = [pt for plan in canvas.__dict__.get("_clade_plans", {}).values()
                  for shape in plan["shapes"].values() if shape[1] is not None for pt in shape[1]]
        taken = canvas.obstacles()

        def box(corner, side):
            x0 = margin if "left" in corner else w - margin - side
            y0 = margin if "top" in corner else h - margin - side
            return x0, y0, x0 + side, y0 + side

        def covers(b):
            """What the box would hide: names, keys and bars first, then the tree itself."""
            x0, y0, x1, y1 = b
            hard = sum(1 for a in taken if not (a[2] < x0 or x1 < a[0] or a[3] < y0 or y1 < a[1]))
            soft = sum(1 for x, y in nodes + hulls if x0 <= x <= x1 and y0 <= y <= y1)
            return hard, soft

        corners = _CORNERS if loc == "auto" else (loc,)
        full = size * min(w, h)
        # the largest inset that hides nothing, shrinking to 70% before it settles for the corner
        # that hides least
        found = None
        for shrink in (1.0, 0.9, 0.8, 0.7):
            clear = [c for c in corners if covers(box(c, full * shrink)) == (0, 0)]
            if clear:
                found = (clear[0], full * shrink)
                break
        if found is None:
            corner = min(corners, key=lambda c: covers(box(c, full)))
            found = (corner, full)
            if not quiet:
                hard, soft = covers(box(corner, full))
                what = " and ".join(part for part in (f"{hard} name(s) or key(s)" if hard else "",
                                                      f"{soft} point(s) of the tree" if soft else "")
                                    if part)
                warnings.warn(f"inset: every corner covers part of the figure; the {corner} one "
                              f"covers least ({what}). A larger page, a wider margin there or a "
                              f"smaller size= makes room.", stacklevel=2)
        corner, side = found
        x0, y0, _, _ = box(corner, side)

        canvas.raw_rect(x0, y0, side, side, fill=backdrop(style), stroke=frame or "none",
                        stroke_width=frame_width if frame else 0.0)
        pad = 0.06 * side
        top = y0 + pad
        fs = style.font_size * 0.9
        if label:
            r = fs * 0.4
            canvas.raw_marker(x0 + pad + r, top + fs / 2, "circle", color, r, stroke="none",
                              stroke_width=0.0)
            canvas.raw_text(x0 + pad + 2 * r + fs * 0.5, top + fs / 2, label, size=fs,
                            color="#222222", family=style.label_family)
            top += fs + pad * 0.5

        # the tree's own extent, fitted into what is left of the box at one scale for x and y
        xs = [layout.x(n) for n in tree.walk()]
        ys = [layout.y(n) for n in tree.walk()]
        room_w, room_h = side - 2 * pad, y0 + side - pad - top
        span_x, span_y = (max(xs) - min(xs)) or 1.0, (max(ys) - min(ys)) or 1.0
        s = min(room_w / span_x, room_h / span_y)
        ox = x0 + side / 2 - s * (min(xs) + max(xs)) / 2
        oy = top + room_h / 2 - s * (min(ys) + max(ys)) / 2
        mini = _Mini(canvas, s, ox, oy)
        draw_branches(mini, tree, layout, color=lambda node: branch_color, width=branch_width)
        for leaf in tree.leaves:
            if leaf.name in marked:
                canvas.raw_marker(mini.px(layout.x(leaf)), mini.py(layout.y(leaf)), "circle",
                                  color, dot, stroke="none", stroke_width=0.0)
        canvas.obstruct(x0, y0, x0 + side, y0 + side)
        if label:
            canvas.obstruct(x0, y0, x0 + pad + text_width(label, family=style.label_family
                                                          or style.font_family, size=fs), top)

    layer.outside = True  # type: ignore[attr-defined]
    return layer
