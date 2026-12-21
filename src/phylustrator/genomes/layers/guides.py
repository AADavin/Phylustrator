"""Guide layers — the chrome that reads the coordinates.

``position_axis`` adapts to the layout: a horizontal ruler for ``linear``, and an inner coordinate
**ring** (base-position ticks around the circle) for ``circular`` — the standard reference on a
circular genome map.
"""

from __future__ import annotations

import math


def position_axis(label: str = "position", *, ticks: int = 6):
    """A coordinate axis in the layout's units: a horizontal ruler (``linear``) or an inner ring of
    base-position ticks (``circular``)."""

    def layer(canvas, primary, layout, style):
        if layout.kind == "circular":
            _circular(canvas, layout, style)
        else:
            _linear(canvas, layout, style, label, ticks)

    return layer


def _linear(canvas, layout, style, label, ticks) -> None:
    _, height = canvas.size
    x0, x1 = layout.xlim
    y = height - style.margin_at("bottom") * 0.62
    whole = layout.coordinates != "nucleotide"
    values, step = _ticks(x0, x1, max(ticks - 1, 1), whole=whole)
    # in gene ranks the axis runs from the first gene's left edge to the last one's right edge, so
    # the ruler reaches the whole ranks either side of the boxes
    lo, hi = min([x0] + values), max([x1] + values)
    canvas.raw_line(canvas.px(lo), y, canvas.px(hi), y, "#333333", 1.2)
    small = style.font_size * 0.85
    for v in values:
        tx = canvas.px(v)
        canvas.raw_line(tx, y, tx, y + 5, "#333333", 1.2)
        canvas.raw_text(tx, y + 12, _fmt_num(v, step), anchor="middle", size=small)
    if label:
        mid = (canvas.px(lo) + canvas.px(hi)) / 2
        canvas.raw_text(mid, y + 24, label, anchor="middle", size=style.font_size)


def _circular(canvas, layout, style) -> None:
    total = layout.totals[0] if layout.totals else 1.0
    start, sweep = layout.angle_start, layout.angle_sweep
    # the axis sits inside the innermost circle — and on *its* centre, which a row of circles moves
    k = min(range(len(layout.rings)), key=lambda i: layout.rings[i]) if layout.rings else 0
    R0 = layout.rings[k] if layout.rings else 0.85
    cx, cy = layout.ring_centre(k)
    inner = R0 - layout.half_height(R0) - 0.06
    canvas.data_ring(inner, "#c7d0cc", 1.0, centre=(cx, cy))      # the coordinate ring
    whole = layout.coordinates != "nucleotide"
    step = _nice_step(total, 8)
    if whole:                                   # a gene rank is a whole number
        step = max(step, 1.0)
    small = style.font_size * 0.9
    v = 0.0
    while v < total - step * 1e-6:
        a = start - (v / total) * sweep
        # y negated, as in track._polar: the page's y grows downward and the angles do not
        canvas.line(cx + inner * math.cos(a), cy - inner * math.sin(a),
                    cx + (inner - 0.03) * math.cos(a), cy - (inner - 0.03) * math.sin(a),
                    "#5a6763", 1.1)
        lx, ly = cx + (inner - 0.10) * math.cos(a), cy - (inner - 0.10) * math.sin(a)
        canvas.text(lx, ly, _fmt_num(v, step) if whole else _fmt_bp(v), anchor="middle", size=small)
        v += step


def _nice_step(span: float, target: int) -> float:
    raw = span / max(target, 1)
    if raw <= 0:
        return 1.0
    exp = math.floor(math.log10(raw))
    base = raw / 10 ** exp
    nice = 1 if base < 1.5 else 2 if base < 3.5 else 5 if base < 7.5 else 10
    return float(nice * 10 ** exp)


def _ticks(lo: float, hi: float, target: int, *, whole: bool) -> tuple[list[float], float]:
    """Tick values at round multiples — 1, 2 or 5 times a power of ten — covering ``lo`` to ``hi``,
    about ``target`` intervals apart, and the step between them. ``whole`` is for gene ranks: the
    step is at least one and the range widens to the whole ranks either side, so every tick sits on
    a gene boundary and its label is exact."""
    if whole:
        lo, hi = math.floor(lo + 1e-9), math.ceil(hi - 1e-9)
    step = _nice_step(hi - lo, target)
    if whole:
        step = max(step, 1.0)
    first = math.ceil(lo / step - 1e-9)
    last = math.floor(hi / step + 1e-9)
    return [k * step for k in range(first, last + 1)], step


def _fmt_num(v: float, step: float) -> str:
    """A tick value with as many decimals as its step needs, and no more."""
    decimals = max(0, -math.floor(math.log10(step) + 1e-9)) if step > 0 else 0
    return f"{v:.{decimals}f}"


def _fmt_bp(v: float) -> str:
    v = int(round(v))
    if v == 0:
        return "0"
    if v >= 1_000_000:
        return f"{v / 1_000_000:g} Mb"
    if v >= 1_000:
        return f"{v / 1_000:g} kb"
    return str(v)
