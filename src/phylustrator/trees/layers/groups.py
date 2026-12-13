"""Named groups of tips, shaded as fans and named in the margin — the family-tree figure.

A gene tree arrives with a table that says which tip belongs to which group, not with named
nodes. :func:`clades` takes that table as it is, finds the stretch of tree each group occupies,
shades it as a fan opening out from the group's own crown, and writes the group's name outside
the tree with a leader line back to its fan.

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
            scattered[group] = (held, n)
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


def _rounded(hull, pad: float):
    """The hull grown by ``pad`` all round, its corners turned into arcs."""
    out = []
    n = len(hull)
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = hull[i - 1], hull[i], hull[(i + 1) % n]
        a_in = math.atan2(y1 - y0, x1 - x0) - math.pi / 2      # outward normal of the edge in
        a_out = math.atan2(y2 - y1, x2 - x1) - math.pi / 2     # and of the edge out
        turn = (a_out - a_in) % (2 * math.pi)
        if turn > math.pi:                                     # the hull winds the other way
            turn -= 2 * math.pi
        steps = max(1, int(abs(turn) / math.radians(12)))
        for k in range(steps + 1):
            a = a_in + turn * k / steps
            out.append((x1 + pad * math.cos(a), y1 + pad * math.sin(a)))
    return out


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


def _clean(outline, probes) -> bool:
    """No probe — another group's node or the middle of its branch — falls inside the outline."""
    xs = [x for x, _ in outline]
    ys = [y for _, y in outline]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    return not any(x0 <= x <= x1 and y0 <= y <= y1 and _inside(x, y, outline) for x, y in probes)


def _pieces(anchor, start, away, px, probes, pad: float, depth: int = 0) -> list:
    """The outlines that together shade the part of a fan from ``anchor`` out through ``start``.

    One rounded convex outline when it takes in nothing of another group's. When it would, the part
    splits at ``start`` into the branch in from the anchor and one part per branch going out,
    each tried the same way: a fan with a neighbour lying across its open side ends up hugging its
    own branches there and stays round everywhere else."""
    nodes = _reach(start, away)
    pts = [px[id(n)] for n in nodes] + [anchor]
    begin, extent = _wedge(pts, anchor)
    if begin is not None and extent <= math.pi:
        outline = _rounded(_hull(pts), pad)
        if len(outline) >= 3 and _clean(outline, probes):
            return [outline]
    here = px[id(start)]
    out = []
    if math.hypot(here[0] - anchor[0], here[1] - anchor[1]) > 0.5:
        out.append(_rounded(_hull([anchor, here]), pad))
    if start.is_leaf or depth > 200:
        return out
    for m in _neighbours(start):
        if m is not away:
            out += _pieces(here, m, start, px, probes, pad, depth + 1)
    return out


def _fan(tree, base, away, px, pad: float):
    """A group's fan: its outlines, the angle it opens towards, and the point on its rim there."""
    nodes = _reach(base, away)
    inside = {id(n) for n in nodes}
    probes = [px[id(n)] for n in tree.walk() if id(n) not in inside]
    for n in tree.walk():                          # a long branch of another group's crosses a fan
        if n.parent is not None and id(n) not in inside and id(n.parent) not in inside:
            (xa, ya), (xb, yb) = px[id(n)], px[id(n.parent)]
            probes.append(((xa + xb) / 2, (ya + yb) / 2))
    origin = px[id(base)]
    pieces = _pieces(origin, base, away, px, probes, pad)
    begin, extent = _wedge([px[id(n)] for n in nodes if n is not base], origin)
    if not pieces or begin is None:
        return None, None, None
    mid = begin + extent / 2
    rims = [_rim(piece, origin, mid) for piece in pieces]
    rim = max(rims, key=lambda r: math.hypot(r[0] - origin[0], r[1] - origin[1]))
    return pieces, mid, rim


def _envelope(points, base, pad: float, start: float, extent: float):
    """A rim that follows the branches' reach around ``base``, smoothed, for a wide fan."""
    bx, by = base
    polar = [((math.atan2(y - by, x - bx) - start) % (2 * math.pi), math.hypot(x - bx, y - by))
             for x, y in points if math.hypot(x - bx, y - by) > 0.5]
    steps = max(24, int(math.degrees(extent) / 2.5))
    window = max(extent / steps * 4, math.radians(6))
    rim = []
    for k in range(steps + 1):
        a = extent * k / steps
        r = max((rt * math.cos(abs(t - a)) for t, rt in polar if abs(t - a) <= window), default=0.0)
        rim.append(r)
    for _ in range(3):                             # smoothing that never shrinks the rim
        rim = [max(rim[k], (rim[max(k - 1, 0)] + rim[k] + rim[min(k + 1, steps)]) / 3)
               for k in range(steps + 1)]
    outline = [(bx, by)]
    for k, r in enumerate(rim):
        a = start + extent * k / steps
        outline.append((bx + (r + pad) * math.cos(a), by + (r + pad) * math.sin(a)))
    return outline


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


def _hits(box, points, polygons) -> bool:
    x0, y0, x1, y1 = box
    for x, y in points:
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    probes = [(x0, y0), (x1, y0), (x0, y1), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2)]
    return any(_inside(px, py, poly) for poly in polygons for px, py in probes)


