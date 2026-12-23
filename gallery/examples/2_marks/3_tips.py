"""Habitat and genome size by tip

A coloured square beside each tip indicates its habitat. Bars show genome size in megabases on a
common axis beyond the tips.
"""
import csv

import phylustrator as ph

tree = ph.trees.read("tree.nwk")
habitat = dict(csv.reader(open("habitat.tsv"), delimiter="\t"))
size = {tip: float(mb) for tip, mb in csv.reader(open("genome_size.tsv"), delimiter="\t")}
colors = {"Marine": "#4C78A8", "Freshwater": "#72B7B2", "Soil": "#B07AA1", "Host": "#E45756"}

fig = (ph.trees.plot(tree, style=ph.Style(height=700))
       + ph.trees.tip_track(habitat, palette=colors, size=7)
       + ph.trees.tip_bars(size, width=160, ticks=(0, 5, 10, 15), label="Genome size (Mb)")
       + ph.trees.legend(entries=colors, loc="below"))
fig.save("tips.png")
