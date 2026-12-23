"""Circular map of a bacterial genome

The circular map shows each gene at its nucleotide position in one bacterial genome, using
coordinates from a GFF file. Gene colour indicates the strand.
"""
import phylustrator as ph

genomes = ph.genomes.read_gff("genomes.gff", name_attr="family")

fig = (ph.genomes.plot(genomes["strain_A"], layout="circular", coordinates="nucleotide",
                       style=ph.Style(width=600, height=600, ring_gene_frac=0.12))
       + ph.genomes.genes(by="strand", palette={"1": "#4C78A8", "-1": "#F58518"})
       + ph.genomes.position_axis())
fig.save("circular.png")