def clades(groups, *, columns=(0, 1), color: str = "#8FAAC2", palette: dict | None = None,
           opacity: float = 0.75, stroke: str | None = "#6F8CA6", stroke_width: float = 0.8,
           most: float = 0.5, pad: float = 6.0, labels=True, label_size: float | None = None,
           label_color: str | None = None, gap: float = 14.0, leader_color: str = "#9a9a9a",
           leader_width: float = 0.8, quiet: bool = False):
    """Shade each named group of tips as a fan and name it outside the tree. Returns a layer.

    ``groups`` is ``{tip: group}``, ``{group: [tips]}``, or the path to a TSV or CSV of tips and
    groups. For a table, ``columns`` names the tip column and the group column, as header names or
    as 0-based positions (the first two by default, with a header line skipped on its own). Tips the
    table leaves out belong to no group, and they count as foreign inside any group's fan.

    Each group that holds more than ``most`` of its tips on one clean side of one branch is shaded
    from its crown out to a rim just past its outermost tips, so a fan reads as the stretch of tree
    the group occupies. The fan is drawn **behind** the branches. ``color`` fills every fan, or
    ``palette={group: colour}`` gives some their own; ``stroke`` outlines them, ``None`` for none.

    The name goes outside the tree, in line with its fan and pushed out until it clears every
    branch, fan and name drawn before it, with a leader line back to the fan's rim. ``labels=False``
    writes none, and ``labels={group: text}`` writes something else, leaving out any group the dict
    does not name. A group of a single tip gets its name and leader but no fan.

    What could not be shaded is said in one warning, by group: the tips left outside a group's fan,
    and the groups too scattered for a fan at all. ``quiet=True`` says nothing.

    Round layouts only — ``unrooted`` and ``radial``. A rectangular tree's clades are boxes, which
    :func:`highlight_clade` draws."""
    if not 0.0 <= most < 1.0:
        raise ValueError("clades: most is a share of a group's tips, at least 0 and below 1")
    state: dict[int, dict] = {}

    def plan(canvas, tree, layout, style):
        key = id(canvas)
        if key in state:
            return state[key]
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
        for group, (base, cut, which, held) in fans.items():
            away = cut.parent if which == "below" else cut
            if held == 1:
                leaf = next(n for n in _reach(base, away) if n.is_leaf)
                shapes[group] = (None, None, px[id(leaf)], 1)
                continue
            pieces, mid, rim = _fan(tree, base, away, px, pad)
            if pieces is not None:
                shapes[group] = (pieces, mid, rim, held)
        if not quiet:
            _warn(missing, strays, scattered, len(assign))
        state[key] = {"shapes": shapes, "points": list(px.values())}
        return state[key]

    def behind(canvas, tree, layout, style):
        drawn = plan(canvas, tree, layout, style)
        for group, (pieces, _, _, _) in drawn["shapes"].items():
            if pieces is None:
                continue
            fill = (palette or {}).get(group, color)
            canvas.raw_union(pieces, fill=fill, opacity=opacity,
                             stroke=stroke or "none", stroke_width=stroke_width if stroke else 0.0)

    def layer(canvas, tree, layout, style):
        drawn = plan(canvas, tree, layout, style)
        if not labels:
            return
        said = labels if isinstance(labels, dict) else None
        fs = label_size if label_size is not None else style.font_size
        family = style.label_family or style.font_family
        polygons = [piece for s in drawn["shapes"].values() if s[0] is not None for piece in s[0]]
        points = drawn["points"]
        xs = [x for x, _ in points]
        ys = [y for _, y in points]
        centre = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        placed: list[tuple] = []
        # the biggest fans first, so the names that matter most get the places nearest their fans
        order = sorted(drawn["shapes"].items(), key=lambda kv: -kv[1][3])
        for group, (_, mid, rim, _) in order:
            text = said.get(group) if said is not None else group
            if not text:
                continue
            text = str(text)
            ax, ay = rim
            if mid is None:                        # a single tip: out from the tree's middle
                mid = math.atan2(ay - centre[1], ax - centre[0])
            ux, uy = math.cos(mid), math.sin(mid)
            anchor = "start" if ux >= 0 else "end"
            wide = text_width(text, family=family, size=fs)
            dist = gap
            while True:
                lx, ly = ax + ux * dist, ay + uy * dist
                box = _box(lx, ly, wide, fs, anchor)
                if dist > 2000 or not (_hits(box, points, polygons)
                                       or any(_overlap(box, other) for other in placed)):
                    break
                dist += 3.0
            placed.append(box)
            canvas.raw_line(ax, ay, lx - ux * 3, ly - uy * 3, leader_color, leader_width)
            canvas.raw_text(lx, ly, text, anchor=anchor, size=fs,
                            color=label_color or (palette or {}).get(group, "#333333"),
                            family=style.label_family)
            canvas.claim_text(lx, ly, wide, fs, anchor=anchor)

    layer.behind = behind  # type: ignore[attr-defined]
    return layer


def _warn(missing, strays, scattered, assigned: int) -> None:
    said = []
    if scattered:
        parts = [f"{g} ({held} of {n} in its best clean branch)" if held else f"{g} (no clean branch)"
                 for g, (held, n) in sorted(scattered.items(), key=lambda kv: -kv[1][1])]
        said.append(f"{len(scattered)} group(s) are too scattered over the tree for a fan and get "
                    f"none: {', '.join(parts)}. Colour their branches or mark their tips instead.")
    if strays:
        parts = [f"{g} {n}" for g, n in sorted(strays.items(), key=lambda kv: -kv[1])]
        said.append(f"Tips outside their group's fan: {', '.join(parts)}.")
    if missing:
        shown = ", ".join(missing[:5]) + (", …" if len(missing) > 5 else "")
        said.append(f"{len(missing)} name(s) in the table are not tips of this tree: {shown}.")
    if said:
        warnings.warn("clades: " + " ".join(said), stacklevel=3)
