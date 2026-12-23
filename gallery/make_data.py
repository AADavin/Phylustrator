"""Write the gallery's example data to ``gallery/data/``.

    python gallery/make_data.py

Every file is synthetic and drawn from a fixed seed, so a rerun writes the same bytes. The examples
read these files by name; the site serves them at ``data/<file>`` so a reader can download them and
run an example as it is printed.
"""

from __future__ import annotations

import math
import pathlib
import random

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "data"


# --- trees -------------------------------------------------------------------------------------------

class N:
    """A node of a tree being built: a name, a branch length and children."""

    def __init__(self, name, length=0.0, children=()):
        self.name, self.length, self.children = name, length, list(children)

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()

    def newick(self, digits=3):
        inner = "(" + ",".join(c.newick(digits) for c in self.children) + ")" if self.children else ""
        return f"{inner}{self.name}:{self.length:.{digits}f}"


def yule(n, age, rng, tip="t"):
    """A dated tree of ``n`` tips by a backwards Yule process, its root ``age`` before the tips.

    Tips are ``t01``, ``t02``... in drawing order; inner nodes are ``n1``, ``n2``... from the root.
    """
    width = len(str(n))
    lineages = [(N(None), 0.0) for _ in range(n)]       # (node, time back from the tips)
    t = 0.0
    while len(lineages) > 1:
        k = len(lineages)
        t += rng.expovariate(k)
        i, j = rng.sample(range(k), 2)
        (a, ta), (b, tb) = lineages[i], lineages[j]
        a.length, b.length = t - ta, t - tb
        lineages = [x for m, x in enumerate(lineages) if m not in (i, j)] + [(N(None, 0, [a, b]), t)]
    root, height = lineages[0]
    scale = age / height
    for node in root.walk():
        node.length *= scale
    root.length = 0.0
    tips = inner = 0
    for node in root.walk():
        if node.children:
            inner += 1
            node.name = f"n{inner}"
        else:
            tips += 1
            node.name = f"{tip}{tips:0{width}d}"
    return root


def ages(root):
    """``{name: age}``, the age of each node before the tips of an ultrametric tree."""
    depth, out = {}, {}

    def down(node, d):
        depth[node.name] = d
        for c in node.children:
            down(c, d + c.length)

    down(root, 0.0)
    height = max(depth.values())
    for name, d in depth.items():
        out[name] = height - d
    return out


def brownian(root, rng, sigma=1.0, start=0.0):
    """``{name: value}``: a Brownian-motion trait evolved from the root down."""
    out = {root.name: start}

    def down(node):
        for c in node.children:
            out[c.name] = out[node.name] + rng.gauss(0.0, sigma * math.sqrt(c.length))
            down(c)

    down(root)
    return out


def habitats(root, states, rng, flips=3):
    """``{tip: state}``: each of ``states[1:]`` taken over by one clade of 6 to 20 tips, the rest
    ``states[0]``, then a few tips moved at random, the way a habitat is spread over a real tree."""
    tips = {n.name: [t.name for t in n.walk() if not t.children] for n in root.walk()}
    out = {t: states[0] for t in tips[root.name]}
    taken = set()
    for state in states[1:]:
        pool = [k for k, v in tips.items() if 6 <= len(v) <= 20 and not taken & set(v)]
        clade = rng.choice(pool)
        taken |= set(tips[clade])
        out.update({t: state for t in tips[clade]})
    for t in rng.sample(sorted(out), flips):
        out[t] = rng.choice(states)
    return out


def write_tsv(path, rows):
    path.write_text("".join("\t".join(str(v) for v in row) + "\n" for row in rows))


# --- the gene family of the README figure ------------------------------------------------------------

def family(rng):
    """The README's unrooted gene tree: eight groups on a long backbone, support on inner nodes."""
    names = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Eta", "Theta"]
    sizes = [45, 30, 38, 26, 34, 40, 33, 36]
    tips = iter(f"g{i:03d}" for i in range(1, sum(sizes) + 1))
    groups = {}

    def clade(n, group):
        if n == 1:
            name = next(tips)
            groups[name] = group
            return f"{name}:{rng.uniform(0.05, 0.6):.3f}"
        k = rng.randint(1, n - 1)
        left, right = clade(k, group), clade(n - k, group)
        return f"({left},{right}){rng.choice([62, 78, 88, 97, 100])}:{rng.uniform(0.02, 0.3):.3f}"

    parts = [clade(n, g) for n, g in zip(sizes, names)]
    parts = [p.rsplit(":", 1)[0] + f":{rng.uniform(0.4, 0.9):.3f}" for p in parts]
    backbone = parts[0]
    for p in parts[1:-2]:
        backbone = f"({backbone},{p}){rng.choice([95, 96, 98, 100])}:{rng.uniform(0.3, 0.6):.3f}"
    return f"({backbone},{parts[-2]},{parts[-1]});", groups


# --- genomes -----------------------------------------------------------------------------------------

