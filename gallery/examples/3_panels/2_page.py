"""Two tree layouts on one page

Two lettered panels show the same tree side by side under a centred title. The page spans one
journal column, 482 points wide.
"""
import phylustrator as ph

tree = ph.trees.read("apes.nwk")

left = ph.trees.plot(tree) + ph.trees.tip_labels()
right = ph.trees.plot(tree, layout="diagonal") + ph.trees.tip_labels()
fig = ph.page([[left, right]], width=482, units="pt", title="One tree, two drawings", letters=True)
fig.save("page.png")
