"""Layers — the composable decorations added to a figure with ``+``.

Each layer is a callable ``(canvas, tree, layout, style) -> None``. Import them from here:

    from phylustrator.layers import color_branches, tip_labels, colorbar, time_axis
"""

from .bars import tip_bars
from .clades import highlight_clade
from .coloring import color_branches, color_history, color_lanes
from .dots import node_dots
from .events import branch_events
from .groups import clades
from .guides import colorbar, legend, note, scale_bar, time_axis, time_marker, title
from .halves import node_halves
from .insets import inset
from .intervals import node_intervals
from .labels import node_labels, tip_labels
from .lineage import highlight_lineage
from .markers import branch_markers
from .pointers import arrows
from .spindles import branch_spindles
from .support_values import support
from .tracks import ring, rubberband, tip_track
from .tube import gene_path, tube

__all__ = [
    "color_branches",
    "color_history",
    "color_lanes",
    "tip_labels",
    "node_labels",
    "tip_track",
    "tip_bars",
    "clades",
    "support",
    "arrows",
    "inset",
    "ring",
    "rubberband",
    "branch_events",
    "branch_markers",
    "branch_spindles",
    "node_halves",
    "node_dots",
    "colorbar",
    "legend",
    "note",
    "time_axis",
    "time_marker",
    "scale_bar",
    "title",
    "highlight_clade",
    "highlight_lineage",
    "node_intervals",
    "tube",
    "gene_path",
]