def genomes(rng, n_genes=48):
    """Three circular genomes sharing gene families, each a few inversions away from the last."""
    order = [(f"f{i:02d}", rng.choice([1, -1])) for i in range(1, n_genes + 1)]
    out = {}
    for name in ("strain_A", "strain_B", "strain_C"):
        out[name] = list(order)
        for _ in range(2):                                  # two inversions to the next genome
            i, j = sorted(rng.sample(range(n_genes), 2))
            order = order[:i] + [(f, -s) for f, s in reversed(order[i:j + 1])] + order[j + 1:]
    return out


def gff(genomes_, rng):
    lines = ["##gff-version 3"]
    for name, order in genomes_.items():
        pos, rows = 1, []
        for fam, strand in order:
            pos += rng.randint(60, 400)
            length = rng.randint(500, 2400)
            rows.append((pos, pos + length - 1, fam, strand))
            pos += length
        total = pos + rng.randint(200, 800)
        lines.append(f"##sequence-region {name} 1 {total}")
        lines.append(f"{name}\tgallery\tregion\t1\t{total}\t.\t+\t.\tID={name};Is_circular=true")
        for k, (a, b, fam, strand) in enumerate(rows, start=1):
            s = "+" if strand > 0 else "-"
            lines.append(f"{name}\tgallery\tgene\t{a}\t{b}\t.\t{s}\t.\tID={name}_{k};family={fam}")
    return "\n".join(lines) + "\n"


def evolve_sites(root, n_sites, rng, rate=0.012):
    """``{tip: sequence}``: DNA evolved down the tree under Jukes-Cantor, site rates gamma-like."""
    rates = [rng.gammavariate(0.5, 2.0) for _ in range(n_sites)]
    seqs = {root.name: [rng.choice("ACGT") for _ in range(n_sites)]}

    def down(node):
        for c in node.children:
            parent = seqs[node.name]
            child = []
            for base, r in zip(parent, rates):
                p = 0.75 * (1 - math.exp(-4 / 3 * rate * r * c.length))
                child.append(rng.choice([b for b in "ACGT" if b != base]) if rng.random() < p else base)
            seqs[c.name] = child
            down(c)

    down(root)
    return {name: "".join(s) for name, s in seqs.items() if name.startswith("s")}


def main():
    DATA.mkdir(exist_ok=True)
    rng = random.Random(2026)

    # a small tree everyone knows: the README's apes
    (DATA / "apes.nwk").write_text(
        "((((Human:6,Chimp:6)a:2,Gorilla:8)b:3,Orang:11)c:5,Gibbon:16)root;\n")

    # an 80-tip dated tree, 100 million years deep, with a trait and a habitat
    tree = yule(80, 100.0, rng)
    (DATA / "tree.nwk").write_text(tree.newick() + ";\n")
    trait = brownian(tree, rng, sigma=0.35)
    write_tsv(DATA / "trait.tsv", [(k, f"{v:.3f}") for k, v in trait.items()])
    habitat = habitats(tree, ["Marine", "Soil", "Freshwater", "Host"], rng)
    write_tsv(DATA / "habitat.tsv", sorted(habitat.items()))
    size = {k: round(2.0 + 1.1 * math.exp(0.25 * v) + rng.uniform(-0.3, 0.3), 2)
            for k, v in trait.items() if k.startswith("t")}
    write_tsv(DATA / "genome_size.tsv", sorted(size.items()))
    age = ages(tree)
    spans = []
    for k, a in age.items():
        if k.startswith("n"):
            w = a * rng.uniform(0.08, 0.22)
            spans.append((k, f"{max(a - w * rng.uniform(0.6, 1.0), 0.0):.2f}", f"{a + w:.2f}"))
    write_tsv(DATA / "ages.tsv", spans)
    rate = brownian(tree, rng, sigma=0.12)
    write_tsv(DATA / "rate.tsv", [(k, f"{math.exp(v):.3f}") for k, v in rate.items() if k.startswith("n")])

    # the README's gene family: an unrooted tree and a table of its groups
    newick, groups = family(random.Random(7))
    (DATA / "family.nwk").write_text(newick + "\n")
    write_tsv(DATA / "groups.tsv", [("tip", "group")] + list(groups.items()))

    # a 16-tip tree with a copy-number table and an alignment of its tips
    small = yule(16, 40.0, rng, tip="s")
    (DATA / "small.nwk").write_text(small.newick() + ";\n")
    tips = [n.name for n in small.walk() if not n.children]
    fams = [f"fam{i}" for i in range(1, 13)]
    present = brownian(small, rng, sigma=0.5)
    rows = [("genome", *fams)]
    for t in tips:
        rows.append((t, *[max(0, round(1 + present[t] * (i % 3 - 1) + rng.gauss(0, 0.6)))
                          for i, _ in enumerate(fams)]))
    write_tsv(DATA / "copies.tsv", rows)
    seqs = evolve_sites(small, 80, rng)
    (DATA / "alignment.fasta").write_text("".join(f">{t}\n{seqs[t]}\n" for t in tips))

    # three circular genomes, a few inversions apart
    (DATA / "genomes.gff").write_text(gff(genomes(rng), rng))

    for path in sorted(DATA.iterdir()):
        print(f"wrote {path.relative_to(HERE)}")


if __name__ == "__main__":
    main()
