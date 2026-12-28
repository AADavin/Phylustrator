"""Track layers — data drawn beside the tips (coloured chips, and later heatmaps)."""

from __future__ import annotations

import math
import warnings

from ...color import Colormap, map_values
from ...render import text_width
from ..layout import Layout
from ..tree import Node

#: Which way "past the tip" points, per orientation — the direction a chip is pushed out in.
_OUTWARD = {"right": (1.0, 0.0), "left": (-1.0, 0.0), "down": (0.0, 1.0), "up": (0.0, -1.0)}


def tip_track(values, *, cmap: Colormap = "viridis", palette: dict | None = None,
              limits: tuple[float, float] | None = None,
              size: float = 11.0, offset: float = 8.0, shape: str = "square",
              stroke: str = "white", stroke_width: float = 0.5,
              label: str = "", label_angle: float = -90.0, label_size: float | None = None,
              label_at: float | None = None):
    """A coloured chip at each tip, coloured by ``values`` the same way ``color_branches`` colours
    branches (so the two share a scale). Also records the scale, so a ``colorbar``/``legend`` can
    follow even without ``color_branches``. ``shape`` is any glyph
    :meth:`~phylustrator.render.Canvas.raw_marker` draws (``"square"``, ``"circle"``, …).

    ``limits`` fixes the numeric colour range, as in ``color_branches``, so the same value keeps
    its colour across figures that hold different values. Values outside it take the end
    colours; a ``colorbar`` follows the range. Ignored for labels, which take ``palette``.

    ``stroke`` outlines every chip. The default white keeps neighbouring chips apart on a colour
    figure; an ink outline (``stroke="#1a1a1a"``) is what a black-and-white presence/absence column
    needs, where the absent chip is white and would otherwise vanish into the page.

    ``label`` names the track: three tracks at three ``offset`` values are three columns, or three
    rings, that a reader cannot otherwise tell apart. It is turned to run **along** the track by
    default (``label_angle=-90``), because a track is about one chip wide and a header written
    across it runs over its neighbour at once; ``label_angle=0`` writes it flat, for a track
    standing alone. ``label_size`` sets its font (default the style's). Past a **ragged** set of
    chips — a tree that is not ultrametric — the header goes beyond the furthest one, so a track
    gets one header rather than a staircase.

    **Round layouts.** On a radial or unrooted tree the header is written just outside its own ring
    and runs round with it, which is what concentric tracks need: one ring per trait, read from the
    inside out, each named at its own radius (#115). On a radial tree it goes in the **seam** — the
    wedge ``plot(layout="radial")`` leaves empty between the last tip and the first — and runs on
    into it, away from the tips; an unrooted tree has no seam, so there it takes the widest gap the
    tips happen to leave. ``label_at`` puts it at a given angle instead, in degrees anticlockwise
    from 3 o'clock. The seam is a fixed ten degrees, which is 30 to 85 px across the usual page
    sizes, and a header longer than that runs over the tips past it and says so: move it with
    ``label_at``, shorten it, or draw the figure larger.

    A tree that grows **down** the page has no column to head: its chips are a row, and the header
    is dropped with a warning. Returns a layer."""

    def layer(canvas, tree, layout, style):
        colors, scale = map_values(values, cmap=cmap, palette=palette, limits=limits)
        if scale is not None:
            canvas.scale = scale
        cx0, cy0 = canvas.px(0.0), canvas.py(0.0)  # the origin/centre, for pushing chips outward
        chips = []
        for leaf in tree.leaves:
            color = colors.get(leaf.name)
            if color is None:
                continue
            cx, cy = canvas.px(layout.x(leaf)), canvas.py(layout.y(leaf))
            if layout.kind in ("rectangular", "diagonal"):
                ox, oy = _OUTWARD[layout.orientation]
                cx, cy = cx + offset * ox, cy + offset * oy
            else:
                # on past the tip along its own branch. On a radial tree that is the radius; an
                # unrooted tree's branches point every way, and the direction from the origin is
                # none of them, so a chip pushed that way sat beside its tip (#119)
                if layout.kind == "unrooted" and leaf.parent is not None:
                    px_, py_ = canvas.px(layout.x(leaf.parent)), canvas.py(layout.y(leaf.parent))
                    dx, dy = cx - px_, cy - py_
                else:
                    dx, dy = cx - cx0, cy - cy0
                d = math.hypot(dx, dy) or 1.0
                cx += offset * dx / d
                cy += offset * dy / d
            canvas.raw_marker(cx, cy, shape, color, size / 2, stroke=stroke, stroke_width=stroke_width)
            # the chip is a box, and on a round tree it is pushed out in whatever direction its own
            # tip faces, so every side it reaches into has to know about it (#89)
            canvas.claim_box(cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)
            # and a name placed later, a group's from clades() or a key, must not land on it (#135)
            canvas.obstruct(cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)
            chips.append((cx, cy))
        if label and chips:
            where = (cx0, cy0) if layout.kind in _ROUND else None
            _header(canvas, style, chips, label, label_angle, label_size, size, layout,
                    where, label_at)

    return layer


