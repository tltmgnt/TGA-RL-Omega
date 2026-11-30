# v2.6 — Neural optimization pretraining and transferable mathematical representations

Experimental candidate; v2.5 remains the incumbent.

## Run

From repository root, with Python 3.12 recommended and assertions enabled:

    python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
    python -m pip install -r experiments/v26/requirements.txt
    cd experiments/v26
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest -v test_v26
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python experiment.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python audit_v26.py

The program uses v25's bound, graph and feasibility primitives. It creates a fresh corpus and checkpoints in run/. The audit checks saved outcomes, not training-gradient or Q-update histories. The v25 reproduction path is unchanged.

## Method

A bipartite incidence network predicts nonnegative multipliers for constraint rows. Shared row and variable transformations and mean aggregation make the network equivariant to row and column permutations of a supplied incidence matrix in exact arithmetic. The upstream v25 greedy clique construction is label-dependent; this is not an end-to-end graph-isomorphism guarantee.

For a feasible residual binary assignment with constraints Ax <= 1, objective c and fixed contribution F, every nonnegative multiplier y gives the bound floor(F + sum(y) + sum(max(0,c-A^T y))). Predicted multipliers are quantized to integers at scale 10^6 and evaluated using exact integer arithmetic. The verifier checks that rows are valid conflict cliques. Arbitrary nonnegative prices give validity, not necessarily tightness.

Three 1,185-parameter models receive 240 Adam updates each: 120 imitation updates using LP root duals and 120 updates using a combined imitation and differentiable dual-bound objective. Tabular Q-learning selects whether to invoke a fresh LP, with a gap-improvement reward and a 0.002-per-call proxy penalty, not a calibrated wall-clock cost. Each seed receives 24 training episodes. Test and validation tasks do not update the models or Q-tables.

Final protocol: 24 training, 9 validation, 24 held-out instances; three seeds; eight processed search nodes per execution. Training sizes 16–24; test sizes 28–44, including ladder graphs outside the v26 training families. The initial larger run exceeded the execution limit; all final reported runs use the reduced protocol. Exact labeled-topology keys are split-disjoint; this is not a graph-isomorphism or broader contamination test. Prior IDs from v22–v25 are excluded.

## Local results (CPU, Python 3.13.5, torch 2.10.0+cpu, NumPy 2.3.5, SciPy 1.17.0)

| Method | Certified gap (%) | Mean LP calls | Median ms |
|---|---:|---:|---:|
| Cheap | 24.46 | 0 | 8.85 |
| Neural only | 24.46 | 0 | 11.85 |
| Neural RL | 22.59 | 0.93 | 13.28 |
| Root LP reuse | 16.16 | 1 | 12.05 |
| Adaptive cold | 16.12 | 3.96 | 14.76 |
| Neural adaptive | 16.12 | 3.96 | 17.02 |
| Fresh LP | 15.85 | 7.42 | 31.13 |

The neural witnesses do not tighten any of 72 root cheap bounds. Neural adaptive and adaptive cold give identical aggregate gap and LP calls. The RL candidate saves LP calls but loses certificate quality. Neither candidate satisfies the validation-only promotion criterion (non-worsening gap and objective, strictly fewer LP calls). No held-out execution certifies an optimum. No full MILP optimum references were calculated; the reported gaps are certified upper-bound-relative gaps, not regret. Timing is single-pass CPU measurement including setup and search but excluding audit and training. No cross-instance database lookup is used in this unseen-graph comparison.

The local audit passed six unit tests, 504 test replays, 81 validation replays, 7,265 exact dual-witness checks, 72 incidence-permutation checks and 36 exhaustive small-case bound comparisons (147,456 assignments). Numerical LP optimality itself is not relied upon for certificate validity.

## Limits and next steps

Synthetic reservation benchmark only; no foundation-model training, independent replication, native TECT execution, Lean checking, live MathOS/ManufacturingOS integration or incremental LP warm starts. Future work: constraint-aware dual refinement, strong classical dual coordinate descent baseline, calibrated actual cost, and validation-frozen promotion with broader held-out distributions. Do not replace classical optimization solely because a learned witness is valid.
