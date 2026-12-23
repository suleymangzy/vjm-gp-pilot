from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    pop_size: int = 200
    n_generations: int = 100
    crossover_rate: float = 0.9
    mutation_rate: float = 0.1
    tree_add_rate: float = 0.5
    tree_del_rate: float = 0.5
    init_depth: tuple = (0, 3)
    max_depth: int = 10
    init_n_trees: int = 1
    max_n_trees: int = 10
    K: int = 10
    elitism: int = 1
    gamma: float = 0.5
    ridge_alpha: float = 1e-6


DATASETS = ("547_no2", "294_satellite_image", "1028_SWD", "574_house_16H")
SEEDS = (0, 1, 2, 3, 4)