def _gaps(spots: list[float]) -> list[tuple[float, float, int, int]]:
    """Every empty wedge between neighbouring chips, as ``(start, width, from, to)`` — the two
    being each chip's place in the tree's own tip order, which is what names the seam."""
    order = sorted(range(len(spots)), key=lambda i: spots[i])
    out = []
    for a, b in zip(order, order[1:] + order[:1]):
        out.append((spots[a], (spots[b] - spots[a]) % (2 * math.pi), a, b))
    return out


def _gap(spots: list[float], kind: str) -> tuple[float, float]:
    """The empty wedge the header is written into, as ``(start, width)`` in radians.

    A radial tree keeps a **seam** — ``plot(layout="radial")`` spreads the tips over 0 to 350
    degrees and leaves the last ten empty — so the header goes there, between the last tip and the
    first. Not the widest wedge: on a tree of a few dozen tips or fewer every gap between
    neighbours is wider than the seam, and they are all the same width, so the widest one is
    whichever the sort happened to put first and the header would jump on adding a tip. The seam is
    the same wedge whatever the tree.

    An unrooted tree has no seam — nothing orders its tips around the circle — so there the widest
    wedge it is, which is the only empty room such a tree can promise."""
    gaps = _gaps(spots)
    last = len(spots) - 1
    if kind == "radial":
        seam = [g for g in gaps if {g[2], g[3]} == {0, last}]
        if seam:
            return seam[0][0], seam[0][1]
    widest = max(gaps, key=lambda g: g[1])
    return widest[0], widest[1]


def _ring_header(canvas, style, chips, label, angle, fs, chip, centre, at, kind) -> None:
    """The ring's name, just outside its furthest chip and running round with it."""
    cx0, cy0 = centre
    spots = [math.atan2(cy - cy0, cx - cx0) % (2 * math.pi) for cx, cy in chips]
    radius = max(math.hypot(cx - cx0, cy - cy0) for cx, cy in chips) + chip / 2 + 4
    wide = text_width(label, family=style.font_family, size=fs)
    if at is not None:
        theta = math.radians(at)
    else:
        # past the chip the wedge starts at, by that chip's own half-width, so the header clears it
        start, gap = _gap(spots, kind)
        clear = math.atan2(chip / 2 + 3, radius)
        theta = start + clear
        over = wide / radius - (gap - clear)        # how far it runs on past the wedge, in radians
        if over > 0 and len(spots) > 2:
            room = round((gap - clear) * radius)
            warnings.warn(
                f"tip_track: the name {label!r} is {round(wide)} px long and the gap it is "
                f"written in holds {room} px, so it runs {round(over * radius)} px over the chips "
                f"past it. Put the name somewhere emptier with label_at=…, write a shorter one, "
                f"or draw the figure larger: the gap is a fixed ten degrees of a radial tree, so "
                f"a wider page is a wider gap.", stacklevel=2)
    x, y = cx0 + radius * math.cos(theta), cy0 + radius * math.sin(theta)
    if angle == 0:                      # flat, so it has to grow away from the tree to be read
        anchor, turn = ("start" if math.cos(theta) >= 0 else "end"), 0.0
    else:
        # along the ring, anticlockwise into the gap — away from the chips, as the column's own
        # header runs away from its chips. Turned past upright it is anchored at the other end
        # instead, so it covers the same stretch of ring and still reads left to right.
        turn = math.degrees(theta) + 90.0
        turn = (turn + 180.0) % 360.0 - 180.0
        anchor = "start"
        if turn > 90.0 or turn < -90.0:
            anchor, turn = "end", (turn + 360.0) % 360.0 - 180.0
    canvas.raw_text(x, y, label, anchor=anchor, size=fs, rotate=turn)
    canvas.claim_text(x, y, wide, fs, anchor=anchor, rotate=turn)


