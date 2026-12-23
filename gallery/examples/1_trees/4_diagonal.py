"""Diagonal tree of five apes

Straight, sloping branches extend downwards from the root at the top of this tree of five apes. The
tikz style uses the serif type and fine black lines typical of LaTeX figures.
"""
import phylustrator as ph

tree = ph.trees.read("apes.nwk")

fig = (ph.trees.plot(tree, layout="diagonal", orientation="down",
                     style=ph.styles.tikz(width=420, height=280))
       + ph.trees.tip_labels())
fig.save("diagonal.png")
