"""Uncertainty in node ages

A bar at each node of the dated tree shows the age interval that the dating program reports for
that node.
"""
import csv

import phylustrator as ph

tree = ph.trees.read("tree.nwk")
spans = {node: (float(low), float(high))
         for node, low, high in csv.reader(open("ages.tsv"), delimiter="\t")}

fig = (ph.trees.plot(tree, style=ph.Style(branch_width=1.2, margin_left=170))
       + ph.trees.node_intervals(spans, before_present=True)
       + ph.trees.time_axis("million years ago", before_present=True))
fig.save("intervals.png")
