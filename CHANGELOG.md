# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.24.0] - 2026-12-30

### Changed
- The hull `clades` draws round a group is a B-spline on evenly spaced points of the group's
  padded convex hull, grown by the least margin that still holds every branch. It stays within a
  few pixels of `pad` past the branches. The old curve was drawn through the hull's corners and
  pulled out to hold the ones it missed, and on a wide radial group it bulged tens of pixels past
  the farthest tip: on random 3,000-tip trees, 37 px at worst against 23 px now, and on random
  fans 107 px outside the padded hull against 7 px now (#144).
- The shape `clades` draws around a group is called a **hull** in the documentation and in its
  warnings, where it was a leaf. In a tree package a leaf is a tip. No argument changes (#142).
- Blocks placed with `loc="right"` (`legend`, `note`, the `branch_events` key) make one column.
  The first is centred beside the plotting area, and each later one goes under the one before, on
  the same left edge. They used to sit side by side, each past the last. A column that runs off the
  bottom of the page warns (#131).

### Added
- `plot(layout="radial", start=..., end=...)` sets the angles the tips are spread over, so the seam
  can be widened for ring names or a key, or the tree drawn as a half circle (#122).
- `plot(layout="radial", inner=...)` draws the root on a circle instead of at the centre, with a
  radius that is that proportion of the tree's depth. An old root split then has room for marks
  and names. Depths still count from the root, so `time_marker`, `branch_events`,
  `node_intervals`, `spindles` and `highlight_clade(start=...)` move out with the tree (#125).
- `clades(shape="bracket")` marks every group with a bracket past its tips instead of a hull behind
  its branches: an arc round the tree on a radial layout. Brackets cover no one else's tips, and they
  stand outside `tip_track` rings added before them (#136).
- `clades(avoid_other_tips=True)` keeps a hull off the tips of other groups. A hull that would cover
  one is drawn again at half its `pad`, a quarter, then none, while the other hulls keep theirs. A
  group whose tightest hull still covers another group's tip gets a bracket, and the warning names
  it (#157).
- `highlight_clade(label=...)` names the clade: a bar in the clade's colour along its tips and the
  name beside it, past the tip names on a rectangular tree and past the rim of the wedge on a radial
  one. The name clears the tip names even when they are added after the shading (#134).
- `Figure.clade_box` answers on a radial tree too, with a `CladeWedge`: the centre, the inner and
  outer radius and the two angles of the wedge `highlight_clade` shades, to place a name by hand (#124).
- `clades` draws on a rectangular or diagonal tree: a strip beside the tips with one bar for each run
  of a group and the group's name once, at its largest run. A group split over the tree gets a bar for
  each piece (#147).
- `tip_labels(spread=True)` moves the names of neighbouring tips apart round a radial tree, so
  two tips a fraction of a degree apart no longer get two names in one place. A moved name steps a
  little further out and keeps a thin leader to its tip; a name with room stays where it was. When
  the names cannot all fit, it warns and leaves them in place (#152).
- `ring`, `tip_track` and `rubberband` take `limits=(low, high)`, as `color_branches` does, so one
  value keeps one colour across figures that hold different values (#156).
- A website, <https://aadavin.github.io/Phylustrator/>: a landing page and an examples gallery of
  14 figures in four sections (trees, marking a tree, panels and pages, genomes). Each figure opens
  with the script that drew it and the data file it read. The scripts are in `gallery/examples/`,
  the synthetic data in `gallery/data/`, and `python gallery/build.py` rebuilds `web/`. A `Site`
  workflow publishes `web/` from `main`, and `tests/test_gallery.py` runs every example with
  warnings as errors.
- `plot(cut={node name: length})` shortens only the named branches, each to its own length, with
  the same break mark and true length that `cut=` draws. Every other branch keeps its true length
  (#145).
- `legend(shape=...)` draws round, ring, triangle, diamond, star or cross swatches, so a key can
  match the marks on the tree. One entry can carry its own mark and edge as a dict:
  `{"color": ..., "shape": ..., "stroke": ..., "stroke_width": ...}` (#129).
- `save()` dates a PDF by `SOURCE_DATE_EPOCH` when that is set, as matplotlib does, so the same
  figure gives the same bytes on every run (#111).
- `ring(label_orient="radial")` sets the band names along the ray, reading outward and turned
  on the left half, so a ring of many small bands can carry many more names (#143).
- `ring(labels=True)` spreads names that would overlap apart along the circle, with a thin leader
  from a moved name back to its band's middle. Names that cannot all fit round the ring warn (#143).
- `support()` keeps its values clear of what the layers added before it recorded with
  `canvas.obstruct`: `tip_track` chips, tip names, a mark of your own. A value that would land on
  one moves along its branch, or is left out (#146).

### Fixed
- A `ring` stays open across a radial seam widened past the default ten degrees, instead of drawing a
  band across the gap for no tip. A `highlight_clade` wedge stops halfway to the tip across the seam,
  so on a small tree it no longer covers the last tip as well as the first (#122).
- `gene_path` draws part of the stem: on the root's own branch, `from` and `to` are depths, as on
  every other branch. They used to be ignored there, so the whole stem was drawn, or nothing (#155).
- `colorbar(loc="bottom-left")` sits above the `time_axis` instead of on top of its numbers, in
  either order of the two layers. Its warning no longer suggests the other corner when that one
  covers something too (#150).
- `tip_bars` with `ticks=` that stop short of the end of the axis keeps the same room past the
  longest bar as when a tick is numbered there. The bar and the axis used to finish on the page
  edge, and looked cut off (#149).
- `node_intervals` on a rectangular tree makes room in the page margin for a bar that runs past
  the root (for example an HPD older than the root age with `before_present=True`), instead of
  starting it left of the page (#148).
- A group's name from `clades` no longer lands on the chips of a `tip_track` ring added before
  it. `tip_track` now records each chip, as tip names are recorded, so names, keys and pointers
  placed later keep clear of them (#135).
- On an unrooted tree, `tip_track` pushes each chip on past its tip along the tip's own branch.
  It used to push it away from the page's origin, which on an unrooted tree is no branch's
  direction, so a chip could sit beside its tip (#119).
- A key's patch (`legend`, `colorbar`) and the `inset` square are painted in the page colour,
  the style's `background`, not always white. A transparent page keeps a white patch (#137).
- `time_marker` on a tree turned with `orientation` crosses the tree at its depth. It treated the
  time as a page x, so on a tree growing left the line was off the page, and on one growing up or
  down it sat at the page edge. On a tree growing up or down its label goes before the line, on the
  left, and the page holds it (#123).
- `legend(inset=...)` with `loc="right"` or `loc="below"` warns that it is ignored, where it did
  nothing without a word (#131).
- `ring()` on a radial tree is closed at any number of tips. Its first and last arcs meet halfway
  across the seam, as on an unrooted tree. Before, they reached out by half the spacing to their
  inner neighbour: with few tips they overlapped across the seam, and with many they left a hole
  in it (#140).
- `ring()` on a radial tree claims the room it takes, so the page holds it. On a lopsided tree the
  ring stands well past the tree on its short side, and it ran off the page there (#141).
- `title()` goes above whatever the layers before it drew over the panel, such as a ring's band
  names, and an automatic top margin grows to hold it. It used to land on them (#141).

## [0.23.0] - 2026-12-21

### Added
- `plot(tree, layout="unrooted", daylight="backbone")` spreads only the backbone of an unrooted
  tree: a node turns when at least three of its sides each hold 5% of the tips. Each family moves as
  one piece and keeps its equal-angle shape, where `daylight=True` fans it open. The drawing is then
  turned to the angle that best fills the page. On a 1,399-tip gene tree with a long backbone the
  tree covered 72% of a square page instead of 52%, and its leaves covered no more tips of other
  groups than on plain equal-angle; with `daylight=True` they covered 122.
- `clades(groups)` shades named groups of tips as leaves and names them outside the tree, on the
  unrooted and radial layouts: the figure of a gene family with its subfamilies marked. `groups` is
  the table a gene tree comes with — `{tip: group}`, `{group: [tips]}`, or the path to a TSV or CSV,
  with `columns=` naming the two columns — so no node has to be named first. A group is looked for
  on both sides of every branch, because a tree written by a program has a root that means nothing,
  and a group straddling it is still one clean split. A group gets a leaf when one clean side holds
  more than `most` of its tips, half by default; the tips left outside are counted in a warning, and
  a group too scattered for any leaf is named with a thin bracket on its biggest clean piece,
  bowed outward like `(`, and the warning says how much of the group that piece holds
  (`scattered="none"` leaves such groups out). A leaf is one
  smooth shape with a thin dark outline — a point at the crown, straight sides, a round end — and
  holds every branch of its group. On the equal-angle layout it covers no other group's tips; any
  it does cover are counted in the warning. Each name goes in line with its leaf, or a little to one
  side, at the nearest place that clears every node, leaf, name and leader line, and whose leader
  crosses no other group's leaf if any place allows it, with a leader line back to the rim; it claims its room so the page grows to fit it. Leaves are drawn under the
  branches, through a new hook any layer can use: a `behind` part, drawn before the tree's own
  branches. Refs #124.
- `support(min)` writes support values on the deep branches of a tree, on every layout. A branch is
  deep when each of its two sides holds at least `tips` tips, 2% of the tips by default, so a big
  tree shows its backbone and not a thousand twigs. Branches inside a leaf that `clades` draws are
  skipped (`inside=True` keeps them). Each value goes beside its branch, and is moved along it or
  to its other side until it clears every branch, node, leaf and value; the deepest are written
  first, and any left out for lack of room are counted in a warning.
- `Node.support` reads the support of the branch above a node from its name, as tree programs write
  it: `100`, `0.98`, or `88.5/100` (IQ-TREE's SH-aLRT and bootstrap), of which it takes the last.
- `arrows({target: count})` points a short arrow at each target, with its count written at the
  tail: "this many of them are here". A target is a tip, an internal node's name, a group that `clades`
  shows on the same figure (its leaf, not its strays, or the piece its bracket marks), or a list of
  these; the arrow points at the outermost of them and comes in from outside the tree, or all in one
  direction with `angle=`. An arrow whose count would land on a node, a name or another arrow is
  turned, then lengthened, until it is clear; one that finds no clear place is counted in a warning.
- `inset(tips, label=...)` draws the whole tree again, small and grey, in a corner, with `tips` as
  dots and `label` as their key — the second story a gene family figure tells about the same tree.
  It uses the tree's own branch drawer, so it has the same shape on every layout. `loc="auto"`, the
  default, takes the corner that hides least: never a name, a key or the scale bar if a corner is
  free of them, and shrinking to 70% before it covers the tree. It is drawn over everything.

### Changed
- `scale_bar()` records its box, so a key or an inset placed later keeps off it.

### Fixed
- `branch_markers` names a key that is not in the tree in its `ValueError`, even when the key is not
  a string such as `None`; it used to fail with a `TypeError` while building the message (#126,
  #127, by @AyushPaul26).
- `ring` on the unrooted layout measures each tip's angle from the root's real position. Daylight
  moves the root, so sectors used to face the wrong tips: on random trees of 60 to 250 tips, 17 to
  217 tips got another group's colour. The ring now also closes across the seam, and each drawn
  sector reserves its room on the page (#128, #130, by @Yurii201811).
- `plot` and `stack` refuse an unknown `coordinates` value, naming `"ordered"` and `"nucleotide"`;
  a typo such as `"absolute"` used to fall back to ranks without a word (#132, #138, by @rajvveer).
- `position_axis` puts its ticks at round values: 1, 2 or 5 times a power of ten. In gene ranks
  every tick is a whole number on a gene boundary, so three genes read `0 1 2 3`. The ticks used
  to be spaced evenly between the axis ends and rounded, which read `0 1 1 2 2 3`, or `0 1 3 4`
  with labels away from their ticks. On a circular genome in ranks the ring counts genes with no
  unit; 2,000 genes used to read `1 kb, 1 kb, 1 kb`. Base pairs keep their decimals: 1,500 bp
  reads `1.5 kb`, not `2 kb`.

## [0.22.0] - 2026-12-12

### Added
- `Tree.prune(keep=…)` returns a new tree holding only the named leaves, in their original order.
  A node left with one child collapses into it and the two branch lengths add up, so every
  origin-to-tip distance survives; if the root collapses, its stem is carried into the new root.
  Surviving names are kept and the tree it was asked of is untouched (#100).
- `tip_bars(values)` draws proportional bars beside the tips of a rectangular tree on one shared
  numeric scale, with grid ticks and an axis label. Added after `tip_labels`, the bars start beyond
  the names rather than on them (#103).
- `time_points(values)` is a panel keyed by time rather than by node name, so a measurement with no
  node of its own can still go under the tree. It takes `NodePoints`'s options, and `line=True,
  size=0` draws the series as a line alone (#87).
- `log=True` on `node_points` and `band` spaces a panel's values by their base-10 logarithm and
  ticks it at the decades. Values, interval ends and fixed limits have to be positive and finite,
  and an offending measurement is named in the error (#86).
- `below(tree, [panel, panel, …])` overlays several time panels on one y axis, whose range is the
  union of theirs. The first panel draws the axis and gives the label; `labels=` names the series in
  a colour key under the time axis. The panels handed in are copied, not changed (#85).
- `highlight_clade(start=…)` begins a clade's box or wedge at an exact depth instead of its own
  crown, so groups that cross one cut line can be shown against it, and a one-tip group gets a box
  with a visible width. `Figure.clade_box(start=…)` gives the matching pixel box for a zoom
  connector. An unrooted tree has no depth axis and refuses it (#102).
- `ring(label_once=True)` names each value once, at the middle of its largest run, instead of once
  per run; `min_run=` leaves the name off runs shorter than that many tips without touching their
  coloured sectors (#101).

### Fixed
- A shared y axis under `below()` is one scale. Two logarithmic panels sharing it were given a step
  rounded off the value range while the tick loop counts in exponents, so a range of 1 to 1000 got
  a step of 250 decades and the axis came out with a single number on it; it steps in decades now.
  Mixing a logarithmic panel with a linear one raised `math domain error` from inside the drawing,
  where the linear range reached zero and the log mapping took its logarithm — it is refused now,
  with a message saying that points under one axis have to be placed by one rule.

## [0.21.0] - 2026-12-12

### Added
- `tip_track(label=…)` names its ring on a **radial** or **unrooted** tree, where it used to be
  thrown away with a warning. Concentric tracks are one of the main reasons to draw a radial tree,
  and two or more unnamed rings cannot be told apart from the figure itself; a key names the
  colours, not the rings. The name is written just outside its own ring and runs round with it, so
  the rings read from the inside out, each named at its own radius. On a radial tree it goes in the
  **seam**, the wedge the layout leaves empty between the last tip and the first — not the widest
  gap, which on a small tree is whichever the sort happened to put first and would jump on adding a
  tip. An unrooted tree has no seam, so there it takes the widest gap. `label_at` puts it at a
  given angle instead, in degrees anticlockwise from 3 o'clock, and `label_angle=0` writes it flat.
  The seam is a fixed ten degrees, which is 30 to 85 px across the usual page sizes: a name longer
  than that runs over the chips past it and now says so, with the room it had and the room it
  needed. A tree that grows **down** the page still has no column to head, and still says so (#115).

### Fixed
- A key, note or scale bar placed **outside** the panel comes out in the same place whichever order
  the layers were added in. `legend(loc="below")` added before `time_axis()` was drawn on top of
  the axis — the swatches beside the tick numbers, the second entry on the axis label — with
  nothing said. A block outside the panel stacks past whatever is already in that margin, and it
  can only count what has been drawn before it, so the axis it was added before had taken no room
  yet. The axis belongs to the panel and cannot move down to meet it, so those blocks are now drawn
  last instead, after the tip names, the chips and the axis have taken theirs. Nothing of theirs is
  inside the panel, so this changes where they sit and nothing else; two blocks below still stack in
  the order they were added. A key on the right added before `tip_labels()` was landing on the names
  the same way, and is fixed with it. One side effect worth knowing: `legend(loc="below")` or
  `loc="right"` added **before** the colouring layer now finds the scale and draws, where before it
  drew nothing at all and said nothing. A key pinned to a corner is unchanged — it paints the page
  colour behind itself, so when it is drawn still decides what it covers (#113).

## [0.20.1] - 2026-12-12

### Fixed
- `trees.plot(layout="unrooted", daylight=True)` no longer draws one branch across another. Equal-
  daylight is a planar embedding, and past about fifty tips it was folding the tree over itself: 8
  crossing pairs in 237 branches at 120 tips, 274 in 497 on a real 250-tip gene tree. The cause was
  how a subtree's arc was measured. Each one was read on its own, as the complement of its own
  widest gap — but a subtree wrapping most of the way round a node has gaps of its own, and the one
  that is the daylight is not always the widest of them. When another gap grew past it, the arc came
  back with the node's own siblings inside it, and the turn that followed swung them clear across
  the drawing. The arcs are now measured from every subtree at a node at once: sorted by angle, each
  subtree is a run of points, and the siblings say which gap is which. Where a subtree is split into
  two runs — a short branch nestling in the angular shadow of a distant one, which crosses nothing —
  there is no daylight to share out, and the node is left alone rather than guessed at. Asking for
  more rounds is safe now, and worth it on a large tree: on a random 250-tip tree the widest empty
  wedge goes from 13 degrees to 9 between five rounds and forty, where before more rounds only made
  it worse. It costs about a third more time, 3.4 s against 2.5 s for one round of a thousand tips
  (#116).

## [0.20.0] - 2026-11-19

### Added
- `trees.plot(layout="unrooted", daylight=True)` — Felsenstein's **equal-daylight** refinement,
  which spreads an unrooted tree over the whole circle. Equal-angle gives each subtree a wedge in
  proportion to its leaves, measured at the root; further out that wedge is no longer where the
  subtree sits, so a tree with a long backbone bent into a half circle and left one whole side of
  the picture empty. This looks at each internal node in turn, measures the arc each of its
  subtrees really covers *as seen from that node*, and turns them until the daylight between them
  is shared equally. On the ladder tree from the issue the widest empty angle falls from 85° to
  18° and the drawing goes from a 0.77 box to a 0.93 one. The first subtree at each node is held,
  so the tree spreads rather than spins, and the passes stop early once nothing moves. Pass a
  number for that many rounds instead of the usual five. It costs a sweep of every subtree of every
  node per round — 0.1 s at 200 tips, 0.4 s at 400, 2.5 s at 1000 — which is why it is asked for
  rather than always done (#71).
- `trees.branch_events(curve=…)`, and a per-event `"curve"` — how far a transfer arrow bows out, in
  pixels. `curve=0` draws it straight, which is what a rectangular tree wants: a transfer happens
  at one time, so a straight arrow at that time shows the donor and the recipient both standing
  there. Only the arrow from a donor outside the tree was ever drawn straight, and the rest had no
  way to ask (#77).
- `trees.ring(labels=True)` writes each band's own value just outside the ring, at the middle of
  the band and upright, in the band's colour — how the major clades around a circular tree are
  usually named, where before the only way was a key away from the tree. `labels={value: text}`
  writes something else and skips what it leaves out. A band is a **run** of neighbouring tips, so
  a value appearing in two places on the ring is named on each; named once it would sit in the gap
  between them (#69).
- `page(col_labels=…, row_labels=…)` names the columns across the top and the rows down the left,
  each centred on the cells it covers — what a grid of small multiples needs, the same tree
  coloured three ways under four analyses. One label per column or row, or `(text, span)` pairs so
  one name covers a group: `row_labels=[("ALE", 2), ("TEQUILA", 2)]` over four rows. Labels that do
  not add up to the grid are refused, with both numbers. A row label is turned to read upwards,
  which is what keeps the gutter a line of text wide rather than a name wide (#72).
- `trees.tip_labels(markup=True)` and `node_labels(markup=True)` read `*…*` as italic, so part of a
  label can be set apart from the rest: `"gene 1 (*Escherichia coli*)"` writes the species in
  italics and the gene upright. `\\*` writes a literal asterisk, and a lone one is left as it is, so
  a label carrying a footnote mark does not turn the rest of the name italic. Off by default, for
  the same reason.

  Each piece is drawn as **its own** text element at a measured offset rather than as `<tspan>`s
  inside one, which is what the obvious implementation would be. Two reasons, both about the file
  that goes into the paper: cairosvg anchors a label containing tspans by its *last* chunk alone,
  so an end-anchored name — every name on the left of a radial tree — slid most of its own width to
  the right; and a tspan takes no transform, so a family with no italic face of its own could not
  be leaned the way a whole label has been since 0.19.0, and the species names would have come out
  upright in the PNG. Where cairo cannot be asked how wide a piece is, it falls back to one element
  with tspans, which the renderer spaces correctly — and the anchoring bug is cairosvg's, so it
  cannot arise where cairosvg is absent. A turned name lays its pieces out along itself rather than
  along the page (#74).
- `render.text_width()` — how wide a string is when drawn, its trailing spaces included, asked of
  cairo rather than guessed at. The guess the library has always used, a flat 0.58 em a character,
  is wrong by a factor of two on a run of `i` or of `m`. `render.can_measure_text()` says whether a
  real answer is available.
- `trees.tip_labels(aligned=True)` — every name written in **one column** past the furthest tip,
  with a thin dotted leader joining each shorter tip to its own. On a tree drawn to scale the tips
  are ragged and so were the names; the only way to line them up was `align_tips`, which lines up
  the **tips**, by drawing the terminal branches longer than they are. That is a lie about the one
  thing a phylogram is for, so this moves the names and leaves the tree alone. A tip already at the
  column gets no leader — measured to the column and not to the text, or every name would look a
  gap short and get a stub lying on its own tip. `leader=False` drops the joins, and
  `leader_color` / `leader_width` / `leader_dash` set how they look. It follows the tree round all
  four orientations, and says why it cannot do it on a round layout (#75).
- `trees.plot(cut=3.0)`, and `phyl --cut` — every branch is capped at that length for the drawing.
  One branch of 10 in a tree whose others run 0.1 to 1 sets the scale and collapses the rest, which
  is what a gene tree looks like whenever the program that inferred it caps a branch; in the figure
  from the issue, twenty tips shared 5% of the width and now share 42%. Capped branch by branch and
  accumulated, not capped at the end: clipping the totals would pile every clade beyond a long
  branch on top of each other at the cut rather than carrying on from it. The tree itself is not
  touched, so the lengths are still there to be written. Every layout takes it, the unrooted one
  included, which steps out along each branch itself.

  Each branch it shortens is **marked**: two leaning strokes across the branch with its true length
  beside them, drawn by the figure after every layer, because a tree drawn out of scale that does
  not say so misstates its own data and a mark a tube could cover would be no better. A `time_axis`
  under a tree whose cut branch has descendants now warns: that branch holds up every clade past
  it, so the break marks say the tree is not to scale while the axis says it is. A cut *tip* branch
  moves nothing but itself, which is the usual case, and is not warned about (#64).
- `trees.plot(layout="rectangular", orientation=…)` — the rectangular layout turns, as the diagonal
  one already did: `"right"` (the default), `"down"` for the root at the top and the tips along the
  bottom, `"left"` or `"up"`. That is how a tree goes into a multi-panel figure beside another one,
  and the only ways to get it were a slanted tree or rotating the finished SVG, which lays every
  name on its side. The two flat layouts are the same tree in the same places and differ only in
  how a branch is drawn between them, so they now share one turning rather than keeping two copies
  of it. The drawing follows: the run goes along the depth axis and the connector across it,
  whichever way round those are. So do the layers that had assumed a rectangular branch runs across
  the page — branch colouring, the marks and their labels, the species tube's corner, the events on
  a branch, and the branch walk a corner key uses to see what it would cover. A turned tree gets a
  scale bar rather than a time axis, as a turned diagonal tree does (#68).
- Every `cmap=` in the library takes a ramp of your own, not only one of the six built-in names: the
  colours themselves — `cmap=["#fff7bc", "#fec44f", "#d95f0e", "#993404"]`, hex strings or
  `(R, G, B)` triples in 0–255, read as evenly spaced anchors — or a name given to such a list once
  through `color.register("warm", […])`. The colour bar follows either, so a figure cannot end up
  explaining a colouring that is not on it. `color.colormaps()` lists the names there are. A ramp
  written in matplotlib's 0–1 is refused rather than drawn: `(0.9, 0.4, 0.1)` is inside 0–255 and
  rounds to `(1, 0, 0)`, so the silent version of that mistake is a black figure (#70).

### Fixed
- Tip names no longer run off the page on a **round** or a **turned** tree. A radial or unrooted
  tree writes its names outward in every direction, and a `"down"` tree centres each one under its
  tip, so the first and the last hang off the sides. Neither claimed a margin, and the round branch
  recorded no obstacle either, so a key could be dropped on top of the names. The margin claim
  itself took only `"right"` and `"bottom"`, so there was nowhere to say it. It now takes all four
  sides — "furthest" being away from the panel, which is a smaller pixel coordinate on the left and
  the top — and the automatic fit grows all four. `tip_labels`, the chips of `tip_track`, a
  `ring`'s band names and a track's column header each claim the box they actually wrote, measured
  with `render.text_width` rather than guessed at 0.58 em a character. Two opposite sides growing
  at once could squeeze the panel away, so each stops at 45% of the page, where the name is clipped
  as it always was — and the figure says so, naming the page size that would have held it, rather
  than clipping quietly (#89).
- `trees.ring` draws on the unrooted layout its own docstring recommends. It read the angle the
  radial layout works out and keeps, which no other layout has, so it raised a bare `TypeError`
  from the middle of a layer on three layouts out of four. On an unrooted tree the angle is now
  read back off the coordinates, which is where the tip really sits — a more useful figure now
  that `daylight=True` spreads such a tree over the whole circle — and a flat layout is refused in
  words, having no centre to draw a circle around. A band that straddles the point where a closed
  ring joins is one band and is named once, rather than twice at opposite ends of the same arc
  (#97).
- A figure works its layout out once and keeps it. It is laid out for the margin's measuring pass,
  for the drawing itself and again for any `geometry()` a companion panel asks for, which was three
  times the work and, with equal-daylight, three times a couple of seconds.
- `trees.tube` left a zero-length path at the open end of the stem instead of a line across it: the
  cap was measured between the root's corner and its start, which for a root are the same point, so
  it had no direction to lie across. Every orientation, and visible as a stray dot in the PNG.
- The right and bottom margins are **automatic** unless the style pins them: the panel narrows
  until the tip names, the chips past them and any key placed beside the figure fit the page. A
  long tip label used to be cut off at the right edge, because the canvas size was fixed before any
  layer ran and only the layer that wrote the text knew how wide it came out. It says so already,
  through `Canvas.claim`; nothing read it back. So the figure is now drawn to be measured, and drawn
  again on the page it needs — a pass or two, since narrowing the panel brings the tips in and
  shortens what their names reach past. It only ever grows, and only when something would otherwise
  be drawn off the page, so a figure that already fits does not move by a pixel, and
  `margin_right=` given a number is still that number exactly. `geometry()` and `clade_box()`
  report the fitted page, or a companion panel would line up against margins the drawing never
  used. A key asked to sit outside the panel is given room instead of warning about the margin to
  set by hand, which it still does when that margin was pinned (#60).

## [0.19.0] - 2026-11-18

### Added
- `trees.branch_events(offset=…)`, and an `offset` on one event — move the marks sideways off the
  middle of the branch, across whichever way it runs. It is what puts a mark on a **copy** rather
  than on the lineage: a tube with two gene copies running side by side has a loss that belongs to
  one of them, and a cross in the middle of the tube sits on neither. Without an offset the old
  drawing path is used unchanged, so no existing figure moves by a pixel (#42).

### Changed
- `drawsvg` 2.5.0 is excluded. Released on 18 November 2026, it raises `NameError` on import on
  every Python this package supports — its `drawing.py` annotates a default argument with
  `SyncedAnimationConfig` without importing it — so nothing here could run with it installed. The
  one release is excluded rather than the 2.5 line, and a fixed 2.5.1 will be taken as soon as it
  exists (#83).

### Fixed
- The `diagonal` layout was drawn at **one scale for both axes**, so a tree of many tips came out
  flat: forty tips and branch lengths near 0.1 spanned eight pixels of an eight-hundred-pixel
  panel, because one tip took one unit across and one unit of branch length took the same pixels
  down. Each axis gets the panel to itself now, as `rectangular` has always had it — the diagonal
  layout carries the rectangular coordinates, so it belongs with them. One scale stays where a
  circle has to come out round, which is `radial` and `unrooted` (#63).
- `trees.gene_path` ends a segment with both `from` and `to` at the requested depth,
  measured from the original branch rather than from its shortened start (#76).
- The margin a guide outside the panel asks for now covers the blocks already placed beside it, and
  is rounded up, so following the suggestion silences the warning instead of warning again (#67).
- A figure that colours by a number **and** by a category keeps both scales: `colorbar` reads the
  last continuous one and `legend` the last categorical one, instead of each reading whichever
  layer went on last (#61, #65).
- `trees.tube` ended every branch in a **round** cap: the tube grew a nose half its width past each
  tip and past the open end of the stem. The ends are flat now and closed with a line across the
  tube — a tube ends where its branch ends. The wedge between two branches leaving a node at an
  angle was what the round cap had been filling, so a joint is drawn at each internal node instead;
  squared off and with nothing in the middle, a diagonal tree showed a notch at every fork (#42).
- `Style(label_style="italic")` wrote `font-style="italic"` into the SVG and the PNG and PDF came
  back **upright**. `font-style` is a request, and cairosvg honours it only when the family ships
  an *Italic* face: Helvetica, the default here and on every Mac, ships an *Oblique* instead. So a
  figure of species names was right on screen and wrong in the file that went into the paper. A
  family with no italic face of its own is leaned over by hand now, about its own point and after
  any turn it already carries, so a radial tree's names keep their angle. A family that has one —
  Times, which `styles.tikz` uses — is left exactly as it was. Asked the only way there is: the
  same word drawn twice, upright and italic, and compared; a check that cannot run answers "it has
  one", so nothing loses its slant to a broken probe (#73).

## [0.18.0] - 2026-10-25

### Added
- `trees.band({time: (low, high)}, middle=…)` — a shaded region between a low and a high series,
  on the tree's time axis. `node_points` is keyed by node and says nothing between the nodes, so a
  quantity sampled along the tree — a rate through time, a posterior band, a running count with its
  credible interval — had nowhere to go: keyed by node it would need a node at every sample. The
  band is drawn as one closed shape, out along the top and back along the bottom, since two lines
  with a guess between them are not a band. `middle` is given separately because the middle of an
  interval is not usually the estimate, and drawing it as one would put a line where no number is
  (#54).
- `panels.r_range()` answers the range a panel will draw itself on without drawing anything, so two
  panels under one tree can be checked against each other and a caller comparing figures can fix it.
- `trees.scale_bar(loc=…)` — a corner, or `"below"` / `"right"` to put the bar **outside** the
  panel, past the tip labels and the axis, through the same margin claims the other guides use. On
  a tree that grows down the page every tip is along the bottom, so both bottom corners hold a
  name and the bar landed beside one; outside is the only free place there. The command line uses
  it for a turned tree, where the bar is what it draws instead of a time axis (#56).

### Changed
- `trees.node_intervals` draws on a **diagonal** tree that grows across the page. The layout
  carries the rectangular coordinates, so the bar runs along the same axis it runs along there; a
  left-facing tree counts its depth the other way, which is followed. A turned tree still raises,
  and says which orientation is the problem rather than which layout (#55).
- `trees.highlight_clade` marks a clade on a diagonal tree with a **box** rather than a hull, and
  `clade_extent` / `Figure.clade_box` accept the layout. A clade is a box wherever one axis is
  depth and the other is tip order, which is both of them; the padding follows the axis the tips
  are spaced along, so it turns with the tree (#55).

## [0.17.0] - 2026-10-25

### Added

- **`ph.page(rows, …)`** — several independent figures on one page, nested as vectors. `beside` and
  `below` each pair one tree with one companion panel, so two trees side by side — the same tree
  under two analyses, the commonest comparison there is — had to leave the library and be stitched
  together as images, losing the shared axis and the shared scale. Every figure keeps its own
  layers and style and is re-rendered at its cell's size where it can be, so the text stays the
  size it was asked for rather than being scaled with the drawing. A cell may be `None` to leave a
  gap (#30, #17).
- `page(title=…)` is centred over the whole page, which a title on a figure inside it cannot be:
  on a 45/55 split that one sits left of the middle. A `beside` composite can go on a page, which
  is what gives it a title at last (#41).
- `page(letters=True)` writes A, B, C … at the corner of each panel in reading order, or takes the
  labels outright. An empty cell is a gap and does not eat a letter.
- `page(units="pt")` (also `"mm"`, `"cm"`, `"in"`) sets the page's physical size and leaves the
  drawing in pixels underneath, so a figure can hit a journal's column width exactly (#17).
- `trees.legend(loc="right")` and `loc="below"` — put the key **outside** the panel, a column in
  the right margin past the tip labels or a row under the time axis, instead of in a corner over
  the tree. Which corner is free depends on the tree, and on one whose tips reach the right edge at
  every row and whose root sits low there is no free corner at all: `loc="auto"` still has to pick
  one. Outside, nothing is covered whatever the tree's shape, and a script drawing many trees needs
  no corner chosen by eye (#40).
- `trees.note` takes the same two places, and `branch_events(legend_loc=…)` with them.
- `trees.tube()` — the species tree drawn as a **tube**: a wide branch with an outline and rounded
  bends, with room inside it for a gene's history. The usual picture of a reconciliation, and the
  one shape the library could not draw: the workaround wrote the paths by hand and spliced them
  into the output of `as_svg()`. Each branch is drawn twice, wide in the outline colour and
  narrower in the fill, so the outlines of two branches leaving one node merge into one tube
  instead of crossing it. Rectangular and diagonal layouts, where a branch is a segment across the
  page; a radial tube would be an annulus, which is a different drawing, and it says so (#42).
- `trees.gene_path(segments)` — a lineage along part of the tree, the gene inside the tube. A
  segment is a branch name, or `{"branch": …, "from": depth, "to": depth}` for part of one, on the
  same depth scale `branch_events` takes. A segment that starts at the top of its branch is drawn
  through the bend out of its parent, so the line follows the tube round the corner instead of
  cutting across it; one that starts part-way down begins there, which is what a copy born inside a
  branch looks like. `offset` runs two copies side by side in one tube, and `dash` draws a lineage
  that is inferred rather than observed (#42).
- `trees.branch_markers(values, at=…)` — a mark on a branch coloured by a **number**, through the
  same colormap `color_branches` uses, recording the scale so a `colorbar` added after it reads the
  right range. `branch_events` colours a mark by its *kind* and reads from a key; a rate, a support
  or a posterior wants a scale instead, and there was no layer for it. `at` is how far along the
  branch the mark sits, from the parent (0) to the node (1), following the branch as drawn — the
  horizontal run of a rectangular branch, the radial step of a circular one, the slanted segment of
  a diagonal or unrooted one (#43).
- `branch_markers(spread=True)`, the default, parts marks that land on top of each other. Near the
  centre of a radial tree neighbouring branches are a few pixels apart, so two marks cover each
  other and the figure shows one value where it has two. `gap` sets how close they may come;
  `spread=False` leaves every mark exactly where its branch is. Two marks on exactly one point are
  parted in a fixed direction, so a figure drawn twice comes out the same.
- `branch_markers(labels=…)` writes beside the marks, **across** the branch rather than along it —
  above it on a rectangular tree, outward on a circular one. Along the branch the text runs into
  the tip's own name on any branch that ends at a tip, which is where a figure labelling every
  branch puts half of them.
- `trees.node_points(intervals={node: (low, high)})` — the uncertainty on a value, drawn as a
  whisker through its point. A value measured on a tree usually comes with one, and the panel could
  draw the estimate and not the interval: the expected number of events per branch went on the tree
  happily and its 95% interval had nowhere to go. The y range grows to hold the whiskers, since a
  range taken from the estimates alone cuts the bars off at the edge of the panel, which reads as
  an interval that stops there. An end the axis does not reach loses its cap, for the same reason.
  An interval given backwards, or one for a node with no value, is refused rather than drawn (#12).
- `Canvas.embed_svg(svg, x, y)` — nest another figure's SVG as vectors, the twin of `embed_png` and
  the one to prefer. Every id in the nested document is renamed first: drawsvg numbers them from
  zero in every figure, so without that the second figure's gradients would answer to the first
  one's name and quietly draw the wrong colours.
- `Canvas.physical_size(units)`.
- `Canvas.raw_path(d, …)` — an arbitrary SVG path in pixel space. Everything else on the canvas
  draws one named shape, and a figure that needs a rounded bend, a tube's outline or a lineage cut
  to part of a branch has none to ask for; the alternative was splicing hand-written paths into the
  output of `as_svg()`, which is outside the library and breaks whenever the rest of it changes.
  `join` sets how two segments meet (`"miter"` for the angular corners of a LaTeX diagram), `cap`
  defaults to the style's `line_cap`, and `dash` takes an SVG dash array. The `d` string is passed
  through as written — the one place here where the geometry is the caller's (#42).
- `Canvas.claim(side, edge)` / `Canvas.claimed(side, default)` — how far into a margin the layers
  drawn so far have written. `tip_labels`, `tip_track` and `time_axis` claim what they use, and a
  key placed outside starts past it, so it lands beside the figure rather than on its own tip
  labels. Two blocks placed outside stack, in the order they were added.
- A margin too thin to hold the block warns and says what `margin_right` or `margin_bottom` it
  would need. The canvas size is fixed before any layer runs, so the key cannot widen it itself.

### Changed

- `beside` nests its tree as **vectors** instead of rendering it to a PNG and pasting it in. A
  composite for a journal was half a picture, and building one needed cairosvg at all (#17).

### Fixed

- `trees.legend(loc="auto")` measured the four corners against the **branches** only, so on a tree
  whose long tips reach the right margin it would take a corner that was free of branches and
  covered several tip names, with nothing said. It counts the names now, and a corner that still
  covers something warns and says what — branches by name, names by number. A key placed before
  `tip_labels` sees nothing, because the names are measured by the layer that writes them; the
  natural order is the right one, and the docstring says so (#36).
- The tube's tips end **on** the tip. A round cap reaches half the tube's width past the end of its
  path, so a tube drawn to the tip overhung it and ran under the tip's own label; a free end is
  pulled back by that much now. An inner branch keeps its cap, because that is what fills the wedge
  between two branches leaving a node at an angle — squared off, a diagonal tree showed a notch at
  every fork.
- The missing-font check added in 0.16.0 reported **Helvetica** as missing. A family the renderer
  cannot find is drawn in the fallback face, and on most machines that face *is* Helvetica, so the
  two renderings matched and the check called the fallback missing — on nearly every default
  figure. The faces a renderer falls back to are now answered as installed: asking for Helvetica
  and getting Helvetica is the figure that was asked for. The cost is that a machine genuinely
  missing one of those names is not warned, which is written down beside the list.
## [0.16.0] - 2026-10-25

### Added
- The **`diagonal`** layout — each parent joined to each child by one straight slanted segment,
  instead of the right-angle pair the rectangular layout draws. It is the shape of a textbook or
  TikZ diagram, and it was the one tree picture the library could not draw: the workaround took the
  coordinates from `layout.rectangular` and drew the branches by hand on a bare `Canvas`, which
  gives up every layer. The coordinates are the rectangular ones, so a diagonal phylogram still
  carries its lengths — the depth projection of a segment is its length, while the slanted segment
  itself is longer (#44).
- `trees.plot(orientation=…)` — `"right"` (the default), `"down"`, `"left"` or `"up"`, for the
  `diagonal` layout. A `"down"` tree has the root at the top and the tips along the bottom, the
  usual teaching diagram. This is a layout and not a rotation of the finished drawing, because
  rotating the drawing lays every tip label on its side: here the geometry turns and the text stays
  upright. `tip_labels`, `node_labels` and `tip_track` follow the orientation; the other layouts
  refuse the argument rather than ignoring it (#44, and #18, which was closed on the grounds that a
  caller could rotate the drawing themselves).
- **`ph.styles`** and `styles.tikz()` — the look of a LaTeX/TikZ diagram as one `Style`: serif text,
  fine black lines, squared-off branch ends, a white page. It is a style, so it works with every
  layout and every layer, and every field it sets is an ordinary `Style` field left available to
  the caller. `styles.TIKZ_EVENTS` is the matching set of event marks in ink, for
  `branch_events(styles=…)`, since a kind's colour belongs to the layer and not to a style (#44).
- `Style.line_cap` — how a branch ends. `"round"` (unchanged) or `"butt"`, which squares it off. A
  round cap adds half the stroke width at each end, so a wide or short branch reads as longer than
  it is. A dashed line is still always squared off, or each dash grows a cap and the gaps close up.
- `phyl --layout diagonal --orientation down --tikz` — the same from the command line.
- `trees.node_dots()` — the dot a textbook diagram puts on a node, so a branch ends in a point
  rather than trailing off. `where` takes a group (`"tips"`, `"internal"`, `"root"`, `"all"`) and a
  list of names takes them one by one, for the single node a figure is about: `node_dots(["ab"],
  shape="star")`. It carries no data, which is what separates it from `node_points` (#44).
- `Canvas.raw_marker` draws a `"star"`, the five-pointed mark for the one node a diagram is about.
- `Style.label_style` — the face a node's own label is written in, `"normal"` or `"italic"`. A
  LaTeX figure sets its taxon names in maths, which is italic, while its title stays roman, so this
  is the label's face alone and the title, key and axis are not dragged along with it. `tikz()`
  sets it to italic (#44).
- `trees.plot(align_tips=True)` — end every lineage on the furthest tip's row, which is how a
  teaching diagram lines its taxa up: the picture is about the topology, and a tip left short reads
  as a shallower lineage rather than as a shorter branch. The internal nodes keep their own depth,
  so it is a drawing choice and not a transformation of the tree. Rectangular, radial and diagonal;
  the unrooted layout has no tip row and refuses it (#44).
- `trees.tip_labels(upright=True)` — keep a radial or unrooted tree's names horizontal instead of
  turning them along the branch. A fan of turned names is what a large circular tree needs; a
  diagram of five taxa wants them read straight (#44).
- `styles.maths(text)` and `styles.tikz_math()` — a figure whose labels match a LaTeX document
  exactly rather than closely. LaTeX sets `$a$` in Computer Modern's **maths** italic (cmmi), which
  is a different face from text italic (cmti), and asking for italic gets the second one. `maths()`
  writes the Mathematical Italic characters themselves, so the first is what the renderer uses.
  `tikz_math()` sets the text in Latin Modern Math, whose upright letters are the roman text face
  and whose italic letters are the maths ones — one font for a roman title and italic labels. The
  slot for italic *h* is reserved in Unicode and its character is U+210E, PLANCK CONSTANT; a label
  with an `h` in it comes out blank without that, and `maths()` handles it (#44).
- `Style.label_family` — the family a node's own label is written in, where it differs from the
  title's. A LaTeX figure takes its title from the text font and its names from the maths font, and
  those are two different files (#44).
- A **missing font is now reported** when a PNG or PDF is saved. A family the renderer cannot find
  is substituted silently, and the figure comes back set in the fallback face — usually a sans one,
  which is the opposite of what a serif figure asked for. There is no asking the renderer, so the
  family is drawn twice, once as asked and once under a name nothing can have, and the two images
  are compared. Any failure of the check answers "installed", since a check that cannot run must
  not stop a figure from being saved; the answer is remembered per family. SVG says nothing: it
  carries the name and is resolved wherever it is opened.
- `Layout.depth(node)`, `Layout.orientation` and `Layout.grows_along_x` — a node's distance along
  the tree whichever way it is drawn, and which way that is. A layer that needs a distance (an
  event part-way down a branch) asks for it instead of reading a coordinate that only means depth
  on an untarned tree.

### Fixed
- `branch_events` clamped a point marker to its branch by reading the layout's x coordinate, which
  is the distance only on a rectangular tree. The same code on a turned tree clamped every marker
  to a tip index and drew it off the tree. It reads the branch's own depth range now, which is the
  same number on every layout (#44).

### Known limits
- Two font traps, on the PNG/PDF path only (cairosvg), now written down in `styles`: a CSS font
  stack is read as one family name, so `"Latin Modern Roman, serif"` matches nothing and falls back
  to a **sans** face; and the generic `"serif"` resolves to a face that renders **bold** at every
  weight. `tikz()` therefore names one real family, Times, and says what to pass on a machine
  without it. An `.svg` for a browser or Inkscape is unaffected.
- `node_intervals` and `highlight_clade` raise on the `diagonal` layout, and `time_axis` draws on a
  right- or left-facing diagonal tree and warns on a turned one: an axis along the bottom cannot
  carry a time that runs down the page. Each says so rather than drawing something wrong.

## [0.15.0] - 2026-10-25

### Added
- `trees.plot(cladogram=True)` — space the nodes by topological depth and ignore the branch lengths.
  The three layouts had always taken it and the figure could not pass it, so a large tree whose deep
  branches are short had to be drawn with every length rewritten to 1 first. On a radial tree to
  scale, those deep branches collapse onto the centre and the topology cannot be read (#43).
- `trees.tip_track(label=…)` — name the column, written above its top chip. Three tracks at three
  `offset` values are three columns, and nothing wrote which was which, so a figure comparing a
  truth column with two tools needed a hand-written layer for the headers alone. The header is
  turned upright by default (`label_angle=-90`), because a column is one chip wide and a horizontal
  header runs over its neighbour at once; `label_angle=0` writes it flat and centred. Above a
  ragged column — a tree that is not ultrametric — it goes over the rightmost chip, so a column
  gets one header rather than a staircase. A radial layout has no column to head: the header is
  dropped with a warning and the chips are drawn as usual (#38).

### Fixed
- `trees.branch_events` showed a horizontal arrow in the key for a transfer it had drawn as a
  vertical one. A transfer from an unsampled donor arrives onto the branch from above or below, and
  the key kept the donor-to-recipient glyph, so the reader had only the colour to match the mark to
  its name. The key now draws the form that was used — down for `outside_side="above"`, up for
  `"below"` — and a kind drawn both ways shows both glyphs on its row (#37).
- `trees.colorbar` painted its box over whatever branches ran through its corner and said nothing,
  while `legend` had warned since 0.14.0. On a ladderized tree whose first two tips are long, the
  branch to their ancestor runs exactly under the bar, and that pair then looks detached from the
  tree. The bar now warns the same way, naming the corner and the branches, and names the other
  left corner to move to — `loc="auto"` is the legend's answer and the bar has none (#39).
- `trees.colorbar(loc=…)` raises on a right-hand corner instead of accepting it and drawing on the
  left. The bar is anchored on the left margin, so `loc="top-right"` silently gave a figure that
  was not what it asked for (#39).

## [0.14.0] - 2026-10-12

### Added
- `trees.legend(loc="auto")` — measure all four corners and take the one covering the least of the
  tree. The key paints the page colour behind itself, so that a branch under the letters does not
  make both unreadable, and nothing checked what that patch covered: on a tree whose lowest clade
  joins near the root, a bottom-left key with long labels hid the branch leading to a tip, and that
  tip looked detached from the tree (#35).

### Changed
- A `legend` in any corner that still covers a branch warns, naming the corner and the branches. A
  branch counts as covered only when two sampled points fall inside the block, so a corner clipping
  a line is not worth a warning. Every explicit corner draws exactly where it did (#35).

## [0.13.0] - 2026-10-12

### Added
- `trees.time_axis(at=…, labels=…)` — place the ticks and say what each one reads, instead of taking
  the round values the axis chooses. `at="nodes"` puts a tick under every internal node, numbered
  from the oldest, so the axis reads as the order of the nodes rather than as a distance; two nodes
  at the same distance share a tick. `at` and `step` are two ways to place the same ticks, so giving
  both raises, as does `labels` without `at` (#29).
- `trees.node_intervals({node: (low, high)})` — the uncertainty on a node's age, drawn as a bar at
  the node's row: an HPD from a clock, or bounds from any other method. `colors` tints one node's
  own bar, and the bar is translucent and squared off, since one wider than the branch is the normal
  case and must not hide the tree. `before_present=True` reads the pair as **ages** counted back
  from the furthest tip, which is how a clock quotes an HPD; given as distances by mistake, every
  bar lands elsewhere on the tree and still looks plausible. On a radial tree the bar runs along the
  node's own angle, since there the radius is the time axis; the unrooted layout raises (#31).
- `Canvas.line` gains `opacity` and `cap`.

## [0.12.0] - 2026-10-12

### Added
- `zombi.read_alignment` also reads a run written with ZOMBI2's `--bundle`, where every family's
  alignment is in one `alignments.fasta` and each header ends with ` fam<N>`.
- Any colormap name takes an `_r` suffix and runs the other way, as it does in matplotlib —
  `cmap="viridis_r"`. Reversing a scale is routine when the low values are the interesting ones: a
  track of differences from a reference wants zero to be the strongest colour. The error for an
  unknown name still lists the base names rather than a doubled set (#32).
- `genomes.heatmap(label=…)` names what the colour bar measures, and `""` leaves it unlabelled (#33).

### Fixed
- The heatmap's colour bar was labelled `copies` whatever the matrix held, so a scale running 88 to
  100 still said `copies` beside it and a reader who trusted the bar misread the figure. The default
  is unchanged for the gene-family case it was written for (#33).

## [0.11.0] - 2026-09-30

### Added
- `trees.color_history` accepts a segment whose state is a **pair**, `("marine", "freshwater")`,
  drawn as a fade from the first colour to the second along that segment — a trait that shifts
  gradually after an event, rather than switching at an instant. Both members take their colour from
  the same palette or colormap and both reach the key, and the branch ends in the second, so the
  connector below it follows. A dashed branch is drawn in the state it ends in, since a dashed line
  cannot carry a gradient. Rectangular and radial alike (#23).

## [0.10.0] - 2026-09-30

### Added
- `trees.node_labels(values=…)` and `trees.tip_labels(values=…)` — write a value worked out for each
  node instead of its name, keyed by node name as `color_branches` is, or `text=` for a callable.
  The library could colour by a dict and not label by one, so an ancestral estimate, a support value
  or a node age could be painted onto a tree but not written on it. A node with no value of its own
  is left unlabelled, and `node_labels(leaves=True)` covers the tips as well (#14).
- `trees.tip_track(stroke=…, stroke_width=…)` — outline the chips. The outline was fixed white, so
  in a black-and-white presence column the absent chip was white on white and vanished; an ink
  outline draws it as an open square (#15).
- `trees.branch_events` draws a transfer whose donor is not in the tree — an unsampled lineage — as a
  short straight arrow onto the recipient's branch, `outside_length` long and arriving from
  `outside_side`; one event may name its own `side`. It used to be skipped without a word. `Canvas`
  gains `raw_arrow`, the pixel-space twin of `arrow` (#16).
- `trees.time_axis(before_present=True, step=…)` — count back from the tips, which is how a dated
  tree reads: 0 under the tips and the root at its age. The ticks anchor at the present, so they
  land on round ages rather than round distances from the root. A `step` of 0 or less raises (#21).

## [0.9.0] - 2026-09-30

### Added
- `trees.highlight_clade(..., stroke=…, stroke_width=…)` — outline a clade instead of, or as well as,
  filling it. `color="none"` with a stroke leaves the outline alone, the usual mark for "this clade
  is drawn enlarged in the next panel" (#24).
- `Figure.clade_box(name)` — the clade box's pixel corners, computed from the layout before anything
  is drawn, so the zoom lines into another panel can be laid out first. `highlight_clade` draws that
  same box, from the same helper (#24).
- `highlight_clade` now marks a clade in every layout, each in the shape that layout has: a box where
  y is tip order, a wedge between the clade's first and last tip angles in the radial layout, and a
  hull around the clade's own branches in the unrooted one. It used to draw on the rectangular layout
  and return silently on the other two. `pad_px` is the room left in the direction with no tip
  spacing to measure against (#26).

### Changed
- `highlight_clade` raises on a clade name the tree does not have, instead of drawing nothing:
  silence there reads as a clade not worth marking rather than as a typo.

## [0.8.0] - 2026-09-30

### Added
- `trees.color_branches(width={node: width})` — a width per branch, not one for the layer. A branch
  with no width of its own takes the style's. The drop into a child follows the child's width, as it
  already follows the child's colour, so a thick lineage no longer fattens the whole bar at every
  node it passes through (#25, #28).
- `trees.color_branches(others="keep")` — leave a branch with no value exactly as the base plot drew
  it. Two layers, each mapping a few branches, need it: otherwise the second repaints the first's
  work in the default colour, and the only way out was `branch_color="none"`, which silently hides
  branches nobody mapped. The default, `"repaint"`, is unchanged (#25).
- `trees.lineage(tree, name)` — the named nodes from the root down to that node, ready to feed a
  width or a colour map. `trees.highlight_lineage(name, width=…)` draws that path thicker in one
  line: after a colouring layer it paints over it, before one it reads as an outline (#28).

## [0.7.0] - 2026-09-30

### Added
- `trees.color_branches(values, gradient=...)` — `False` paints each branch flat in its own colour,
  for a number that belongs to the branch as a whole: a count of events on it, a rate fitted for it,
  a support value. A gradient misreads those twice, shading the branch by its *parent's* value and
  suggesting a change along a branch the data says nothing about. The colormap and the colorbar are
  unaffected, which the hand-rolled workaround could not manage. Left unset, nothing changes (#13).

### Fixed
- The connector from a node down into a child is where that child's branch begins, so it is now
  painted in the child's colour. A map covering every branch leaves out the root, which has no
  branch of its own, and the root's bar went unpainted: the two clades floated apart with nothing
  joining them. Under a gradient the child's branch starts in the parent's colour, so there the drop
  keeps it and no gradient figure moves. The radial ring is cut per child only when they differ (#27).

## [0.6.0] - 2026-09-30

### Added
- `trees.branch_spindles(marks)` — a lens drawn along a branch at a time, sitting on a stretch of
  branch in the mark's colour that fades into the branch's own colour at both ends, so the mark
  grows out of the line instead of floating on it. `into` names the colour it fades into, for a
  branch painted by `color_branches`. Rectangular and radial layouts (#19).
- `trees.node_halves({node: (left, right)})` — a disc at a node split in two, each half a colour or
  open, for two states at once at every ancestor (#20).

### Fixed
- `branch_spindles` on a branch too short for the lens shortened the lens but kept its height, so
  the spindle stood up as a sliver taller than it was long. The height now shrinks by the same
  factor, and every spindle in a figure keeps one shape (#22).

## [0.5.1] - 2026-09-21

### Fixed
- `trees.branch_events` drew a transfer arrow wherever the time said, even when the donor or the
  recipient no longer existed then. The arrow sat on a row whose branch had already ended, which
  reads as a transfer that never happened. Such a transfer is now refused, and the message names the
  window where the two lineages do exist — a figure of times measured from the present, or without
  the root stem, misses it the same way, and the window is what says so. Two lineages that never
  coexist say that instead. This is the `clamp` argument, which already kept point markers on their
  branch; `clamp=False` places everything exactly as given. A transfer is refused rather than moved,
  because moving it would redraw it at a time the caller never gave.

## [0.5.0] - 2026-09-21

### Added
- An event given to `trees.branch_events` may carry its own style. `weight` (0-1) scales the arrow's
  width, the glyph's size and the opacity of both, between a floor and the kind's full style — the
  figure this is for is transfers summed over gene families, where every pair carries a count and a
  few hundred arcs only read if width follows it (`weight = n / n_max`). `color` and `size` override
  the kind's colour and the layer's size for that one event. An event with no override is drawn
  exactly as before, and the legend keeps showing the kind's own colour. `weight_floor` (default
  0.25) is how much of the style a weight of 0 keeps, so the lightest mark stays on the page (#11).
- `Canvas.arrow` and `Canvas.raw_marker` take an `opacity`. A fully opaque arrow or glyph writes no
  opacity attribute, so every figure drawn before this renders byte for byte as it did.

## [0.4.0] - 2026-09-21

### Added
- `trees.title(text)` — a title centred over the panel, in the top margin above the tree. `note`
  pins text to a corner, which is where something *about* a figure belongs; a title belongs over the
  middle of it. `size`, `dy` and `color` set the rest, and the title stays on the page even on a
  thin top margin (#9).
- `trees.legend` gains `loc`, the four corners `branch_events` already takes. The default stays
  `"top-left"`, so no existing figure moves its legend. A right corner right-aligns the block on the
  right margin, and a bottom corner ends it on the bottom margin. A rectangular tree fills the upper
  left of its panel, so the top left is often the one corner a legend cannot share (#10).

### Changed
- `note` and `legend` raise on a `loc` that is not one of the four corners, at the point it is
  written. `note(loc="top-centre")` used to fall through the `"left" in loc` test and print
  right-aligned; the message names `title()` for the centred case.

## [0.3.1] - 2026-09-17

### Fixed
- `trees.time_marker` drew nothing on the radial and unrooted layouts, silently. It now draws a
  circle at that distance from the centre on a radial tree, with the same colour, width and dash
  arguments. A radial time is shifted by the root stem, as `branch_events` already shifts its
  events, because the radial layout starts at the crown. The unrooted layout raises instead of
  skipping: it places branches by angle, so a distance from the origin is not a place on it (#8).

## [0.3.0] - 2026-09-14

### Added
- `ph.below(tree, panel)` — the x-axis twin of `beside`: a panel under a rectangular tree that shares
  its time axis, with an optional time axis under the panel. The tree keeps its size and margins,
  every node stays on its pixel, and the composite is drawn as vectors, so it needs no cairosvg (#7).
- `trees.node_points({node: value})` — the panel for it: one point per named node, internal nodes
  included, at the node's time. Options: per-node `colors`, `line=True` to join the points, a zero
  line when the range crosses 0, and round y ticks. A name not in the tree raises an error.
- `Figure.geometry()` now also gives `nodes` (every node's pixel position, internal ones included)
  and `px(x)`, the time-to-pixel mapping, so other panels can line up with the x axis.
- `Style` gains `margin_left`, `margin_right`, `margin_top` and `margin_bottom`. Each defaults to
  `margin`, so existing figures render byte for byte as before. The tree guides use the side they sit on.

## [0.2.17] - 2026-08-23

### Added
- `trees.color_history` works on the radial layout. Each branch is painted as its state mosaic,
  running outward along the node's angle, and the arc at a speciation takes the branch's end state.
- `trees.branch_events` works on the radial layout. Point marks and transfer arrows are placed in
  polar coordinates, and each glyph turns to follow its branch.
- `trees.ring` gains `edge` and `edge_width`, which outline every sector in one colour, so a white
  sector still shows as a cell.
- `trees.legend` gains `entries`, an explicit `{label: colour}` list, for a figure whose scale slot
  holds a continuous ring. It also gains `dy`, to sit below a `colorbar` in the same corner.
- `trees.legend` and `trees.colorbar` gain `inset`, which anchors the corner at a fixed distance
  instead of the figure margin. A figure with a large margin keeps its guides in the corner, clear
  of its rings.
- `CITATION.cff`, the citation metadata for the Zenodo DOI.

### Fixed
- On a radial tree, `branch_events` marks landed one stem length too far out. The radial layout
  drops the root stem, and the event distances now drop it too.
- On a radial tree, a state-switch triangle puts its tip at the event's time, with its body over the
  state it leaves, and has a thin dark outline. Before, its wide base read as the point.

## [0.2.16] - 2026-08-22

### Added
- `trees.ring(values)` — an outer ring of coloured arcs around a radial tree, one contiguous segment
  per tip merging same-coloured neighbours into a band; `radius_pct` sets where the ring sits.
- `trees.tip_track(..., shape=…)` — the tip chip can now be any marker glyph (`"circle"`, `"square"`,
  …), not only a square.
- `trees.rubberband(values)` — a smooth, round population band wrapped around a radial tree, coloured
  by `values` like `color_branches`. It traces the tree's outline from the root, holds it a constant
  distance out from the branches (so the margin is even all the way around), rounds it by smoothing
  over angle, and clamps it so it never crosses a branch. `gap` sets that constant distance, `smooth`
  the roundness (fraction of the turn averaged over), `width` the band thickness.

## [0.1.4] - 2026-08-03

### Added
- `genomes.grid(matrix)` — a `Matrix` as a standalone figure, rows x columns of coloured cells with
  no tree beside it. `heatmap` is a *panel*: `beside()` hands it one pixel row per tree tip, so it
  only exists next to a tree, and a phyletic profile of a few hundred families sorted by prevalence
  is a companion to nothing. `palette` colours values as categories (presence/absence), and
  `borders` draws the line between cells — a colour, `False`, or by default by size, since at a few
  hundred rows a hairline is a tenth of a cell and a solid block reads as criss-crossed.

## [0.1.3] - 2026-08-02

### Added
- `genomes.tracks()` — genomes as a panel beside a tree, with homologues joined by ribbons.
- Circular genomes: chunky strand-arrows, a `gene_style` option (`"wedge"` restores the classic thin
  ring), and a curved highlight band.
- `colorbar` gains `loc` (`"top-left"` default, or `"bottom-left"`) and `labels=` for the two ends.
- `color_branches` gains `limits=`, so several figures can share one colour scale.
- Colour maps: `magma`, `cividis`, and a diverging `coolwarm`.

### Changed
- `read_alignment` accepts genome-qualified FASTA headers.
- The arrowhead flare is capped on a gene-dense ring.

### Fixed
- The README's figure and LICENSE link now use absolute GitHub URLs. PyPI does not rewrite relative
  paths, so on the project page the figure rendered as a broken image and the link 404'd.

## [0.1.2] - 2026-07-27

### Added
- `genomes.bars()`, a bar panel; `trees.time_axis` gains a bold toggle.

## [0.1.1] - 2026-07-27

### Added
- Automated PyPI releases via trusted publishing.

### Changed
- `branch_events` scales the transfer arrow with `size`.

## [0.1.0] - 2026-07-27

### Added
- `phyl`, a one-shot command-line viewer: `phyl tree.nwk` renders a Newick tree to a temporary PDF
  and opens it; `-o FILE` saves to SVG/PDF/PNG instead. Flags for layout (`--radial`/`--unrooted`),
  labels (`--no-labels`/`--node-labels`), and `--no-stem`.
- The `genomes` domain (merged in from Genustrator): genome maps, synteny, and `states()` /
  `heatmap` / `alignment` panels placed beside a tree.
- Tree layers `branch_events`, `color_history`, `color_lanes`, `note`, `legend`, `time_marker`, and
  dashed branches for extinct lineages.

### Changed
- **Full rewrite** into a small, composable tree plotter. Read a tree with `loads`/`read`, build a
  figure with the layer grammar (`plot(tree) + color_branches(...) + tip_labels() + colorbar() + …`),
  and save to SVG/PDF/PNG. Own Newick parser (differential-tested against ete3), stem-aware layouts
  (`rectangular`, `radial`, `unrooted`), and a matplotlib-free viridis/palette colour module.
- `drawsvg` is now the only runtime dependency (cairosvg stays optional, for PDF/PNG).

### Removed
- The ete3-based `TreeStyle` / `VerticalTreeDrawer` API, the `phylustrator.zombi2` reconciliation
  bridge, and the `ete3` and `pandas` dependencies. ZOMBI2 support will return on the new core.

## [0.0.1] - 2025-01-01

### Added
- Initial release of Phylustrator
- VerticalTreeDrawer class for drawing phylogenetic trees in vertical orientation
- RadialTreeDrawer class for drawing phylogenetic trees in radial orientation
- TreeStyle dataclass for customizable tree visualization
- SVG export functionality
- PNG export functionality
- PDF export functionality
- Trait mapping visualization via heatmaps
- Categorical trait visualization support
- Continuous trait visualization support
- Horizontal Gene Transfer (HGT) visualization
- Clade highlighting and styling
- Leaf shape customization
- Node shape customization
- Time axes support
- Scale bars for distance reference
- Legends for trait and style information
- Jupyter notebook integration and display support
