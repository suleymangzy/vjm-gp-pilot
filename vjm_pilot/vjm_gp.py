from dataclasses import dataclass
from time import perf_counter

import numpy as np

from .cache import TreeEvalCache
from .config import Config
from .objectives import jensen_gap, lexicase, nondominated_fronts, nsga2, ridge_loocv
from .tree import initial_population, vary
from .vicinal import synthesize


@dataclass
class Individual:
    trees: tuple
    fit: object
    o1: float
    o2: float


class StandardGP:
    def __init__(self, config=None, seed=0):
        self.config = config or Config()
        self.seed = seed
        self.use_cache = False

    def _evaluate(self, trees, y):
        columns = [self.cache.evaluate(tree) for tree in trees]
        phi = np.column_stack([column[0] for column in columns])
        start = perf_counter()
        fit = ridge_loocv(phi, y, self.config.ridge_alpha)
        self.t_ridge += perf_counter() - start
        if self.vicinal is None:
            o2 = 0.0
        else:
            phi_vic = np.column_stack([column[1] for column in columns])
            o2 = jensen_gap(fit, phi, phi_vic,
                            self.vicinal.partners, self.vicinal.lambdas)
        o1 = float(fit.errors.mean())
        if not np.isfinite(o1) or not np.isfinite(o2):
            raise FloatingPointError("Nonfinite GP objective")
        return Individual(trees, fit, o1, o2)

    def _archive(self, individuals):
        pool = self.archive + individuals
        unique = {}
        for individual in pool:
            unique.setdefault((individual.o1, individual.o2), individual)
        pool = list(unique.values())
        values = np.array([(ind.o1, ind.o2) for ind in pool])
        self.archive = [pool[i] for i in nondominated_fronts(values)[0]]

    def fit(self, X, y, *, cv_X=None, cv_y=None):
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        c = self.config
        if X.ndim != 2 or y.ndim != 1 or len(X) != len(y) or X.shape[1] == 0:
            raise ValueError("Expected X (n, features) and y (n,)")
        if c.pop_size < 2 or c.n_generations < 0 or c.K < 1:
            raise ValueError("Invalid population, generation, or K")
        if not np.isclose(c.crossover_rate + c.mutation_rate, 1.0):
            raise ValueError("Crossover and mutation rates must sum to one")
        if (cv_X is None) != (cv_y is None):
            raise ValueError("cv_X and cv_y must be provided together")
        start = perf_counter()
        rng = np.random.default_rng(self.seed)
        self.vicinal = self._make_vicinal(X, y, rng, cv_X, cv_y)
        Xvic = self.vicinal.X if self.vicinal is not None else None
        self.cache = TreeEvalCache(X, Xvic, self.use_cache)
        self.t_ridge = 0.0
        self.archive = []
        population = [self._evaluate(trees, y)
                      for trees in initial_population(rng, X.shape[1], c)]
        if self.vicinal is not None:
            self._archive(population)
        for _ in range(c.n_generations):
            errors = np.array([ind.fit.errors for ind in population])
            med = np.median(errors, axis=0)
            epsilon = np.median(np.abs(errors - med), axis=0)
            offspring = []
            offspring_size = c.pop_size if self.vicinal is not None else c.pop_size - c.elitism
            while len(offspring) < offspring_size:
                parent = population[lexicase(errors, rng, epsilon)]
                other = population[lexicase(errors, rng, epsilon)]
                trees = vary(parent.trees, other.trees, rng, X.shape[1], c)
                offspring.append(self._evaluate(trees, y))
            if self.vicinal is None:
                elite = sorted(population, key=lambda ind: ind.o1)[:c.elitism]
                population = elite + offspring
            else:
                pool = population + offspring
                self._archive(pool)
                indices = nsga2([(ind.o1, ind.o2) for ind in pool], c.pop_size)
                population = [pool[i] for i in indices]
        if self.vicinal is None:
            self.best = min(population, key=lambda ind: ind.o1)
            self.tau = None
        else:
            self.tau = self.vicinal.tau
            self.best = min(self.archive, key=lambda ind: ind.o1 + self.tau * ind.o2)
        self.t_total = perf_counter() - start
        return self

    def _make_vicinal(self, X, y, rng, cv_X, cv_y):
        return None

    def predict(self, X):
        phi = np.column_stack([tree.evaluate(np.asarray(X, dtype=float))
                               for tree in self.best.trees])
        return self.best.fit.predict(phi)


class VJMGP(StandardGP):
    def __init__(self, config=None, seed=0, use_cache=False):
        super().__init__(config, seed)
        self.use_cache = use_cache

    def _make_vicinal(self, X, y, rng, cv_X, cv_y):
        return synthesize(X, y, rng, self.seed, self.config.K, self.config.gamma,
                          cv_X=cv_X, cv_y=cv_y)
