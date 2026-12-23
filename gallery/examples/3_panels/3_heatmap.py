"""Gene copy numbers beside the tree

The heatmap shows copy numbers for 12 gene families in 16 genomes. Each row aligns with its
corresponding tip in the tree.
"""
import csv

import phylustrator as ph

tree = ph.trees.read("small.nwk")
header, *rows = csv.reader(open("copies.tsv"), delimiter="\t")
copies = ph.genomes.Matrix(rows=[r[0] for r in rows], cols=header[1:],
                           values=[[int(v) for v in r[1:]] for r in rows])

fig = ph.beside(ph.trees.plot(tree) + ph.trees.tip_labels(), ph.genomes.heatmap(copies),
                width=900)
fig.save("heatmap.png")
