"""Clade shading and a time marker

The key identifies the two clades by the colour of the shading behind their branches. A dashed line
marks 40 million years ago.
"""
import phylustrator as ph

tree = ph.trees.read("tree.nwk")

fig = (ph.trees.plot(tree)
       + ph.trees.highlight_clade("n32", color="#F58518")
       + ph.trees.highlight_clade("n66", color="#4C78A8")
       + ph.trees.time_marker(60, label="40 Ma")         # 60 from the root of a 100 Ma tree
       + ph.trees.legend(entries={"Clade A": "#F58518", "Clade B": "#4C78A8"}, loc="auto")
       + ph.trees.time_axis("million years ago", before_present=True))
fig.save("highlight.png")
