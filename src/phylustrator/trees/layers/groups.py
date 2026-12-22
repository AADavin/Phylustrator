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


def _through(ctrl):
    """A centripetal Catmull-Rom curve through ``ctrl[1:-1]``, as cubic Bezier segments
    ``(start, c1, c2, end)``; ``ctrl[0]`` and ``ctrl[-1]`` only set the end tangents. Centripetal —
    each span weighted by the square root of its length — is the form that never loops or cusps
    when the control points are unevenly spaced, as a hull's are."""
    out = []
    for i in range(1, len(ctrl) - 2):
        p0, p1, p2, p3 = ctrl[i - 1], ctrl[i], ctrl[i + 1], ctrl[i + 2]
        d1 = max(math.dist(p0, p1), 1e-6) ** 0.5
        d2 = max(math.dist(p1, p2), 1e-6) ** 0.5
        d3 = max(math.dist(p2, p3), 1e-6) ** 0.5
        c1 = tuple((d1 * d1 * p2[k] - d2 * d2 * p0[k] + (2 * d1 * d1 + 3 * d1 * d2 + d2 * d2) * p1[k])
                   / (3 * d1 * (d1 + d2)) for k in (0, 1))
        c2 = tuple((d3 * d3 * p1[k] - d2 * d2 * p3[k] + (2 * d3 * d3 + 3 * d3 * d2 + d2 * d2) * p2[k])
                   / (3 * d3 * (d3 + d2)) for k in (0, 1))
        out.append((p1, c1, c2, p2))
    return out


def _nearest(point, polygon):
    """The point of a closed polygon's edges nearest ``point``."""
    best, far = polygon[0], math.inf
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = dx * dx + dy * dy
        s = 0.0 if length == 0 else max(0.0, min(1.0, ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / length))
        q = (a[0] + dx * s, a[1] + dy * s)
        gap = math.dist(point, q)
        if gap < far:
            best, far = q, gap
    return best


