# Phylustrator

A small, composable plotter for evolutionary figures. Two domains share one grammar: **`ph.trees`**
plots phylogenetic trees and **`ph.genomes`** plots genomes, synteny and alignments. Start a figure,
add layers with `+`, and save it to SVG, PDF, or PNG.

**[See the examples gallery](https://aadavin.github.io/Phylustrator/gallery.html)**: each figure
with the code that drew it and the data file it read.

![A 100-tip tree with branches coloured by a Brownian-motion trait](https://raw.githubusercontent.com/AADavin/Phylustrator/main/docs/img/tree.png)

## Install

```bash
pip install git+https://github.com/AADavin/Phylustrator
```

SVG output needs nothing else; for PDF/PNG also install `cairosvg` (`pip install cairosvg`).

## Trees

```python
import phylustrator as ph

tree = ph.trees.loads("((((Human:6,Chimp:6)a:2,Gorilla:8)b:3,Orang:11)c:5,Gibbon:16)root;")
brain = {"Human": 1350, "Chimp": 400, "Gorilla": 500, "Orang": 400, "Gibbon": 100,
         "a": 650, "b": 560, "c": 500, "root": 470}

(ph.trees.plot(tree)
 + ph.trees.color_branches(brain)
 + ph.trees.tip_labels()
 + ph.trees.colorbar("brain size (cc)")
 + ph.trees.time_axis("million years")).save("tree.png")
```

That is the whole idea: `plot(tree)` starts a figure and each `+ layer` adds one decoration.

- **Layouts** — `rectangular` (default), `radial`, `unrooted`, `diagonal`. The diagonal layout
  joins each parent to its child with one straight slanted segment, the shape of a textbook
  diagram, and is the one that turns: `plot(tree, layout="diagonal", orientation="down")` puts the
  root at the top with the tips along the bottom, names upright.
- **Styles** — `ph.styles.tikz()` is a whole figure's look in one call: serif text, fine black
  lines, squared-off branch ends, a white page — a small figure that sits in a LaTeX document
  without looking like it came from somewhere else. Every field is an ordinary `Style` field, so
  `tikz(branch_width=1.4)` is yours to set. With Computer Modern installed, `ph.styles.tikz_math()`
  plus `tip_labels(values={n: ph.styles.maths(n) for n in names})` matches a LaTeX document
  exactly: the title in cmr, the taxon names in cmmi, the face `$a$` is set in.
- **Layers** — `color_branches`, `color_history`, `tip_labels`, `node_labels`, `tip_track`,
  `branch_events`, `branch_markers`, `branch_spindles`, `node_halves`, `colorbar`, `legend`, `time_axis`,
  `time_marker`, `scale_bar`, `note`, `title`, `highlight_clade`, `highlight_lineage`,
  `node_intervals`, `node_dots`, `tube` and `gene_path` (a species tree as a tube with a
  gene's history inside it). `legend` and `note` take a corner, or `loc="right"` /
  `loc="below"` to sit outside the panel where no tree shape can cover them;
  `title` is centred over the panel. `branch_spindles` marks a branch with a lens that fades into
  the branch's own colour, and `node_halves` puts a two-colour disc on a node.
  An event given to `branch_events` can carry a `weight`, so arcs and marks scale with the count
  they stand for.
- **Tip bars** — `tip_bars(values, width=220, ticks=(1000, 2000, 3000), label="Genes per genome")`
  draws proportional bars on one numeric axis, beyond the furthest tip of a rectangular tree.
  Put it after `tip_labels()` to clear the names. Values must be finite and nonnegative;
  an explicit `vmax` clips larger values. Right- and left-growing trees are supported.
- **Panels** — `node_points` and `band`, placed under a rectangular tree with
  `ph.below(tree, panel)`. The panel shares the tree's time axis, so a value measured at a node
  sits directly under that node; `node_points(intervals=…)` adds its uncertainty as a whisker,
  and `band` shades between a low and a high series for a quantity sampled along the tree.
  `ph.below(tree, [first, second], labels=["Method A", "Method B"])` overlays panels on a
  shared y axis. Its range includes every series and interval, with one y label from the first
  panel and a colour key below the time axis; the original panels keep their own ranges.

### Gene trees

A gene family tree usually comes with a table saying which tip belongs to which group, not with
named nodes. `clades` takes that table as it is:

```python
tree = ph.trees.read("family.nwk")

(ph.trees.plot(tree, layout="unrooted", daylight="backbone", style=ph.Style(branch_width=0.7))
 + ph.trees.clades("groups.tsv", columns=("tip", "family"))
 + ph.trees.node_dots(marked, color="#E5533D", stroke="#333333")
 + ph.trees.support(95)
 + ph.trees.arrows({"Gamma": 12, ("tip_12", "tip_40"): 3})
 + ph.trees.inset(references, label="References")
 + ph.trees.scale_bar()).save("family.png")
```

![An unrooted tree of 282 tips in eight groups, each shaded with a hull and named outside the tree, with support values on the backbone, arrows with counts and an inset of the whole tree](https://raw.githubusercontent.com/AADavin/Phylustrator/main/docs/img/clades.png)

Each group is shaded with a hull under the branches: a point at its crown, straight sides, a round
end and a thin dark outline. Its name goes outside the tree, with a leader line back to the hull.
The table can also be a `{tip: group}` or a `{group: [tips]}` dict.

- Use the equal-angle layout, `layout="unrooted"`. It gives each group a slice of the circle, so
  a group is a narrow broom and its hull covers no one else's branches.
- Add `daylight="backbone"` when the tree bends into a half circle. It spreads only the backbone,
  so each group keeps its shape, and turns the drawing to fill the page. Plain `daylight=True`
  fans every group open, and the hulls start to cover each other.
- A group is looked for on **both sides of every branch**, because a tree written by a program has
  a root that means nothing. A group that straddles it is still one hull.
- A group gets a hull when one clean side of one branch holds more than half of its tips (`most=`).
  The tips left outside are counted in a warning.
- A group scattered over the tree gets no hull, but it is still named: a thin bracket marks its
  biggest clean piece, and the name sits beside it with a leader line. The warning says how much of
  the group that piece holds. `scattered="none"` leaves such groups out.
- No leader line crosses another group's hull when some other place for the name avoids it.
- `palette={group: colour}` colours some hulls and their names, `labels={group: text}` renames
  them, and `labels=False` leaves them out. The unrooted and radial layouts are supported.
- `support(95)` writes the support values of at least 95 on the **deep** branches: those with at
  least `tips` tips on each side, 2% of the tips by default. It skips branches inside a hull, and
  moves a value along its branch or to its other side until it clears every branch and value. It
  reads the values tree programs write as node names: `100`, `0.98`, or `88.5/100`, of which it
  takes the last.
- `arrows({target: count})` points a short arrow at each target, with the count at its tail. A
  target is a group's name from `clades`, a tip, a clade's node name, or a list of tips; the arrow points at its outermost tip
  and comes in from outside the tree. `angle=90` points them all down instead.
- `inset(tips, label=...)` draws the whole tree again, small and grey, in the corner that hides
  least, with `tips` as dots and `label` as their key. It shrinks, to 70% at most, rather than cover
  a name, a key, the scale bar or the tree.

## One page, several figures

`ph.page` nests whole figures as vectors — two trees side by side, a tree beside a panel, a small
inset — with one title centred over the lot and optional panel letters:

```python
ph.page([[ph.trees.plot(t1) + ph.trees.tip_labels(),
          ph.trees.plot(t2) + ph.trees.tip_labels()]],
        width=482, units="pt", title="The same tree under two analyses",
        letters=True).save("figure1.pdf")
```

`units` gives the page a physical size, so it hits a journal's column width exactly. `ph.beside`
and `ph.below` still pair one tree with one companion panel, lined up on the tips or on the time
axis; a composite from either can itself go on a page.

Keep a subset of leaves before plotting a dense tree:

```python
tree = ph.trees.loads("(((A:1,B:1):1,C:2):1,(D:1.5,E:1.5):1.5);")
small = tree.prune(keep={"A", "C", "D"})
print(ph.trees.dumps(small))  # ((A:2,C:2):1,D:3);
```

Pruning returns a new tree, preserves leaf order and surviving node names, and adds branch lengths
when collapsing nodes with a single remaining child. If the root collapses, its length is included
in the new root's stem. Empty selections and unknown leaf names raise `ValueError`.

For measurements sampled between tree nodes, use a time-keyed panel:

```python
measured = {0.0: 12.0, 0.5: 18.0, 1.0: 25.0, 1.5: 31.0, 2.0: 29.0}
ph.below(fig, ph.trees.time_points(measured, line=True, label="Rate"))
```

`time_points` uses the same time-to-pixel mapping as `band` and accepts the styling, y limits and
uncertainty intervals of `node_points`; its `colors` and `intervals` mappings are keyed by time.
For a line without visible markers, pass `line=True, size=0`.

For a circular tree with groups split into several runs, name each group once at the centre of its
largest run:

```python
fig = (ph.trees.plot(tree, layout="radial")
       + ph.trees.ring(groups, labels=True, label_once=True, min_run=2))
```

`min_run` hides labels on runs with fewer than that many tips, while keeping all coloured sectors.
Both options also work with `labels={group: text}` and on unrooted rings. The defaults still name
every run, including single tips.

To show groups crossing one cut line, give their highlights the same starting depth. This also
gives a one-tip group a box with a visible width:

```python
fig = (ph.trees.plot(tree, stem=False)
       + ph.trees.highlight_clade("A", start=0.5)
       + ph.trees.highlight_clade("bc", start=0.5)
       + ph.trees.time_marker(0.5, label="cut"))
```

`start` uses the `time_marker` scale. It sets the depth edge on rectangular and diagonal trees
(including turned trees), or the exact inner radius on radial trees after subtracting the root
stem. Omit it to start at each clade's own node. `fig.clade_box(..., start=0.5)` supplies the matching
pixel box for zoom connectors. Unrooted trees have no depth axis and reject this option.

For rates or counts spanning orders of magnitude, the time panels under a tree accept
`log=True`:

```python
rates = ph.trees.node_points({"r": 6, "x": 170, "y": 30000}, line=True, log=True)
ph.below(fig, rates)
```

Both `node_points` and `band` use a base-10 y axis with decade ticks. Values, interval endpoints,
band middle values and fixed `vmin`/`vmax` limits must be positive and finite; an invalid
measurement raises an error naming its node or time. The default scale remains linear.

## Genomes

The same grammar, for genome maps. Plot a genome as a line or a ring, colour genes by family or
strand, link two genomes with synteny ribbons, or set a copy-number heatmap / alignment beside a tree.

```python
import phylustrator as ph

G = ph.genomes.read_gff("genome.gff")           # {name: Genome}
genome = next(iter(G.values()))
(ph.genomes.plot(genome, layout="circular", coordinates="nucleotide")
 + ph.genomes.genes(by="strand")
 + ph.genomes.position_axis()).save("ring.png")
```

- **Layouts** — `linear`, `circular`, and `stack` (one genome per row, for synteny).
- **Layers** — `genes`, `synteny`, `highlight`, `position_axis`.
- **Panels** — `heatmap`, `alignment`, placed next to a tree with `ph.beside(tree, panel)`.

## ZOMBI2 I/O

`ph.zombi` reads the output of the [ZOMBI2](https://github.com/AADavin/zombi2) genome-evolution
simulator into the data models above — kept in one clearly-separated layer so the core stays
format-agnostic:

```python
import phylustrator as ph

G = ph.zombi.read_genomes("run/genomes")        # {lineage: Genome}
M = ph.zombi.read_profiles("run")               # family x genome copy-number Matrix
aln = ph.zombi.read_alignment("run", family=0)  # Alignment keyed by genome
tree = ph.zombi.read_species_tree("run")        # a Tree
```

## Command line

`phyl` is a one-shot tree viewer — hand it a Newick file:

```bash
phyl tree.nwk                 # render to a temporary PDF and open it
phyl tree.nwk -o fig.svg      # save instead (format from the extension: .svg / .pdf / .png)
phyl tree.nwk --radial --no-labels
```

Flags: `--layout {rectangular,radial,unrooted,diagonal}` (or `--radial` / `--unrooted`),
`--orientation {right,down,left,up}` for a diagonal tree, `--tikz`, `--no-labels`,
`--node-labels`, `--no-stem`, `--no-open`. Colouring and everything else live in the Python API.

## Dependencies

Only `drawsvg` (plus `cairosvg` for PDF/PNG). No `ete3`, no `matplotlib`.

## License

MIT — see [LICENSE](https://github.com/AADavin/Phylustrator/blob/main/LICENSE).