def _header(canvas, style, chips, label, angle, fsize, chip, layout, centre, at) -> None:
    """The track's name, past its furthest chip."""
    fs = fsize if fsize is not None else style.font_size
    if centre is not None:
        _ring_header(canvas, style, chips, label, angle, fs, chip, centre, at, layout.kind)
        return
    if not layout.grows_along_x:
        warnings.warn(f"tip_track: the label {label!r} was dropped — a {layout.kind} "
                      f"{layout.orientation} layout runs down the page, so its chips are a row "
                      f"and not a column. The chips are drawn.", stacklevel=2)
        return
    x = max(cx for cx, _ in chips)       # the rightmost chip: a ragged column still gets one header
    y = min(cy for _, cy in chips) - chip / 2 - 4
    # turned upright, the text has to run away from the chips, so it is anchored at its start and
    # grows upward; flat, it reads best centred over the column
    anchor = "middle" if angle == 0 else "start"
    canvas.raw_text(x, y, label, anchor=anchor, size=fs, rotate=angle)
    canvas.claim_text(x, y, text_width(label, family=style.font_family, size=fs), fs,
                      anchor=anchor, rotate=angle)


#: The layouts that put the tree around a centre, so a ring has somewhere to go.
_ROUND = ("radial", "unrooted")


def _tip_angles(layout: Layout, leaves: list[Node], centre: tuple[float, float]) -> dict[str | None, float]:
    """Each tip's angle around the tree's centre, in radians, keyed by name.

    The ``radial`` layout works the angles out itself and keeps them: monotonic over the tips with
    no ``atan2`` wrap, so a tip near the 9 o'clock direction sorts where it belongs rather than
    jumping to the other end. The ``unrooted`` layout keeps none — it places each branch along its
    own direction, and no node is ever given an angle — so the angle is read back off the
    coordinates. Equal-daylight can rotate a subtree containing the root, so measure from the
    root's final position."""
    if layout.angle is not None:
        return {lf.name: layout.angle[lf] for lf in leaves}
    x, y = centre
    return {lf.name: math.atan2(layout.y(lf) - y, layout.x(lf) - x) % math.tau for lf in leaves}


def _bands(ordered, colors, values, *, closed: bool = False):
    """The contiguous runs of one value, as ``(value, first index, last index)``.

    A band is a run and not a value: two groups of tips that happen to carry the same name are two
    bands on the ring, and naming them once between them would put the name in the gap.

    ``closed`` says the ring's last sector reaches round to its first, which every ring's does.
    Then the run at the end and the run at the start are neighbours like any other pair, so a band
    straddling that point is one band and is named once. Its last index runs past the end of
    the list to say so, and the caller adds a turn to the angle it reads there."""
    runs: list[list] = []
    for i, leaf in enumerate(ordered):
        here = values.get(leaf.name)
        if here is None or colors.get(leaf.name) is None:
            continue
        if runs and runs[-1][0] == here and runs[-1][2] == i - 1:
            runs[-1][2] = i
        else:
            runs.append([here, i, i])
    if (closed and len(runs) > 1 and runs[0][0] == runs[-1][0]
            and runs[0][1] == 0 and runs[-1][2] == len(ordered) - 1):
        runs[-1][2] = runs.pop(0)[2] + len(ordered)     # one band, carrying on past the wrap
    return [tuple(r) for r in runs]


