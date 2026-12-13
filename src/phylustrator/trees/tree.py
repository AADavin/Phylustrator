"""The tree data model — :class:`Node` and :class:`Tree`.

Structure and traversal only: a tree knows its shape and its branch lengths, and nothing about how it
is laid out or drawn. Nodes keep an ordinary ``__dict__`` (no ``__slots__``), so a layout can annotate
them with coordinates without the tree type ever hearing about drawing.
"""

from __future__ import annotations

import math
from typing import Iterable, Iterator


class Node:
    """One vertex of a tree: a ``name``, the branch ``length`` up to its parent, and ordered
    ``children``. A leaf has no children; the root has no parent."""

    def __init__(self, name: str | None = None, length: float = 0.0) -> None:
        self.name = name
        self.length = float(length)
        self.parent: Node | None = None
        self.children: list[Node] = []

    @property
    def is_leaf(self) -> bool:
        return not self.children

    @property
    def is_root(self) -> bool:
        return self.parent is None

    @property
    def support(self) -> float | None:
        """The support of the branch above this node, as a tree program writes it: the internal
        node's name read as a number — ``100``, ``0.98``. A name of two values joined by ``/``, as
        IQ-TREE writes SH-aLRT and bootstrap together (``88.5/100``), gives the last. ``None`` for a
        leaf, whose name is its own, and for a name that is not a number."""
        if self.is_leaf or not self.name:
            return None
        try:
            value = float(self.name.rsplit("/", 1)[-1])
        except ValueError:
            return None
        return value if math.isfinite(value) else None

    def add_child(self, child: "Node") -> "Node":
        """Attach ``child`` below this node (setting its ``parent``) and return it."""
        child.parent = self
        self.children.append(child)
        return child

    def __repr__(self) -> str:
        shape = "leaf" if self.is_leaf else f"{len(self.children)} children"
        return f"Node({self.name!r}, length={self.length:g}, {shape})"


def lineage(tree: "Tree", name: str) -> list[str]:
    """The named nodes from the root down to ``name``, that node included.

    The path a reader follows through a tree — feed it to ``color_branches(width=…)`` to draw that
    lineage thicker, or to a colour map to paint it. An unnamed node on the way is left out: it
    cannot be addressed in a map keyed by name anyway."""
    node = tree.find(name)
    if node is None:
        raise ValueError(f"no node named {name!r} in this tree")
    names = []
    while node is not None:
        if node.name:
            names.append(node.name)
        node = node.parent
    return list(reversed(names))


class Tree:
    """A rooted tree, reached through its ``root`` node."""

    def __init__(self, root: Node) -> None:
        self.root = root

    def walk(self, order: str = "preorder") -> Iterator[Node]:
        """Iterate over every node. ``order`` is ``"preorder"`` (a node before its children) or
        ``"postorder"`` (children before their node)."""
        if order == "preorder":
            stack = [self.root]
            while stack:
                node = stack.pop()
                yield node
                stack.extend(reversed(node.children))
        elif order == "postorder":
            yield from self._postorder(self.root)
        else:
            raise ValueError(f"order must be 'preorder' or 'postorder', got {order!r}")

    def _postorder(self, node: Node) -> Iterator[Node]:
        for child in node.children:
            yield from self._postorder(child)
        yield node

    @property
    def leaves(self) -> list[Node]:
        """Every terminal node, in left-to-right order."""
        return [node for node in self.walk() if node.is_leaf]

    def find(self, name: str) -> Node | None:
        """The first node with this ``name``, or ``None`` if there is none."""
        return next((node for node in self.walk() if node.name == name), None)

    def depth(self, node: Node) -> float:
        """Root-to-node distance: the branch lengths summed from the root down to ``node``.

        The root's own ``length`` — its *stem*, the branch before the first split — is **excluded**, so
        the root sits at depth 0 and the tree starts at the left of a layout. The stem is still kept on
        ``root.length`` for anyone who wants to draw it; it just never shifts the rest of the tree.
        """
        distance = 0.0
        while node.parent is not None:
            distance += node.length
            node = node.parent
        return distance

    def prune(self, keep: Iterable[str]) -> "Tree":
        """Return an independent tree containing only the requested leaves.

        Args:
            keep: Names of leaves to retain. Duplicate names retain every matching leaf.

        Returns:
            A new tree in the original leaf order. Nodes left with one child collapse into
            that child, adding their branch lengths. Surviving nodes keep their names. If
            the root collapses, its length becomes part of the new root's stem, preserving
            origin-to-tip distances. The original tree is unchanged.

        Raises:
            ValueError: If ``keep`` is empty or contains a name that is not a leaf.
        """
        names = set(keep)
        if not names:
            raise ValueError("keep must contain at least one leaf name")
        missing = names - {leaf.name for leaf in self.leaves}
        if missing:
            raise ValueError(f"no leaf named {', '.join(repr(name) for name in sorted(missing))}")

        copied: dict[Node, Node] = {}
        # Reverse preorder visits every child before its parent without recursion.
        for node in reversed(list(self.walk())):
            if node.is_leaf:
                if node.name in names:
                    copied[node] = Node(node.name, node.length)
                continue
            children = [copied[child] for child in node.children if child in copied]
            if len(children) == 1:
                child = children[0]
                child.length += node.length
                copied[node] = child
            elif children:
                clone = Node(node.name, node.length)
                for child in children:
                    clone.add_child(child)
                copied[node] = clone
        return Tree(copied[self.root])

    def __repr__(self) -> str:
        return f"Tree(root={self.root!r}, {len(self.leaves)} leaves)"
