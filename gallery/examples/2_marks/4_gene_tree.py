"""Annotated gene tree

The gene tree shows tip groups, marked tips, support values on deep branches and arrows with event
counts. A small inset in one corner shows the whole tree.
"""
import csv
import random

import phylustrator as ph

tree = ph.trees.read("family.nwk")
tips = [row[0] for row in csv.reader(open("groups.tsv"), delimiter="\t")][1:]
rng = random.Random(1)
marked, references = rng.sample(tips, 20), rng.sample(tips, 40)

fig = (ph.trees.plot(tree, layout="unrooted", daylight="backbone",
                     style=ph.Style(width=820, height=820, branch_width=0.7))
       + ph.trees.clades("groups.tsv", columns=("tip", "group"))
       + ph.trees.node_dots(marked, size=5, color="#E5533D", stroke="#333333", stroke_width=0.6)
       + ph.trees.support(95)
       + ph.trees.arrows({"Gamma": 12, ("g012", "g040"): 3})
       + ph.trees.inset(references, label="References")
       + ph.trees.scale_bar())
fig.save("gene_tree.png")
