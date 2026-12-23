"""Habitat ring on a radial tree

A coloured ring outside the tips of the same tree in radial layout shows each tip's habitat. Each
habitat label appears once, beside the longest run of tips from that habitat.
"""
import csv

import phylustrator as ph

tree = ph.trees.read("tree.nwk")
habitat = dict(csv.reader(open("habitat.tsv"), delimiter="\t"))
colors = {"Marine": "#4C78A8", "Freshwater": "#72B7B2", "Soil": "#B07AA1", "Host": "#E45756"}

fig = (ph.trees.plot(tree, layout="radial", style=ph.Style(width=700, height=700))
       + ph.trees.ring(habitat, palette=colors, labels=True, label_once=True))
fig.save("ring.png")
