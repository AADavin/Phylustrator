"""DNA alignment beside the tree

Each row of the DNA alignment lines up with one of the 16 tips in the tree.
"""
import phylustrator as ph

tree = ph.trees.read("small.nwk")
lines = open("alignment.fasta").read().split()
seqs = dict(zip([name[1:] for name in lines[::2]], lines[1::2]))
aln = ph.genomes.Alignment(rows=list(seqs), seqs=seqs)

fig = ph.beside(ph.trees.plot(tree) + ph.trees.tip_labels(), ph.genomes.alignment(aln),
                width=1000, tree_fraction=0.3)
fig.save("alignment.png")
