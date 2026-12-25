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


ORIGINAL_4 = ("547_no2", "294_satellite_image", "1028_SWD", "574_house_16H")
NONLINEAR_4 = ("197_cpu_act", "nikuradse_2", "201_pol",
               "first_principles_supernovae_zr")
DATASET_GROUPS = {"original_4": ORIGINAL_4, "nonlinear_4": NONLINEAR_4}
DATASETS = ORIGINAL_4 + NONLINEAR_4
SEEDS = (0, 1, 2, 3, 4)
