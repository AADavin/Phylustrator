"""Named groups of tips, shaded with hulls and named in the margin — the gene family figure.

A gene tree arrives with a table that says which tip belongs to which group, not with named
nodes. :func:`clades` takes that table as it is, finds the stretch of tree each group occupies,
shades it with a hull — a point at the group's crown, two straight sides, a round end past its
outermost tips, a thin dark outline — and writes the group's name outside the tree with a leader
line back to it.

**Draw it on the equal-angle layout.** ``plot(tree, layout="unrooted")`` gives each subtree a slice
of the circle in proportion to its tips, so a group comes out as a narrow broom pointing outward and
its hull holds its own branches and nobody else's. ``daylight=True`` spreads subtrees to even the
gaps between them, which opens a group wide and lets hulls reach over their neighbours.

**A group is a split, not a clade.** An unrooted tree read from a file still has a root, put
wherever the program that wrote it left it — usually a trifurcation with no meaning. A group that
happens to straddle that point has the whole tree as its common ancestor, so asked as a rooted
question it looks scattered when it is one clean side of one branch. On the unrooted layout a group
is looked for on **both** sides of every branch; on the radial layout, which draws the root at the
centre, only below it, since that is the shape on the page.

**Most of a group, not all of it.** A group gets a fan when one side of one branch holds nothing but
its tips and holds more than ``most`` of them — half, by default. The tips left outside are said in
a warning, by group and number. A group with no such side is **scattered**: no fan could show it
without taking in tips that are not its own, so it gets none, and the warning names it with the
share its best branch holds. Colour its branches or mark its tips instead.
"""

from __future__ import annotations

import csv
import math
import os
import warnings
from collections import Counter
from collections.abc import Iterable, Mapping

from ...render import text_width
from .clades import _tip_step, past_recorded, spread_line

_ROUND = ("radial", "unrooted")


def _walk(node):
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(n.children)


def _read_table(path) -> list[list[str]]:
    """The rows of a TSV or CSV, the separator taken from the file's own first line."""
    with open(path, newline="", encoding="utf-8") as handle:
        first = handle.readline()
        handle.seek(0)
        sep = "\t" if "\t" in first else ","
        return [row for row in csv.reader(handle, delimiter=sep) if row and any(cell.strip() for cell in row)]


def _assignment(groups, columns, tips: set[str]) -> dict[str, str]:
    """``{tip: group}`` from whatever the caller handed over."""
    if isinstance(groups, (str, os.PathLike)):
        rows = _read_table(groups)
        if not rows:
            raise ValueError(f"clades: {os.fspath(groups)!r} has no rows")
        tip_col, group_col = columns
        if isinstance(tip_col, str) or isinstance(group_col, str):
            header, rows = rows[0], rows[1:]
            for name in (tip_col, group_col):
                if isinstance(name, str) and name not in header:
                    raise ValueError(f"clades: no column {name!r} in {os.fspath(groups)!r}; "
                                     f"it has {', '.join(header)}")
            tip_col = header.index(tip_col) if isinstance(tip_col, str) else tip_col
            group_col = header.index(group_col) if isinstance(group_col, str) else group_col
        elif rows[0][tip_col] not in tips:          # a header line, or a first row that is not a tip
            rows = rows[1:]
        return {row[tip_col]: row[group_col] for row in rows if row[group_col].strip()}
    if not isinstance(groups, Mapping):
        raise TypeError("clades: groups is a {tip: group} or {group: [tips]} mapping, or the path "
                        "to a table of tips and groups")
    out: dict[str, str] = {}
    for key, value in groups.items():
        if isinstance(value, Iterable) and not isinstance(value, str):
            for tip in value:                       # {group: [tips]}
                out[str(tip)] = str(key)
        elif value is not None:
            out[str(key)] = str(value)              # {tip: group}
    return out


def _sides(tree, assign: dict[str, str], unrooted: bool):
    """Every side of every branch: ``(base node, side nodes thunk, size, group counts)``.

    The side below a branch is the subtree under it; the side above, on an unrooted tree, is all
    the rest, opening out from the branch's upper node."""
    nodes = list(tree.walk())
    below: dict[int, Counter] = {}
    size: dict[int, int] = {}
    for node in reversed(nodes):                   # children before parents
        counts: Counter = Counter()
        n = 0
        if node.is_leaf:
            n = 1
            group = assign.get(node.name)
            if group is not None:
                counts[group] += 1
        for child in node.children:
            counts += below[id(child)]
            n += size[id(child)]
        below[id(node)], size[id(node)] = counts, n
    total, everything = below[id(tree.root)], size[id(tree.root)]
    out = []
    for node in nodes:
        if node is tree.root:
            continue
        out.append((node, node, "below", size[id(node)], below[id(node)]))
        if unrooted:
            out.append((node.parent, node, "above", everything - size[id(node)],
                        total - below[id(node)]))
    return out