def _sector_box(
    cx: float, cy: float, r_in: float, r_out: float, a0: float, a1: float, pad: float
) -> tuple[float, float, float, float]:
    """Axis-aligned pixel bounds of an annulus sector, padded by half its stroke width."""
    xs = [cx + r * math.cos(a) for r in (r_in, r_out) for a in (a0, a1)]
    ys = [cy + r * math.sin(a) for r in (r_in, r_out) for a in (a0, a1)]
    quarter = math.pi / 2
    for k in range(math.floor(a0 / quarter) + 1, math.ceil(a1 / quarter)):
        angle = k * quarter
        xs.append(cx + r_out * math.cos(angle))
        ys.append(cy + r_out * math.sin(angle))
    return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad


def seam_open(layout, angles) -> bool:
    """Whether a radial tree's seam is left open by what is drawn round it: it is, when it was
    widened past the default ten degrees and is wider than the spacing between neighbouring tips.
    ``angles`` are the tips' angles, sorted. The default seam stays closed, as it always has."""
    span = getattr(layout, "span", None)
    if layout.kind != "radial" or span is None or len(angles) < 2:
        return False
    seam = math.tau - (angles[-1] - angles[0])
    steps = sorted(b - a for a, b in zip(angles, angles[1:]))
    return bool(360.0 - (span[1] - span[0]) > 10.0 + 1e-6 and seam > 1.5 * steps[len(steps) // 2])


def ring(values, *, cmap: Colormap = "viridis", palette: dict | None = None,
         limits: tuple[float, float] | None = None,
         gap: float | None = None, width: float | None = None, radius_pct: float = 100.0,
         opacity: float = 1.0, edge: str | None = None, edge_width: float = 0.6,
         labels=None, label_size: float | None = None, label_color: str | None = None,
         label_offset: float = 10.0, label_once: bool = False, min_run: int = 1,
         label_orient: str = "upright"):
    """An outer ring of coloured arcs — one contiguous segment per tip at a fixed radius — the
    classic circular-tree "population ring". Needs a round layout — ``radial`` or ``unrooted``,
    and a flat one refuses, having no centre to draw a circle around. Each tip's arc spans the
    angle halfway to its neighbours, so same-coloured neighbours merge into a band. On an unrooted
    tree the angle is measured from the root after layout, including any daylight adjustments.
    The last and first tips are neighbours too, so their arcs meet halfway across the gap between
    them, and the ring is closed at any number of tips; on a radial tree that gap is the seam.
    ``edge`` outlines every sector in one colour (so a white sector still shows). ``radius_pct``
    sets the ring's radius as that percentile of the tip distances (100 = at the
    outermost tip; lower brings it in, so a few long branches can extend past it instead of blowing
    the ring outward). Colours ``values`` like :func:`color_branches` and records the scale for a
    ``legend``.

    ``limits`` fixes the numeric colour range, as in ``color_branches``, so the same value keeps
    its colour across figures that hold different values. Values outside it take the end
    colours; a ``colorbar`` follows the range. Ignored for labels, which take ``palette``.

    ``labels=True`` writes each band's own value just outside the ring, at the middle of the band
    and upright, which is how the major clades around a circular tree are usually named — the
    alternative was a key away from the tree. ``labels={value: text}`` writes something else, and a
    value left out of that dict is not labelled. A band is a **run** of neighbouring tips, so a
    value that appears in two places on the ring is named twice by default. ``label_once=True``
    instead names each value at the midpoint of its largest run (by tip count, with ties going to
    the first run). ``min_run`` skips labels on runs shorter than that many tips, without removing
    their coloured sectors. ``label_color`` defaults to the band's own colour.

    ``label_orient="radial"`` sets each name along the ray instead, reading outward, and turned on
    the left half so it never reads upside down. A radial name takes only its font's height along
    the circle, so a ring of many small bands can carry many more names. In either orientation,
    names that would overlap are spread apart along the circle, and a name moved off its band gets a
    thin leader back to the band's middle (#143). Names that cannot all fit round the circle warn.
    Returns a layer."""
    if not isinstance(min_run, int) or min_run < 1:
        raise ValueError("min_run must be a positive integer")
    if label_orient not in ("upright", "radial"):
        raise ValueError(f"ring: label_orient is 'upright' or 'radial'; got {label_orient!r}")

    def layer(canvas, tree, layout, style):
        if layout.kind not in _ROUND:
            raise ValueError(f"ring draws a circle of arcs around the tree's centre, which needs a "
                             f"round layout: a {layout.kind} tree has no centre, and its tips are a "
                             f"row rather than a fan. Use layout='radial' or layout='unrooted'.")
        colors, scale = map_values(values, cmap=cmap, palette=palette, limits=limits)
        if scale is not None:
            canvas.scale = scale
        leaves = tree.leaves
        n = len(leaves)
        if n < 2 or all(colors.get(lf.name) is None for lf in leaves):
            return
        centre = layout.coords[tree.root]
        cx0, cy0 = canvas.px(centre[0]), canvas.py(centre[1])
        # angle from the layout (canonical where it has one); radius from the pixel transform
        ang = _tip_angles(layout, leaves, centre)
        radii = []
        for lf in leaves:
            cx, cy = canvas.px(layout.x(lf)), canvas.py(layout.y(lf))
            radii.append(math.hypot(cx - cx0, cy - cy0))
        radii.sort()
        k = min(len(radii) - 1, max(0, int(round((radius_pct / 100.0) * (len(radii) - 1)))))
        r_ring = radii[k]
        # default gap/width scale with the ring radius so it stays slim at any size
        g = r_ring * 0.02 if gap is None else gap
        w = r_ring * 0.035 if width is None else width
        r_in = r_ring + g
        r_out = r_in + w
        stroke_width = edge_width if edge else 0.4
        ordered = sorted(leaves, key=lambda lf: ang[lf.name])
        a = [ang[lf.name] for lf in ordered]
        # The last and first tips are neighbours, so they share one boundary halfway across the
        # gap between them: the radial layout's seam, or whatever gap an unrooted tree leaves.
        # Reaching out by half the inner spacing instead closed the seam or left it open
        # depending on the number of tips (#140).
        start = (a[-1] - math.tau + a[0]) / 2
        end = start + math.tau
        if seam_open(layout, a):
            # a seam widened on purpose stays open: the ring stops half a tip's spacing past the
            # first and last tips, rather than drawing a band across the gap for no tip (#122)
            start = a[0] - (a[1] - a[0]) / 2
            end = a[-1] + (a[-1] - a[-2]) / 2
        b = [start] + [(a[i - 1] + a[i]) / 2 for i in range(1, n)] + [end]
        for i, lf in enumerate(ordered):
            color = colors.get(lf.name)
            if color is not None:
                canvas.raw_annulus_sector(
                    cx0,
                    cy0,
                    r_in,
                    r_out,
                    b[i],
                    b[i + 1],
                    fill=color,
                    stroke=edge or color,
                    stroke_width=stroke_width,
                    opacity=opacity,
                )
                # The page is fitted to the tree, but the ring stands at the farthest tip's radius
                # all the way round, so it is past the tree on a lopsided tree's short side; and an
                # unrooted tree's root can be well off the page centre. Claim what is drawn (#141).
                canvas.claim_box(*_sector_box(cx0, cy0, r_in, r_out, b[i], b[i + 1], stroke_width / 2))
        if not labels:
            return
        said = labels if isinstance(labels, dict) else None
        fs = label_size if label_size is not None else style.font_size * 0.95
        by_name = {str(k): v for k, v in values.items()}
        closed = b[n] - b[0] >= 2 * math.pi - 1e-9      # the last sector reaches round to the first

        def bound(i):
            """Boundary ``i``, with a turn added for an index that has run past the wrap."""
            return b[i] if i <= n else b[i - n] + 2 * math.pi

        bands = [run for run in _bands(ordered, colors,
                                       {lf.name: by_name.get(lf.name) for lf in ordered},
                                       closed=closed)
                 if run[2] - run[1] + 1 >= min_run]
        if label_once:
            largest: dict = {}
            for value, first, last in bands:
                previous = largest.get(value)
                if previous is None or last - first > previous[2] - previous[1]:
                    largest[value] = (value, first, last)
            bands = [run for run in bands if run == largest[run[0]]]
        family = style.label_family or style.font_family
        r = r_out + label_offset
        names = []
        for value, first, last in bands:
            written = said.get(value) if said is not None else value
            if written is None or written == "":
                continue
            mid = (bound(first) + bound(last + 1)) / 2
            names.append((mid, str(written), label_color or colors[ordered[first].name],
                          text_width(str(written), family=family, size=fs)))
        if not names:
            return

        def turned(theta):
            """The anchor and the rotation of a name at angle ``theta``: growing away from the
            tree, never upside down."""
            if label_orient == "radial":
                out = math.cos(theta) >= 0
                return ("start" if out else "end"), math.degrees(theta) + (0.0 if out else 180.0)
            return ("start" if math.cos(theta) >= 0 else "end"), 0.0

        def span(theta, wide):
            """How far round the circle a name at ``theta`` reaches on either side, in radians."""
            anchor, rotate = turned(theta)
            step = math.radians(rotate)
            ux, uy = math.cos(step), math.sin(step)
            x, y = cx0 + r * math.cos(theta), cy0 + r * math.sin(theta)
            along = 0.0 if anchor == "start" else -wide
            offs = [math.remainder(math.atan2(y + a * uy + b * ux - cy0,
                                              x + a * ux - b * uy - cx0) - theta, math.tau)
                    for a in (along, along + wide) for b in (-fs / 2, fs / 2)]
            return min(offs), max(offs)

        at = _spread([m for m, _, _, _ in names], [span(m, w) for m, _, _, w in names], 2.0 / r)
        if at is None:
            at = [m for m, _, _, _ in names]
            warnings.warn(f"ring: the {len(names)} names do not fit round the ring, so some "
                          f"overlap. label_orient='radial', a larger min_run= or a smaller "
                          f"label_size= makes room.", stacklevel=2)
        for (mid, text, color, wide), theta in zip(names, at):
            anchor, rotate = turned(theta)
            x, y = cx0 + r * math.cos(theta), cy0 + r * math.sin(theta)
            if abs(math.remainder(theta - mid, math.tau)) * r > 1.5:
                # moved off its band: a thin line back to the band's middle
                canvas.raw_line(cx0 + (r_out + 1) * math.cos(mid), cy0 + (r_out + 1) * math.sin(mid),
                                cx0 + (r - 2) * math.cos(theta), cy0 + (r - 2) * math.sin(theta),
                                color, 0.5)
            canvas.raw_text(x, y, text, anchor=anchor, size=fs, color=color, rotate=rotate,
                            family=style.label_family)
            # the outermost thing on the figure, so the page has to be told about it (#89)
            canvas.claim_text(x, y, wide, fs, anchor=anchor, rotate=rotate)

    return layer


def _spread(want, spans, pad):
    """Angles near ``want`` at which no two names overlap, or ``None`` if they cannot all fit.

    ``spans[i]`` is how far name ``i`` reaches before and after its angle, ``(lo <= 0, hi >= 0)``.
    The names keep their order round the circle. Neighbours that would overlap are joined into a
    run set edge to edge, centred where its names want to be on average, and runs that then meet
    are joined in turn. The circle is cut at the widest gap between wanted angles."""
    n = len(want)
    if sum(hi - lo + pad for lo, hi in spans) > math.tau:
        return None
    order = sorted(range(n), key=lambda i: want[i] % math.tau)
    angles = [want[i] % math.tau for i in order]
    if n > 1:
        gaps = [(angles[(k + 1) % n] - angles[k]) % math.tau for k in range(n)]
        cut = (max(range(n), key=lambda k: gaps[k]) + 1) % n
        order = order[cut:] + order[:cut]
        angles = angles[cut:] + angles[:cut]
        for k in range(1, n):
            while angles[k] < angles[k - 1]:
                angles[k] += math.tau
    runs: list[list[int]] = []          # positions in ``order``, set edge to edge

    def place(run):
        offs = [0.0]
        for a, b in zip(run, run[1:]):
            offs.append(offs[-1] + spans[order[a]][1] - spans[order[b]][0] + pad)
        base = sum(angles[k] - o for k, o in zip(run, offs)) / len(run)
        return [base + o for o in offs]

    for k in range(n):
        runs.append([k])
        while len(runs) > 1:
            last, before = place(runs[-1]), place(runs[-2])
            a, b = order[runs[-2][-1]], order[runs[-1][0]]
            if last[0] - before[-1] >= spans[a][1] - spans[b][0] + pad:
                break
            runs[-2:] = [runs[-2] + runs[-1]]
    out = [0.0] * n
    for run in runs:
        if len(run) == 1:                    # clear of its neighbours: exactly where it was
            out[order[run[0]]] = want[order[run[0]]]
            continue
        for k, theta in zip(run, place(run)):
            out[order[k]] = theta
    return out


def rubberband(values, *, cmap: Colormap = "viridis", palette: dict | None = None,
               limits: tuple[float, float] | None = None,
               gap: float | None = None, width: float | None = None,
               smooth: float = 0.18, opacity: float = 1.0):
    """A smooth, round population band wrapped around the tree, instead of sitting on a fixed-radius
    circle like :func:`ring`. The tree's outline is traced from the root, held out a **constant**
    distance from the branches (so the margin is even all the way around, not tight on one side and
    loose on the other), and then rounded off by smoothing that outline over angle. A clamp keeps it
    from ever crossing a branch. Best with a ``radial`` layout, where the tips fan out from the root.

    ``limits`` fixes the numeric colour range, as in ``color_branches``, so the same value keeps
    its colour across figures that hold different values. Values outside it take the end
    colours; a ``colorbar`` follows the range. Ignored for labels, which take ``palette``.

    ``gap`` is that constant distance from the branches to the band. ``smooth`` is the roundness —
    the fraction of the full turn the outline is averaged over (0 hugs the branches; larger rounds
    into big lobes and, high enough, a near-circle). ``width`` is the band thickness. ``gap`` and
    ``width`` are in pixels and default to a fraction of the tree's reach. Colours ``values`` like
    :func:`color_branches` and records the scale for a ``legend``. Returns a layer."""

    def layer(canvas, tree, layout, style):
        colors, scale = map_values(values, cmap=cmap, palette=palette, limits=limits)
        if scale is not None:
            canvas.scale = scale
        cx0, cy0 = canvas.px(0.0), canvas.py(0.0)
        leaves = list(tree.leaves)
        if len(leaves) < 3:
            return
        rad = []
        tips_c = []   # coloured tips, for tinting the outline by nearest population
        for lf in leaves:
            cx, cy = canvas.px(layout.x(lf)), canvas.py(layout.y(lf))
            rad.append(math.hypot(cx - cx0, cy - cy0))
            c = colors.get(lf.name)
            if c is not None:
                tips_c.append((cx - cx0, cy - cy0, c))
        rad.sort()
        # p90 is a robust measure of the tree's reach (unlike the median, it is stable when the tips
        # split into a near cluster and a far one); the defaults scale with it
        p90 = rad[min(len(rad) - 1, int(0.9 * (len(rad) - 1)))] or 1.0
        margin = p90 * 0.10 if gap is None else gap        # constant distance from the branches
        w = p90 * 0.012 if width is None else width
        near = max(margin * 0.4, w)                         # closest the band may come to a branch
        # cover the whole tree with disks — at every node and stepped along every branch — so the
        # outline is one connected shape. Points are kept relative to the root centre.
        step = max(margin * 0.4, 1.0)
        disks = []
        for node in tree.walk():
            nx, ny = canvas.px(layout.x(node)), canvas.py(layout.y(node))
            disks.append((nx - cx0, ny - cy0))
            for ch in node.children:
                mx, my = canvas.px(layout.x(ch)), canvas.py(layout.y(ch))
                seg = math.hypot(mx - nx, my - ny)
                for s in range(1, int(seg / step) + 1):
                    f = s * step / seg
                    disks.append((nx - cx0 + f * (mx - nx), ny - cy0 + f * (my - ny)))
        # at each angle, a ray from the root leaves the tree's disk-cover at its far edge — the
        # far root of |ray - centre| = r, for the wide margin and again for the tight no-cut radius
        M = max(720, 6 * len(leaves))
        mg2, nr2 = margin * margin, near * near
        r_out = [None] * M     # branches + margin (the even offset we want)
        r_min = [None] * M     # branches + near   (the clamp: band may not go inside this)
        for m in range(M):
            th = 2 * math.pi * m / M
            ux, uy = math.cos(th), math.sin(th)
            to = tn = None
            for ax, ay in disks:
                b = ux * ax + uy * ay
                base = ax * ax + ay * ay
                do = b * b - base + mg2
                if do >= 0:
                    t = b + math.sqrt(do)
                    if t > 0 and (to is None or t > to):
                        to = t
                dn = b * b - base + nr2
                if dn >= 0:
                    t = b + math.sqrt(dn)
                    if t > 0 and (tn is None or t > tn):
                        tn = t
            r_out[m], r_min[m] = to, tn

        def fill(arr):   # bridge the few angles no disk covers (the fan's mouth)
            good = [v for v in arr if v is not None]
            if not good:
                return [1.0] * M
            for i in range(M):
                if arr[i] is None:
                    j = k = i
                    while arr[j] is None:
                        j = (j - 1) % M
                    while arr[k] is None:
                        k = (k + 1) % M
                    arr[i] = (arr[j] + arr[k]) / 2
            return arr
        r_out, r_min = fill(r_out), fill(r_min)
        # round the outline: average the radius over a window that is a fraction of the whole turn,
        # then never let it dip inside the tight radius (so a branch is never crossed)
        k = int(round(smooth * M))
        if k > 0:
            win = 2 * k + 1
            r_sm = []
            for m in range(M):
                total = 0.0
                for d in range(-k, k + 1):
                    total += r_out[(m + d) % M]
                r_sm.append(total / win)
            r_out = r_sm
        rf = [max(r_out[m], r_min[m]) for m in range(M)]
        # outline points + colour (nearest coloured tip)
        pts, cols = [], []
        for m in range(M):
            th = 2 * math.pi * m / M
            bx, by = rf[m] * math.cos(th), rf[m] * math.sin(th)
            col, best = None, None
            for ax, ay, c in tips_c:
                d = (ax - bx) ** 2 + (ay - by) ** 2
                if best is None or d < best:
                    best, col = d, c
            pts.append((cx0 + bx, cy0 + by))
            cols.append(col)
        n = M
        # offset the outline by a constant width along its own normal, for a uniform visual thickness
        pin, pout = [], []
        for i in range(n):
            ex, ey = pts[i]
            tx = pts[(i + 1) % n][0] - pts[(i - 1) % n][0]
            ty = pts[(i + 1) % n][1] - pts[(i - 1) % n][1]
            tl = math.hypot(tx, ty) or 1.0
            nx, ny = -ty / tl, tx / tl
            if nx * (ex - cx0) + ny * (ey - cy0) < 0:   # keep the normal pointing outward
                nx, ny = -nx, -ny
            pin.append((ex - 0.5 * w * nx, ey - 0.5 * w * ny))
            pout.append((ex + 0.5 * w * nx, ey + 0.5 * w * ny))

        def mid(p, q):
            return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)

        # each outline vertex owns a tile spanning to the midpoint with each neighbour, so
        # same-coloured tiles meet edge-to-edge and merge into one continuous band
        for i in range(n):
            color = cols[i]
            if color is None:
                continue
            il, ir = mid(pin[(i - 1) % n], pin[i]), mid(pin[i], pin[(i + 1) % n])
            ol, orr = mid(pout[(i - 1) % n], pout[i]), mid(pout[i], pout[(i + 1) % n])
            canvas.raw_polygon([il, pin[i], ir, orr, pout[i], ol],
                               fill=color, stroke=color, stroke_width=0.4, opacity=opacity)

    return layer
