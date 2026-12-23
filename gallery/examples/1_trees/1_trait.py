"""Branch colour by trait value

On this dated tree of 80 tips, each branch is coloured by a trait. The colour fades from the parent
node's value to the child node's, and the axis shows millions of years before the present.
"""
import csv

import phylustrator as ph

tree = ph.trees.read("tree.nwk")
trait = {node: float(value) for node, value in csv.reader(open("trait.tsv"), delimiter="\t")}

fig = (ph.trees.plot(tree, style=ph.Style(headroom=50))
       + ph.trees.color_branches(trait)
       + ph.trees.colorbar("trait")
       + ph.trees.time_axis("million years ago", before_present=True))
fig.save("trait.png")