def _hull_shape(points, crown, pad: float):
    """A group's hull: its SVG path, the same outline as a polygon, the angle it opens towards, and
    the point on its rim there.

    The outline is the convex hull of the group's branches, grown by ``pad``, with the crown as one
    corner. That hull has many corners packed close together, and a curve through all of them would
    only trace it; so the rim is thinned to a few control points first, and drawn through them as a
    smooth curve (:func:`_through`). Where the curve leaves out a corner the thinning dropped, the
    control points either side of it are pulled towards it until it holds every one: no branch pokes
    out of its own hull, and the hull stays round rather than tracing its corners. The
    crown stands in for the control point before the first and after the last, so the two sides
    leave it straight and turn into the rim without a kink."""
    grow = ((1, 0), (-1, 0), (0, 1), (0, -1), (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7))
    grown = [crown] + [(x + dx * pad, y + dy * pad) for x, y in points for dx, dy in grow]
    hull = _hull(grown)
    if len(hull) < 3:
        return None
    k = hull.index(crown) if crown in hull else min(range(len(hull)),
                                                    key=lambda i: math.dist(hull[i], crown))
    hull = hull[k:] + hull[:k]
    tip, rim = hull[0], hull[1:]
    span = max(math.dist(tip, v) for v in rim)
    keep = [0]
    for i in range(1, len(rim) - 1):
        if math.dist(rim[i], rim[keep[-1]]) >= 0.14 * span:
            keep.append(i)
    if len(keep) > 1 and math.dist(rim[-1], rim[keep[-1]]) < 0.07 * span:
        keep.pop()
    keep.append(len(rim) - 1)
    def trace(ctrl):
        segments = _through([tip] + ctrl + [tip])
        outline = [tip, ctrl[0]]
        for seg in segments:
            outline += _cubic(*seg)
        return segments, outline

    def missed(outline, skip):
        return [i for i in range(len(rim)) if i not in skip and not _inside(*rim[i], outline)]

    ctrl = [rim[i] for i in keep]
    segments, outline = trace(ctrl)
    out = missed(outline, set(keep))
    for _ in range(80):
        if not out:
            break
        # a corner the curve misses: pull the two control points either side of it towards it, the
        # nearer one harder, by what it misses by — the hull grows only where something stuck out
        for i in out:
            near = _nearest(rim[i], outline)
            miss = max(math.dist(rim[i], near), 1e-6)
            ux, uy = (rim[i][0] - near[0]) / miss, (rim[i][1] - near[1]) / miss
            after = next((j for j, k in enumerate(keep) if k > i), len(keep) - 1)
            before = max(after - 1, 0)
            span_k = max(keep[after] - keep[before], 1)
            for j, w in ((before, (keep[after] - i) / span_k), (after, (i - keep[before]) / span_k)):
                step = (miss + 0.5) * w
                ctrl[j] = (ctrl[j][0] + ux * step, ctrl[j][1] + uy * step)
        if any(math.dist(tip, c) > 2 * span for c in ctrl):
            break                                   # running away: give up on pulling
        segments, outline = trace(ctrl)
        out = missed(outline, set(keep))
    # still a corner out: put corners back instead, the furthest out first, which ends at worst
    # with every corner of the hull a control point
    if out:
        ctrl = [rim[i] for i in keep]
        while True:
            segments, outline = trace(ctrl)
            out = missed(outline, set(keep))
            if not out or len(keep) == len(rim):
                break
            keep = sorted(keep + [max(out, key=lambda i: math.dist(rim[i], _nearest(rim[i], outline)))])
            ctrl = [rim[i] for i in keep]
    if out or any(not _inside(x, y, outline) for x, y in points):
        # the hull itself, which holds everything by construction
        segments = [(a, a, b, b) for a, b in zip(rim, rim[1:])]
        outline = [tip] + rim
        ctrl = rim
    d = [f"M{tip[0]:.2f},{tip[1]:.2f}", f"L{ctrl[0][0]:.2f},{ctrl[0][1]:.2f}"]
    for _, c1, c2, end in segments:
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
           bracket_width: float = 1.0, quiet: bool = False):
    """Shade each named group of tips with a hull and name it outside the tree. Returns a layer.

    ``groups`` is ``{tip: group}``, ``{group: [tips]}``, or the path to a TSV or CSV of tips and
    groups. For a table, ``columns`` names the tip column and the group column, as header names or
    as 0-based positions (the first two by default, with a header line skipped on its own). Tips the
    table leaves out belong to no group, and they count as foreign inside any group's fan.

    Each group that holds more than ``most`` of its tips on one clean side of one branch is shaded
    with a hull: a point at its crown, straight sides, and a round end ``pad`` pixels past its
    outermost branches, so it reads as the stretch of tree the group occupies. The hull is drawn
    **behind** the branches. ``color`` fills every hull, or ``palette={group: colour}`` gives some
    their own; ``stroke`` is the thin outline, ``None`` for none. Thin branches suit it:
    ``Style(branch_width=0.7)``. Draw the tree equal-angle — ``layout="unrooted"`` without
    ``daylight`` — where a group's branches sit in a slice of their own and its hull covers no one
    else's; any tip a hull does cover is counted in the warning.

    The name goes outside the tree, in line with its fan and pushed out until it clears every
    branch, fan and name drawn before it, with a leader line back to the fan's rim. ``labels=False``
    writes none, and ``labels={group: text}`` writes something else, leaving out any group the dict
    does not name. A group of a single tip gets its name and leader but no hull.

    A group too scattered for a hull is still named. Its biggest clean piece — the branch holding
    the most of its tips and no one else's — gets a thin bracket just past those tips, bowed outward
    like ``(``, and the name goes beside it with a leader line, placed as a hull's name is.
    ``scattered="none"`` leaves such groups out.

    What could not be shown cleanly is said in one warning, by group: the tips left outside a group's
    hull, the scattered groups and how much of each its bracket holds, and any tip of another group a
    hull covers. ``quiet=True`` says nothing.

    Round layouts only — ``unrooted`` and ``radial``. A rectangular tree's clades are boxes, which
    :func:`highlight_clade` draws."""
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
        if layout.kind not in _ROUND:
            raise ValueError(f"clades needs a round layout — unrooted or radial; got {layout.kind!r}. "
                             f"On a rectangular tree a clade is a box: highlight_clade draws it")
        tips = {leaf.name for leaf in tree.leaves}
        assign = _assignment(groups, columns, tips)
        missing = sorted(set(assign) - tips)
        assign = {t: g for t, g in assign.items() if t in tips}
        if not assign:
            raise ValueError("clades: no tip of this tree is in the table of groups")
        fans, strays, scattered = _choose(tree, assign, layout.kind == "unrooted", most)
        px = {id(n): (canvas.px(layout.x(n)), canvas.py(layout.y(n))) for n in tree.walk()}
        shapes = {}
        covered: dict[str, int] = {}
        for group, (base, cut, which, held) in fans.items():
            away = cut.parent if which == "below" else cut
            nodes = _reach(base, away)
            if held == 1:
                leaf = next(n for n in nodes if n.is_leaf)
                shapes[group] = (None, None, None, px[id(leaf)], 1)
                continue
            drawn = _hull_shape([px[id(n)] for n in nodes if n is not base], px[id(base)], pad)
            if drawn is None:
                continue
            d, outline, mid, rim = drawn
            shapes[group] = (d, outline, mid, rim, held)
            own = {id(n) for n in nodes}
            hit = sum(1 for n in tree.leaves if id(n) not in own and _inside(*px[id(n)], outline))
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
                d, points, mid, rim = _bracket([px[id(leaf)] for leaf in piece], px[id(base)])
                brackets[group] = (d, points, mid, rim, held)
                members[group] = [leaf.name for leaf in piece]
        if not quiet:
            _warn(missing, strays, scattered, covered, bracketed=bool(brackets))
        state[token] = {"shapes": shapes, "brackets": brackets, "members": members,
                        "points": list(px.values())}
        return state[token]

    def behind(canvas, tree, layout, style):
        drawn = plan(canvas, tree, layout, style)
        for group, (d, _, _, _, _) in drawn["shapes"].items():
            if d is not None:
                canvas.raw_path(d, fill=(palette or {}).get(group, color), opacity=opacity,
                                stroke=stroke or "none", stroke_width=stroke_width if stroke else 0.0)

    def layer(canvas, tree, layout, style):
        drawn = plan(canvas, tree, layout, style)
        for d, _, _, _, _ in drawn["brackets"].values():
            canvas.raw_path(d, stroke=bracket_color, stroke_width=bracket_width)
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
                    if not (_hits(box, points, polygons)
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


def _warn(missing, strays, scattered, covered, bracketed: bool = False) -> None:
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
        said.append(f"Tips outside their group's hull: {', '.join(parts)}.")
    if covered:
        parts = [f"{g} {n}" for g, n in sorted(covered.items(), key=lambda kv: -kv[1])]
        said.append(f"Leaves that cover tips of other groups: {', '.join(parts)}. On "
                    f"layout='unrooted' without daylight, or with daylight='backbone', each group "
                    f"has a slice of its own.")
    if missing:
        shown = ", ".join(missing[:5]) + (", …" if len(missing) > 5 else "")
        said.append(f"{len(missing)} name(s) in the table are not tips of this tree: {shown}.")
    if said:
        warnings.warn("clades: " + " ".join(said), stacklevel=3)
