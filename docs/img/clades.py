"""Draws docs/img/clades.png, the README's gene-tree example, on a generic random tree.

    python docs/img/clades.py
"""
import pathlib
import random

import phylustrator as ph

rng = random.Random(7)
NAMES = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Eta", "Theta"]
SIZES = [45, 30, 38, 26, 34, 40, 33, 36]                  # 282 tips; tip_12 and tip_40 are Alpha
tips = iter(f"tip_{i}" for i in range(sum(SIZES)))
groups = {}


def clade(n, group):
    """A random binary subtree of n tips, with support values on its inner branches."""
    if n == 1:
        name = next(tips)
        groups[name] = group
        return f"{name}:{rng.uniform(0.05, 0.6):.3f}"
    k = rng.randint(1, n - 1)
    left, right = clade(k, group), clade(n - k, group)
    return f"({left},{right}){rng.choice([62, 78, 88, 97, 100])}:{rng.uniform(0.02, 0.3):.3f}"


parts = [clade(n, g) for n, g in zip(SIZES, NAMES)]
parts = [p.rsplit(":", 1)[0] + f":{rng.uniform(0.4, 0.9):.3f}" for p in parts]
# a long backbone, so plain equal-angle bends it into a half circle
backbone = parts[0]
for p in parts[1:-2]:
    backbone = f"({backbone},{p}){rng.choice([95, 96, 98, 100])}:{rng.uniform(0.3, 0.6):.3f}"
tree = ph.trees.loads(f"({backbone},{parts[-2]},{parts[-1]});")

leaves = [leaf.name for leaf in tree.leaves]
marked = rng.sample(leaves, 20)
references = rng.sample(leaves, 40)

fig = (ph.trees.plot(tree, layout="unrooted", daylight="backbone",
                     style=ph.Style(width=820, height=820, branch_width=0.7))
       + ph.trees.clades(groups)
       + ph.trees.node_dots(marked, size=5, color="#E5533D", stroke="#333333", stroke_width=0.6)
       + ph.trees.support(95)
       + ph.trees.arrows({"Gamma": 12, ("tip_12", "tip_40"): 3})
       + ph.trees.inset(references, label="References")
       + ph.trees.scale_bar())
fig.save(str(pathlib.Path(__file__).with_name("clades.png")))
