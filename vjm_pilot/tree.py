from dataclasses import dataclass

import numpy as np

from .primitives import ARITY, COMMUTATIVE, apply, safe


@dataclass(frozen=True)
class Node:
    op: str
    children: tuple = ()
    value: object = None

    def canonical_key(self):
        if self.op == "x":
            return f"x{self.value}"
        if self.op == "const":
            return f"c{float(self.value).hex()}"
        children = [c.canonical_key() for c in self.children]
        if self.op in COMMUTATIVE:
            children.sort()
        return f"{self.op}({','.join(children)})"

    def evaluate(self, X):
        if self.op == "x":
            return safe(X[:, self.value])
        if self.op == "const":
            return np.full(X.shape[0], self.value, dtype=float)
        children = self.children
        if self.op in COMMUTATIVE:
            children = tuple(sorted(children, key=lambda node: node.canonical_key()))
        return apply(self.op, [child.evaluate(X) for child in children])

    def depth(self):
        return 0 if not self.children else 1 + max(c.depth() for c in self.children)

    def paths(self):
        paths = [()]
        for i, child in enumerate(self.children):
            paths.extend((i,) + path for path in child.paths())
        return paths

    def at(self, path):
        node = self
        for i in path:
            node = node.children[i]
        return node

    def replace(self, path, replacement):
        if not path:
            return replacement
        children = list(self.children)
        children[path[0]] = children[path[0]].replace(path[1:], replacement)
        return Node(self.op, tuple(children), self.value)


def random_tree(rng, n_features, depth, full):
    if depth == 0 or (not full and rng.random() < 0.5):
        if rng.random() < 0.5:
            return Node("x", value=int(rng.integers(n_features)))
        return Node("const", value=float(rng.uniform(-1, 1)))
    op = rng.choice(tuple(ARITY))
    return Node(op, tuple(random_tree(rng, n_features, depth - 1, full)
                          for _ in range(ARITY[op])))


def initial_population(rng, n_features, config):
    lo, hi = config.init_depth
    return [tuple(random_tree(rng, n_features, lo + (i // 2) % (hi - lo + 1),
                              bool(i % 2))
                  for _ in range(config.init_n_trees))
            for i in range(config.pop_size)]


def vary(parent, other, rng, n_features, config):
    trees = list(parent)
    if rng.random() < config.crossover_rate:
        i = int(rng.integers(len(trees)))
        donor = other[int(rng.integers(len(other)))]
        paths, donor_paths = trees[i].paths(), donor.paths()
        path = paths[int(rng.integers(len(paths)))]
        replacement = donor.at(donor_paths[int(rng.integers(len(donor_paths)))])
        candidate = trees[i].replace(path, replacement)
        if candidate.depth() <= config.max_depth:
            trees[i] = candidate
    else:
        i = int(rng.integers(len(trees)))
        paths = trees[i].paths()
        path = paths[int(rng.integers(len(paths)))]
        depth = int(rng.integers(config.init_depth[0], config.init_depth[1] + 1))
        candidate = trees[i].replace(path, random_tree(rng, n_features, depth, False))
        if candidate.depth() <= config.max_depth:
            trees[i] = candidate
        if len(trees) < config.max_n_trees and rng.random() < config.tree_add_rate:
            trees.append(random_tree(rng, n_features, depth, False))
        if len(trees) > 1 and rng.random() < config.tree_del_rate:
            del trees[int(rng.integers(len(trees)))]
    return tuple(trees)
