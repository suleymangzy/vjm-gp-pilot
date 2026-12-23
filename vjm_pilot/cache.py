from time import perf_counter


class TreeEvalCache:
    """Cache for exactly one fixed pair of training and vicinal datasets."""

    def __init__(self, X, Xvic, enabled=True):
        self.X = X
        self.Xvic = Xvic
        self.enabled = enabled
        self.values = {}
        self.total_tree_evals = 0
        self.cache_hits = 0
        self.cache_misses = 0
        self.t_eval_X = 0.0
        self.t_eval_Xvic = 0.0

    def evaluate(self, tree):
        self.total_tree_evals += 1
        key = tree.canonical_key() if self.enabled else None
        if self.enabled and key in self.values:
            self.cache_hits += 1
            return self.values[key]
        self.cache_misses += 1
        start = perf_counter()
        train = tree.evaluate(self.X)
        self.t_eval_X += perf_counter() - start
        start = perf_counter()
        vic = tree.evaluate(self.Xvic) if self.Xvic is not None else None
        self.t_eval_Xvic += perf_counter() - start
        result = (train, vic)
        if self.enabled:
            for value in result:
                if value is not None:
                    value.flags.writeable = False
            self.values[key] = result
        return result

    @property
    def hit_rate_pct(self):
        return 100.0 * self.cache_hits / self.total_tree_evals if self.total_tree_evals else 0.0

    @property
    def unique_trees(self):
        return len(self.values)
