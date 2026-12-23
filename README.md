# VJM-GP pilot

Python implementation of the requested multi-tree GP pilot. Install with
`python -m pip install -r requirements.txt` and run:

```powershell
python -m pytest tests\test_equivalence.py
python -m vjm_pilot.run_pilot --generations 10 --seeds 0 --datasets 547_no2
python -m vjm_pilot.run_pilot
```

For an interactive run, open `pilot.ipynb` in Jupyter or an IDE and execute
its cells in order. Select a kernel with the installed requirements. Its
parameter cell supports both the full pilot and a short smoke test, and the
results are displayed in the notebook as well as saved to CSV, Markdown and
LaTeX files.

The last command uses 200 individuals, 100 generations, five seeds and the
four requested PMLB datasets. PMLB requires network access on first download.
`--output` changes the results directory. The four result files are updated
after each completed dataset/seed triplet, replacing previous results; run
smoke tests in a separate directory if full results must be preserved. Each
pair of VJM-GP runs must produce identical predictions, objectives and tree
count or the run fails rather than reporting a misleading comparison.

## Protocol and limitations

This pilot follows the **user-specified label-based fixed-vicinal variant**,
not an exact reproduction of every detail of Zhang's thesis. In §4.3.4,
equation (4.19) uses the current individual's fitted predictions
`F(Phi(x_i))` and `F(Phi(x_j))` for manifold bounds. Here the bounds use
training labels and vicinal samples are synthesized once before evolution, as
requested. The thesis also describes 30 runs (§4.4.3); this pilot uses the
requested five. The thesis accepts the last candidate after 100 unsuccessful
attempts; `forced_acceptances` records these cases in the raw results.

Training features and targets are standardized using the training split only;
test predictions are inverse-transformed and clipped to the original training
target range. The kernel and optimization objectives use standardized targets.
The intercept is unpenalized and ridge alpha is fixed at `1e-6`, a numerical
choice allowed by the requested specification rather than a value established
by Table 4.1. Extra Trees uses 100 estimators, five shuffled folds and a
seeded random state. These implementation choices should be retained when
comparing methods.

Each offspring uses either subtree crossover or mutation (rates 0.9 and 0.1);
on mutation, subtree mutation is followed by independently sampled tree
addition and deletion where permitted. StandardGP uses lexicase selection,
generational replacement and one elite; VJM-GP uses lexicase selection,
NSGA-II survival and a nondominated archive. Archive entries with identical
objective pairs are deduplicated. A tree cache is local to one fit and stores
both fixed training and flattened vicinal outputs. It does not cache subtrees.
Both variants evaluate commutative operands in canonical order, ensuring cache
keys cannot change floating-point evaluation order.

The raw CSV includes objectives, timings and counters. `t_total` includes
fitting and test prediction but excludes data loading; `t_eval_X`,
`t_eval_Xvic`, and `t_ridge` record actual cache-miss computation and are
components rather than an exhaustive breakdown. Speedup is the paired
percentage reduction in `t_total` relative to uncached VJM-GP. Tables report
the mean and sample standard deviation over seeds; one seed has no estimable
standard deviation and is shown as `N/A`. A smoke run does not constitute a
full pilot or evidence of a stable speedup.
