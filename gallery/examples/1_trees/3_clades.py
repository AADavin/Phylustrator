"""Groups on an unrooted gene tree

A table assigns each of the 282 tips in this unrooted gene tree to a group. Each group has a shaded
hull behind its branches and a label outside the tree.
"""
import phylustrator as ph

tree = ph.trees.read("family.nwk")

fig = (ph.trees.plot(tree, layout="unrooted", daylight="backbone",
                     style=ph.Style(width=760, height=760, branch_width=0.7))
       + ph.trees.clades("groups.tsv", columns=("tip", "group"))
       + ph.trees.scale_bar())
fig.save("clades.png")