def _choose(tree, assign, unrooted: bool, most: float):
    """``{group: (base, cut, which, held)}`` for groups that get a fan, and what the others did."""
    total = Counter(assign.values())
    best: dict[str, tuple] = {}
    for base, cut, which, n, counts in _sides(tree, assign, unrooted):
        if not counts:
            continue
        group, held = counts.most_common(1)[0]
        if held != n:                               # not pure: some tip on this side is foreign
            continue
        if group not in best or held > best[group][3]:
            best[group] = (base, cut, which, held)
    fans, strays, scattered = {}, {}, {}
    for group, n in total.items():
        pick = best.get(group)
        if pick is not None and (pick[3] > most * n) and (pick[3] >= 2 or n == 1):
            fans[group] = pick
            if pick[3] < n:
                strays[group] = n - pick[3]
        else:
            held = pick[3] if pick else 0
            scattered[group] = (held, n, pick)
    return fans, strays, scattered


def _hull(points):
    """The convex hull, anticlockwise in screen terms (monotone chain)."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: list = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _wedge(points, base):
    """``(start, extent)`` of the angles the points cover around ``base``: everything but the widest
    empty wedge."""
    bx, by = base
    angles = sorted(math.atan2(y - by, x - bx) for x, y in points if math.hypot(x - bx, y - by) > 0.5)
    if not angles:
        return None, None
    if len(angles) == 1:
        return angles[0], 0.0
    gaps = [(angles[(i + 1) % len(angles)] - angles[i]) % (2 * math.pi) for i in range(len(angles))]
    widest = max(range(len(gaps)), key=gaps.__getitem__)
    return angles[(widest + 1) % len(angles)], (2 * math.pi - gaps[widest]) % (2 * math.pi)


def _rim(outline, base, angle):
    """Where a ray from ``base`` at ``angle`` last leaves the outline."""
    bx, by = base
    dx, dy = math.cos(angle), math.sin(angle)
    far = None
    n = len(outline)
    for i in range(n):
        (x0, y0), (x1, y1) = outline[i], outline[(i + 1) % n]
        ex, ey = x1 - x0, y1 - y0
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            continue
        t = ((x0 - bx) * ey - (y0 - by) * ex) / den
        u = ((x0 - bx) * dy - (y0 - by) * dx) / den
        if t > 0 and 0 <= u <= 1 and (far is None or t > far):
            far = t
    if far is None:
        return max(outline, key=lambda p: math.hypot(p[0] - bx, p[1] - by))
    return bx + far * dx, by + far * dy


def _neighbours(node):
    out = list(node.children)
    if node.parent is not None:
        out.append(node.parent)
    return out


def _reach(start, away):
    """``start`` and every node reached from it without crossing back to ``away``."""
    out, stack = [], [(start, away)]
    while stack:
        node, came = stack.pop()
        out.append(node)
        stack.extend((m, node) for m in _neighbours(node) if m is not came)
    return out


def _cubic(p0, c1, c2, p3, steps: int = 10):
    """Points along one cubic Bezier segment, the start left out."""
    out = []
    for k in range(1, steps + 1):
        s = k / steps
        m = 1 - s
        out.append((m ** 3 * p0[0] + 3 * m * m * s * c1[0] + 3 * m * s * s * c2[0] + s ** 3 * p3[0],
                    m ** 3 * p0[1] + 3 * m * m * s * c1[1] + 3 * m * s * s * c2[1] + s ** 3 * p3[1]))
    return out


def _bspline(ctrl):
    """A uniform cubic B-spline on ``ctrl``, as cubic Bezier segments ``(start, c1, c2, end)``.

    It passes near its control points rather than through them, and it never leaves the polygon
    they make. A point given three times in a row is one the curve passes through, with a corner."""
    out = []
    for i in range(len(ctrl) - 3):
        p0, p1, p2, p3 = ctrl[i:i + 4]
        out.append((((p0[0] + 4 * p1[0] + p2[0]) / 6, (p0[1] + 4 * p1[1] + p2[1]) / 6),
                    ((2 * p1[0] + p2[0]) / 3, (2 * p1[1] + p2[1]) / 3),
                    ((p1[0] + 2 * p2[0]) / 3, (p1[1] + 2 * p2[1]) / 3),
                    ((p1[0] + 4 * p2[0] + p3[0]) / 6, (p1[1] + 4 * p2[1] + p3[1]) / 6)))
    return out


#: The spacing of a hull's control points, as a proportion of its length from the crown. Wider
#: spacing makes a rounder shape, which has to stand further out to hold the corners it rounds.
_SMOOTH = 0.08

#: Sixteen directions to grow each branch point in, so a grown hull is round at its corners.
_TURNS = tuple((math.cos(k * math.pi / 8), math.sin(k * math.pi / 8)) for k in range(16))


def _hull_shape(points, crown, pad: float):
    """A group's hull: its SVG path, the same outline as a polygon, the angle it opens towards, and
    the point on its rim there.

    The shape has to hold every branch of the group with ``pad`` pixels to spare, and it has a
    point at the crown, two straight sides and a round end. It is a B-spline (:func:`_bspline`) on
    control points spaced evenly round the convex hull of the branches, with the crown given three
    times so the curve keeps its point there. A B-spline never leaves its control points' polygon,
    so it cannot swing out past them; it rounds each corner off instead. So the hull the control
    points sit on is grown by ``pad`` and by the least extra that lets the curve still hold the
    branches. No part of the shape is further from the branches than that, where a curve drawn
    through the corners and pulled out to hold the ones it missed bulged far past them (#144)."""
    base = _hull(points) or list(points)

    def grown(r):
        """The hull of the branches grown by ``r``, with the crown as its first corner."""
        hull = _hull([crown] + [(x + dx * r, y + dy * r) for x, y in base for dx, dy in _TURNS])
        k = hull.index(crown) if crown in hull else min(range(len(hull)),
                                                        key=lambda i: math.dist(hull[i], crown))
        return hull[k:] + hull[:k]

    held = grown(pad)
    if len(held) < 3:
        return None
    tip = held[0]
    gap = _SMOOTH * max(math.dist(tip, v) for v in held[1:])

    def shape(extra):
        """The curve on the hull grown by ``pad + extra``, and its outline as a polygon."""
        corners = grown(pad + extra)
        loop = corners + [corners[0]]
        # evenly spaced along the outline, from the crown round to it again; a corner between two
        # of them is left to the curve to round
        lengths = [math.dist(a, b) for a, b in zip(loop, loop[1:])]
        total = sum(lengths)
        count = max(4, round(total / gap))
        ctrl, edge, walked = [], 0, 0.0
        for k in range(1, count):
            at = total * k / count
            while walked + lengths[edge] < at:
                walked += lengths[edge]
                edge += 1
            a, b = loop[edge], loop[edge + 1]
            f = (at - walked) / lengths[edge] if lengths[edge] else 0.0
            ctrl.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
        # the first and the last segment run straight along a side, from the crown and back to it
        segments = _bspline([tip] * 3 + ctrl + [tip] * 3)
        outline = [tip, segments[0][3]]
        for seg in segments[1:-1]:
            outline += _cubic(*seg)
        return segments, outline

    def holds(outline):
        return all(_inside(x, y, outline) for x, y in held[1:])

    # the least extra that holds: double until it holds, then halve the interval between
    lo, hi = 0.0, 0.25 * gap
    segments, outline = shape(hi)
    while not holds(outline) and hi < 4 * gap:
        lo, hi = hi, 2 * hi
        segments, outline = shape(hi)
    if holds(outline):
        for _ in range(5):
            mid = (lo + hi) / 2
            tried = shape(mid)
            if holds(tried[1]):
                hi, (segments, outline) = mid, tried
            else:
                lo = mid
    else:
        # the hull itself, which holds everything by construction
        rim = held[1:]
        segments = ([(tip, tip, rim[0], rim[0])] + [(a, a, b, b) for a, b in zip(rim, rim[1:])]
                    + [(rim[-1], rim[-1], tip, tip)])
        outline = held
    start = segments[0][3]
    d = [f"M{tip[0]:.2f},{tip[1]:.2f}", f"L{start[0]:.2f},{start[1]:.2f}"]
    for _, c1, c2, end in segments[1:-1]:
        d.append(f"C{c1[0]:.2f},{c1[1]:.2f} {c2[0]:.2f},{c2[1]:.2f} {end[0]:.2f},{end[1]:.2f}")
    d.append("Z")
    begin, extent = _wedge(points, crown)
    mid = (begin + extent / 2) if begin is not None else 0.0
    return " ".join(d), outline, mid, _rim(outline, crown, mid)


def _bracket(tips, crown, gap: float = 6.0):
    """A bracket just past a few tips, bowed outward like ``(``: its SVG path, its points, the
    angle it faces, and its middle, where a leader line meets it.

    It runs across the direction the tips lie in from their crown, as wide as they are, at the
    distance of the furthest of them plus ``gap``."""
    cx = sum(x for x, _ in tips) / len(tips)
    cy = sum(y for _, y in tips) / len(tips)
    ux, uy = cx - crown[0], cy - crown[1]
    r = math.hypot(ux, uy)
    if r < 1e-6:
        ux, uy, r = 1.0, 0.0, 1.0
    ux, uy = ux / r, uy / r
    vx, vy = -uy, ux
    along = [(x - crown[0]) * ux + (y - crown[1]) * uy for x, y in tips]
    across = [(x - crown[0]) * vx + (y - crown[1]) * vy for x, y in tips]
    lo, hi = min(across) - 3.0, max(across) + 3.0
    if hi - lo < 8.0:
        mid_b = (lo + hi) / 2
        lo, hi = mid_b - 4.0, mid_b + 4.0
    depth = max(along) + gap
    bow = min(0.25 * (hi - lo), 8.0)

    def at(a, b):
        return (crown[0] + ux * a + vx * b, crown[1] + uy * a + vy * b)

    start, control, end = at(depth, lo), at(depth + 2 * bow, (lo + hi) / 2), at(depth, hi)
    points = []
    for k in range(11):
        s = k / 10
        m = 1 - s
        points.append((m * m * start[0] + 2 * m * s * control[0] + s * s * end[0],
                       m * m * start[1] + 2 * m * s * control[1] + s * s * end[1]))
    d = (f"M{start[0]:.2f},{start[1]:.2f} Q{control[0]:.2f},{control[1]:.2f} "
         f"{end[0]:.2f},{end[1]:.2f}")
    return d, points, math.atan2(uy, ux), points[5]


def _arc(tips, centre, gap: float, step: float):
    """An arc round the centre of a radial tree, just past a group's tips: its SVG path, its points,
    the angle of its middle, and its middle. It reaches ``step`` past the first and last tip, at the
    furthest tip's radius plus ``gap``."""
    cx, cy = centre
    raw = [math.atan2(y - cy, x - cx) for x, y in tips]
    ref = raw[0]
    angles = [ref + math.remainder(a - ref, math.tau) for a in raw]
    a0, a1 = min(angles) - step, max(angles) + step
    r = max(math.hypot(x - cx, y - cy) for x, y in tips) + gap
    points = [(cx + r * math.cos(a0 + (a1 - a0) * k / 20), cy + r * math.sin(a0 + (a1 - a0) * k / 20))
              for k in range(21)]
    large = 1 if a1 - a0 > math.pi else 0
    d = (f"M{points[0][0]:.2f},{points[0][1]:.2f} A{r:.2f},{r:.2f} 0 {large} 1 "
         f"{points[-1][0]:.2f},{points[-1][1]:.2f}")
    return d, points, (a0 + a1) / 2, points[10]


def _inside(x, y, polygon) -> bool:
    hit = False
    j = len(polygon) - 1
    for i, (xi, yi) in enumerate(polygon):
        xj, yj = polygon[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi:
            hit = not hit
        j = i
    return hit


def _box(x, y, wide, tall, anchor):
    x0 = x if anchor == "start" else x - wide
    return (x0 - 2, y - tall / 2 - 1, x0 + wide + 2, y + tall / 2 + 1)


#: The side of a cell in the grid of recorded boxes a group's name is checked against, in pixels.
_CELL = 40.0


def _cells(box):
    """The grid cells a pixel box ``(x0, y0, x1, y1)`` covers."""
    x0, y0, x1, y1 = box
    return [(i, j) for i in range(math.floor(x0 / _CELL), math.floor(x1 / _CELL) + 1)
            for j in range(math.floor(y0 / _CELL), math.floor(y1 / _CELL) + 1)]


def _recorded(canvas):
    """A test of whether a pixel box meets any box the layers drawn so far recorded with
    ``canvas.obstruct``: chips, tip names, keys, marks.

    There can be thousands of chips, so the boxes are filed in a coarse grid and a box only looks
    at the cells it covers."""
    grid: dict[tuple[int, int], list] = {}
    for ob in canvas.obstacles():
        for cell in _cells(ob):
            grid.setdefault(cell, []).append(ob)

    def blocked(box) -> bool:
        return any(_overlap(box, ob) for cell in _cells(box) for ob in grid.get(cell, ()))
    return blocked


def _overlap(a, b) -> bool:
    return bool(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3])


def _segment_in_box(a, b, box) -> bool:
    """Whether the segment from ``a`` to ``b`` meets the box (Liang-Barsky clipping)."""
    x0, y0, x1, y1 = box
    dx, dy = b[0] - a[0], b[1] - a[1]
    lo, hi = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if p == 0:
            if q < 0:
                return False
            continue
        r = q / p
        if p < 0:
            lo = max(lo, r)
        else:
            hi = min(hi, r)
        if lo > hi:
            return False
    return True


def _hits(box, points, polygons, clear: float = 5.0) -> bool:
    """Whether a name's box touches a node — with ``clear`` pixels to spare, for the mark a later
    layer may put on it — or any part of a hull: an edge through the box, however thin the hull, or
    the box sitting inside a wide one."""
    x0, y0, x1, y1 = box
    for x, y in points:
        if x0 - clear <= x <= x1 + clear and y0 - clear <= y <= y1 + clear:
            return True
    for poly in polygons:
        xs = [x for x, _ in poly]
        ys = [y for _, y in poly]
        if max(xs) < x0 or min(xs) > x1 or max(ys) < y0 or min(ys) > y1:
            continue
        if any(_segment_in_box(poly[i - 1], poly[i], box) for i in range(len(poly))):
            return True
        if _inside((x0 + x1) / 2, (y0 + y1) / 2, poly):
            return True
    return False


def _cuts(a, b, polygon) -> bool:
    """Whether the segment from ``a`` to ``b`` crosses an edge of ``polygon``."""
    xs = [x for x, _ in polygon]
    ys = [y for _, y in polygon]
    if (max(a[0], b[0]) < min(xs) or min(a[0], b[0]) > max(xs)
            or max(a[1], b[1]) < min(ys) or min(a[1], b[1]) > max(ys)):
        return False

    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    for i in range(len(polygon)):
        c, d = polygon[i - 1], polygon[i]
        if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
            return True
    return False


def _crosses(a, b, box) -> bool:
    """Whether the segment from ``a`` to ``b`` passes through ``box``."""
    x0, y0, x1, y1 = box
    for k in range(1, 20):
        s = k / 20
        x, y = a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    return False


def clades(groups, *, columns=(0, 1), color: str = "#7E9CB8", palette: dict | None = None,
           opacity: float = 1.0, stroke: str | None = "#2B2B2B", stroke_width: float = 0.7,
           most: float = 0.5, pad: float = 3.0, labels=True, label_size: float | None = None,
           label_color: str | None = None, gap: float = 14.0, leader_color: str = "#9a9a9a",
           leader_width: float = 0.8, scattered: str = "bracket", bracket_color: str = "#8a8a8a",
           bracket_width: float = 1.0, quiet: bool = False, shape: str = "leaf",
           avoid_other_tips: bool = False):
    """Shade each named group of tips with a hull and name it outside the tree. Returns a layer.

    ``groups`` is ``{tip: group}``, ``{group: [tips]}``, or the path to a TSV or CSV of tips and
    groups. For a table, ``columns`` names the tip column and the group column, as header names or
    as 0-based positions (the first two by default, with a header line skipped on its own). Tips the
    table leaves out belong to no group, and they count as foreign inside any group's fan.

    Each group that holds more than ``most`` of its tips on one clean side of one branch is shaded
    with a hull: a point at its crown, straight sides, and a round end ``pad`` pixels past its
    outermost branches, and a few pixels more where it rounds a corner, so it reads as the stretch
    of tree the group occupies. The hull is drawn
    **behind** the branches. ``color`` fills every hull, or ``palette={group: colour}`` gives some
    their own; ``stroke`` is the thin outline, ``None`` for none. Thin branches suit it:
    ``Style(branch_width=0.7)``. Draw the tree equal-angle — ``layout="unrooted"`` without
    ``daylight`` — where a group's branches sit in a slice of their own and its hull covers no one
    else's; any tip a hull does cover is counted in the warning.

    The name goes outside the tree, in line with its fan and pushed out until it clears every
    branch, fan and name drawn before it, with a leader line back to the fan's rim. It also clears
    what the layers added before ``clades`` drew and recorded, such as ``tip_track`` rings and tip
    names, so add those first. ``labels=False``
    writes none, and ``labels={group: text}`` writes something else, leaving out any group the dict
    does not name. A group of a single tip gets its name and leader but no hull.

    A group too scattered for a hull is still named. Its biggest clean piece — the branch holding
    the most of its tips and no one else's — gets a thin bracket just past those tips, bowed outward
    like ``(``, and the name goes beside it with a leader line, placed as a hull's name is.
    ``scattered="none"`` leaves such groups out.

    ``shape="bracket"`` marks every group that way, not only the scattered ones: a bracket past the
    group's tips instead of a hull behind its branches. Brackets cover no one else's tips and leave
    the area of the tree free for ``tip_track`` rings, which they stand outside of when the rings are
    added first. ``shape="leaf"``, the default, draws the hulls.

    ``avoid_other_tips=True`` keeps a hull off the tips of other groups. A hull that would cover one
    is drawn again tighter, at half of ``pad``, a quarter, then none; the other hulls keep their
    ``pad``. A group whose tightest hull still covers another group's tip gets a bracket instead,
    and the warning names it.

    What could not be shown cleanly is said in one warning, by group: the tips left outside a group's
    hull, the scattered groups and how much of each its bracket holds, and any tip of another group a
    hull covers. ``quiet=True`` says nothing.

    On a rectangular or diagonal tree growing right or left, the groups become a strip beside the
    tips instead: one bar in the group's colour for each run of its tips, set past the tip names and
    anything else drawn before ``clades``, and the group's name beside its largest run. A group need
    not be one clade, so a group split over the tree gets a bar for each piece and one name. Names
    that would overlap are moved apart, with a leader to their bar. ``most``, ``pad`` and
    ``scattered`` are for the hulls of the round layouts, and are not used on the strip. To shade
    one clade as a box behind its branches, use :func:`highlight_clade`."""
    if shape not in ("leaf", "bracket"):
        raise ValueError(f"clades: shape is 'leaf' or 'bracket', not {shape!r}")
    if scattered not in ("bracket", "none"):
        raise ValueError(f"clades: scattered is 'bracket' or 'none', not {scattered!r}")
    scattered_as = scattered
    if not 0.0 <= most < 1.0:
        raise ValueError("clades: most is a share of a group's tips, at least 0 and below 1")
    token = object()

    def plan(canvas, tree, layout, style):
        # kept on the canvas, which the fan and the names share: an id() of a canvas is reused once
        # the trial canvas the figure measures its margins on is freed, and a cache keyed on it hands
        # the final drawing the trial's pixel positions
        state = canvas.__dict__.setdefault("_clade_plans", {})
        if token in state:
            return state[token]
        tips = {leaf.name for leaf in tree.leaves}
        assign = _assignment(groups, columns, tips)
        missing = sorted(set(assign) - tips)
        assign = {t: g for t, g in assign.items() if t in tips}
        if not assign:
            raise ValueError("clades: no tip of this tree is in the table of groups")
        fans, strays, scattered = _choose(tree, assign, layout.kind == "unrooted", most)
        px = {id(n): (canvas.px(layout.x(n)), canvas.py(layout.y(n))) for n in tree.walk()}
        pieces: dict = {}                     # group -> (its tips' pixels, its crown's pixel)
        if shape == "bracket":
            for group, (base, cut, which, held) in fans.items():
                away = cut.parent if which == "below" else cut
                piece = [n for n in _reach(base, away) if n.is_leaf]
                pieces[group] = ([px[id(leaf)] for leaf in piece], px[id(base)], held,
                                 [leaf.name for leaf in piece])
            fans = {}
        shapes = {}
        covered: dict[str, int] = {}
        unsafe: dict[str, int] = {}            # groups given a bracket, as no hull left others out
        for group, (base, cut, which, held) in fans.items():
            away = cut.parent if which == "below" else cut
            nodes = _reach(base, away)
            if held == 1:
                leaf = next(n for n in nodes if n.is_leaf)
                shapes[group] = (None, None, None, px[id(leaf)], 1)
                continue
            own = {id(n) for n in nodes}
            foreign = [px[id(n)] for n in tree.leaves if id(n) not in own]
            # with avoid_other_tips, a hull that covers another group's tip is tried again tighter,
            # down to no padding at all; the other hulls keep theirs (#157)
            tries = [pad, pad / 2, pad / 4, 0.0] if avoid_other_tips and pad > 0 else [pad]
            for tight in tries:
                drawn = _hull_shape([px[id(n)] for n in nodes if n is not base], px[id(base)],
                                    tight)
                if drawn is None:
                    break
                hit = sum(1 for x, y in foreign if _inside(x, y, drawn[1]))
                if not hit:
                    break
            if drawn is None:
                continue
            if hit and avoid_other_tips:
                # no hull leaves the other tips out: the group is marked with a bracket instead
                pieces[group] = ([px[id(n)] for n in nodes if n.is_leaf], px[id(base)], held,
                                 [n.name for n in nodes if n.is_leaf])
                unsafe[group] = hit
                continue
            d, outline, mid, rim = drawn
            shapes[group] = (d, outline, mid, rim, held)
            if hit:
                covered[group] = hit
        members = {}
        for group, (base, cut, which, held) in fans.items():
            away = cut.parent if which == "below" else cut
            members[group] = [n.name for n in _reach(base, away) if n.is_leaf]
        brackets = {}
        if scattered_as == "bracket":
            for group, (held, n, pick) in scattered.items():
                if pick is None:
                    continue
                base, cut, which, _ = pick
                away = cut.parent if which == "below" else cut
                piece = [n for n in _reach(base, away) if n.is_leaf]
                pieces[group] = ([px[id(leaf)] for leaf in piece], px[id(base)], held,
                                 [leaf.name for leaf in piece])
        for group, (tips_px, crown, held, names) in pieces.items():
            d, points, mid, rim = _bracket(tips_px, crown)
            brackets[group] = (d, points, mid, rim, held)
            members[group] = names
        if not quiet:
            _warn(missing, strays, scattered, covered, bracketed=bool(brackets), unsafe=unsafe)
        state[token] = {"shapes": shapes, "brackets": brackets, "members": members,
                        "points": list(px.values()), "pieces": pieces}
        return state[token]

    def strip(canvas, tree, layout, style):
        """The groups as bars beside the tips of a flat tree, each group named once (#147)."""
        if not layout.grows_along_x:
            raise ValueError(f"clades on a {layout.kind} tree draws its strip beside the tips, which "
                             f"needs a tree growing right or left; got "
                             f"orientation={layout.orientation!r}")
        tips = {leaf.name for leaf in tree.leaves}
        assign = _assignment(groups, columns, tips)
        missing = sorted(set(assign) - tips)
        assign = {t: g for t, g in assign.items() if t in tips}
        if not assign:
            raise ValueError("clades: no tip of this tree is in the table of groups")
        if not quiet:
            _warn(missing, {}, {}, {})
        sign = -1.0 if layout.orientation == "left" else 1.0
        rows = sorted(((canvas.py(layout.y(leaf)), canvas.px(layout.x(leaf)), leaf.name)
                       for leaf in tree.leaves))
        step = min((b[0] - a[0] for a, b in zip(rows, rows[1:])), default=12.0)
        runs: list[list] = []                       # [group, first row y, last row y, tips]
        for y, _, name in rows:
            group = assign.get(name)
            if runs and group is not None and runs[-1][0] == group:
                runs[-1][2], runs[-1][3] = y, runs[-1][3] + 1
            elif group is not None:
                runs.append([group, y, y, 1])
            else:
                runs.append([None, y, y, 0])
        edge = max(x for _, x, _ in rows) if sign > 0 else min(x for _, x, _ in rows)
        bar = past_recorded(canvas, rows[0][0] - step, rows[-1][0] + step, edge, sign) + sign * 6.0
        width = 6.0
        left = bar if sign > 0 else bar - width
        for group, y0, y1, _ in runs:
            if group is None:
                continue
            top, bottom = y0 - step / 2 + 0.75, y1 + step / 2 - 0.75
            canvas.raw_rect(left, top, width, bottom - top, fill=(palette or {}).get(group, color),
                            stroke=stroke or "none", stroke_width=stroke_width if stroke else 0.0,
                            opacity=opacity)
            canvas.obstruct(left, top, left + width, bottom)
            canvas.claim_box(left, top, left + width, bottom)
        if not labels:
            return
        said = labels if isinstance(labels, dict) else None
        fs = label_size if label_size is not None else style.font_size
        family = style.label_family or style.font_family
        largest: dict = {}
        for group, y0, y1, n in runs:
            if group is not None and (group not in largest or n > largest[group][2]):
                largest[group] = ((y0 + y1) / 2, group, n)
        names = []
        for mid, group, _ in sorted(largest.values()):
            text = said.get(group) if said is not None else group
            if text:
                names.append((mid, group, str(text)))
        if not names:
            return
        placed = spread_line([m for m, _, _ in names], [fs * 0.6] * len(names), 2.0)
        x = left + width + 6.0 if sign > 0 else left - 6.0
        anchor = "start" if sign > 0 else "end"
        for (mid, group, text), y in zip(names, placed):
            if abs(y - mid) > 1.5:              # moved off its bar: a leader says which bar it names
                outer = left + width if sign > 0 else left
                canvas.raw_line(outer + sign * 1.0, mid, x - sign * 2.0, y, leader_color,
                                leader_width)
            canvas.raw_text(x, y, text, anchor=anchor, size=fs,
                            color=label_color or (palette or {}).get(group, "#333333"),
                            family=style.label_family)
            canvas.claim_text(x, y, text_width(text, family=family, size=fs), fs, anchor=anchor)

    def behind(canvas, tree, layout, style):
        if layout.kind not in _ROUND:
            return
        drawn = plan(canvas, tree, layout, style)
        for group, (d, _, _, _, _) in drawn["shapes"].items():
            if d is not None:
                canvas.raw_path(d, fill=(palette or {}).get(group, color), opacity=opacity,
                                stroke=stroke or "none", stroke_width=stroke_width if stroke else 0.0)

    def layer(canvas, tree, layout, style):
        if layout.kind not in _ROUND:
            if layout.kind not in ("rectangular", "diagonal"):
                raise ValueError(f"clades does not draw on the {layout.kind!r} layout")
            strip(canvas, tree, layout, style)
            return
        drawn = plan(canvas, tree, layout, style)
        # a bracket stands outside what the layers before this one recorded, such as the chips of
        # a tip_track ring, which were not there when the plan was made (#136)
        blocked_now = _recorded(canvas)
        if layout.kind == "radial":
            # on a radial tree the bracket is an arc round the centre, as round tree figures mark a
            # clade; it reaches a little less than halfway to the next tip on each side
            centre = (canvas.px(0.0), canvas.py(0.0))
            step = 0.4 * _tip_step(tree, layout)

            def mark(tips_px, crown, push):
                return _arc(tips_px, centre, push, step)
        else:
            mark = _bracket
        for group, (tips_px, crown, held, _) in drawn["pieces"].items():
            push = 6.0
            d, points, mid, rim = mark(tips_px, crown, push)
            while push < 400 and any(blocked_now((x - 4, y - 4, x + 4, y + 4)) for x, y in points):
                push += 3.0
                d, points, mid, rim = mark(tips_px, crown, push)
            drawn["brackets"][group] = (d, points, mid, rim, held)
        for d, points, _, _, _ in drawn["brackets"].values():
            canvas.raw_path(d, stroke=bracket_color, stroke_width=bracket_width)
            xs, ys = [x for x, _ in points], [y for _, y in points]
            canvas.claim_box(min(xs), min(ys), max(xs), max(ys))
        if not labels:
            return
        said = labels if isinstance(labels, dict) else None
        fs = label_size if label_size is not None else style.font_size
        family = style.label_family or style.font_family
        polygons = [s[1] for s in drawn["shapes"].values() if s[1] is not None]
        polygons += [b[1] for b in drawn["brackets"].values()]
        points = drawn["points"]
        xs = [x for x, _ in points]
        ys = [y for _, y in points]
        centre = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        placed: list[tuple] = []        # (box, leader)
        # what the layers before this one drew and recorded: the chips of a tip_track ring, tip
        # names, keys. A name clears them as it clears the branches (#135)
        blocked = _recorded(canvas)
        # the biggest fans first, so the names that matter most get the places nearest their fans
        order = sorted(list(drawn["shapes"].items()) + list(drawn["brackets"].items()),
                       key=lambda kv: -kv[1][4])
        others = [(g, s[1]) for g, s in order if s[1] is not None]
        for group, (_, _, mid, rim, _) in order:
            text = said.get(group) if said is not None else group
            if not text:
                continue
            text = str(text)
            ax, ay = rim
            if mid is None:                        # a single tip: out from the tree's middle
                mid = math.atan2(ay - centre[1], ax - centre[0])
            wide = text_width(text, family=family, size=fs)
            best = None
            # straight out from the hull first, then a little to either side: the nearest clear
            # place wins, so a crowded name moves sideways rather than out on a long leader, and
            # one whose leader would cross another group's hull loses to any that does not
            for turn in (0, 6, -6, 12, -12, 18, -18, 26, -26, 35, -35):
                a = mid + math.radians(turn)
                ux, uy = math.cos(a), math.sin(a)
                anchor = "start" if ux >= 0 else "end"
                dist = gap
                while dist < 1500:
                    lx, ly = ax + ux * dist, ay + uy * dist
                    box = _box(lx, ly, wide, fs, anchor)
                    if not (_hits(box, points, polygons) or blocked(box)
                            or any(_overlap(box, b) or _crosses((ax, ay), (lx, ly), b)
                                   for b, _ in placed)
                            or any(_crosses(a0, a1, box) for _, (a0, a1) in placed)):
                        break
                    dist += 3.0
                cost = dist + abs(turn) * 1.5
                # a leader drawn across another group's hull reads as pointing at it
                if any(g != group and _cuts((ax, ay), (lx, ly), poly) for g, poly in others):
                    cost += 10000.0
                if best is None or cost < best[0]:
                    best = (cost, lx, ly, ux, uy, anchor, box)
                if turn == 0 and cost <= gap + 6:
                    break
            _, lx, ly, ux, uy, anchor, box = best
            placed.append((box, ((ax, ay), (lx, ly))))
            canvas.raw_line(ax, ay, lx - ux * 3, ly - uy * 3, leader_color, leader_width)
            canvas.raw_text(lx, ly, text, anchor=anchor, size=fs,
                            color=label_color or (palette or {}).get(group, "#333333"),
                            family=style.label_family)
            # a little more than the name itself, so the page does not end at its last letter
            canvas.claim_text(lx + (6 if anchor == "start" else -6), ly, wide + 12, fs, anchor=anchor)

    layer.behind = behind  # type: ignore[attr-defined]
    return layer


def _warn(missing, strays, scattered, covered, bracketed: bool = False,
          unsafe: dict | None = None) -> None:
    said = []
    if scattered:
        parts = [f"{g} ({held} of {n} in its best clean branch)" if held else f"{g} (no clean branch)"
                 for g, (held, n, _) in sorted(scattered.items(), key=lambda kv: -kv[1][1])]
        if bracketed:
            said.append(f"{len(scattered)} group(s) are too scattered over the tree for a hull; each "
                        f"is named with a bracket on its best clean branch: {', '.join(parts)}. "
                        f"Mark their tips to show the rest.")
        else:
            said.append(f"{len(scattered)} group(s) are too scattered over the tree for a hull and "
                        f"get none: {', '.join(parts)}. Colour their branches or mark their tips "
                        f"instead.")
    if strays:
        parts = [f"{g} {n}" for g, n in sorted(strays.items(), key=lambda kv: -kv[1])]
        said.append(f"Tips outside their group's mark: {', '.join(parts)}.")
    if covered:
        parts = [f"{g} {n}" for g, n in sorted(covered.items(), key=lambda kv: -kv[1])]
        said.append(f"Leaves that cover tips of other groups: {', '.join(parts)}. On "
                    f"layout='unrooted' without daylight, or with daylight='backbone', each group "
                    f"has a slice of its own.")
    if unsafe:
        parts = [f"{g} {n}" for g, n in sorted(unsafe.items(), key=lambda kv: -kv[1])]
        said.append(f"Groups with a bracket, as even a hull with no padding covers tips of other "
                    f"groups: {', '.join(parts)}.")
    if missing:
        shown = ", ".join(missing[:5]) + (", …" if len(missing) > 5 else "")
        said.append(f"{len(missing)} name(s) in the table are not tips of this tree: {shown}.")
    if said:
        warnings.warn("clades: " + " ".join(said), stacklevel=3)
