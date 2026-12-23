"""Rate estimates below the tree

The panel below the tree uses the same time axis as the tree. Each point shows the estimated rate
directly below the corresponding node.
"""
import csv

import phylustrator as ph

tree = ph.trees.read("tree.nwk")
rate = {node: float(r) for node, r in csv.reader(open("rate.tsv"), delimiter="\t")}

fig = ph.below(ph.trees.plot(tree),
               ph.trees.node_points(rate, label="rate"))
fig.save("below.png")
