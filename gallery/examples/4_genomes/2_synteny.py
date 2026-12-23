"""Synteny across three genomes

Each of the three rows shows one genome, with ribbons linking genes of the same family in adjacent
rows. Crossed ribbons indicate inversions.
"""
import phylustrator as ph

genomes = ph.genomes.read_gff("genomes.gff", name_attr="family")

fig = (ph.genomes.stack([genomes[name] for name in ("strain_A", "strain_B", "strain_C")],
                         style=ph.Style(width=900, height=380))
       + ph.genomes.synteny()
       + ph.genomes.genes(by="family"))
fig.save("synteny.png")
