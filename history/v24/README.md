# TGA-RL Ω v2.4 — Adaptive mathematical bounds

Executable synthetic conflict-reservation optimization experiment; not a production scheduler. Builds on v2.3, retaining its mini-bucket and graph generator code in `minibucket.py` and `legacy.py`. Each vertex chooses reject (0) or one of three unit-duration slots; adjacent vertices cannot share a nonzero slot. Integer nonnegative values maximize total reservation value. All runs use deterministic feasible completion and best-bound branching. Simple bounds sum individual maxima; clique covers partition eligible vertices for each slot and sum the per-clique maxima, taking the minimum with the simple bound. Each clique is verified pairwise. Mini-bucket width three reuses the v2.3 max-sum relaxation. Its finite negative penalty is safely larger than all possible positive objectives at these problem sizes.

## LP certification

For each feasible free vertex/slot pair, use a binary variable. Constraints are at-most-one per vertex, same-slot edge conflicts, and clique inequalities. With fixed assignment value F, nonnegative dual multipliers y and all RHS equal to one, any y yields upper bound floor(F + sum(y) + sum(max(0,c-A^T y))). LP proposes multipliers; quantization to millionths and clipping to nonnegative are followed by exact integer residual arithmetic, so dual feasibility or optimality of the numerical proposal is not required. A failure of the LP solver falls back to zero multipliers. Bounds are capped by the parent bound and cheap bounds. Every feasible child is represented in the frontier unless pruned by a valid bound; interruption preserves the frontier upper bound. A certificate is exact only when feasible incumbent equals the frontier bound.

## Protocol and results

45 new instances, 12 train / 9 validation / 24 test, three graph families, train sizes 12/16/20 and test sizes 24/32/40. 16 processed nodes per run. Three Q-learning seeds (11,22,33), 12 episodes per seed, alpha .2, gamma .95, epsilon .3. Coarsened state uses density, depth, global relative gap proxy using the current node and cheap bound improvement. Actions: cheap, mini, LP, both. Reward is change in global certificate gap less .003 per mini call and .008 per LP call. These costs are chosen proxies, not measured compute. Q updates use the next decision's maximum Q even if that next node is already closed (forced action zero); this is a simplified controller, not an optimal masked MDP. Unseen states use zeros. Deterministic threshold calls LP if cheap gap exceeds .15 and depth is under four. The validation incumbent is the lowest mean certified gap, ties by method order (LP before both); promotion requires no worse mean gap and median runtime and one strict gain. LP selected; RL rejected. On test LP and both have identical final assignments and bounds, with 14.415% gap, versus 24.784% simple and 22.529% RL. None of the fixed-node test runs proves an optimum. Numerical MILP reference with .15 s nominal limit reports optimality on 20/24 test cases. It is not independently proof-certified or a matched-time competitor.

The timing comparison additionally imposes cooperative 10/30 ms targets, randomized order, one run per task/method, RL seed 11 only, still 16 nodes. Includes problem construction, solver decisions, bounds and final feasibility check, not independent audit. Soft limits can overrun. A first attempted larger command failed to execute due to transport; the final protocol was reduced before successful execution. An initial run unnecessarily computed clique covers for the simple baseline; this was corrected and all runs repeated. The final saved timings are from the corrected run. Small sample and single-pass local CPU timings; no statistical superiority, independent replication, new foundation-model pretraining, persistent strategy memory, Lean or native TECT execution. No repository writes or live manufacturing integration.

## Reproduce

Python with versions in requirements.txt (NumPy, SciPy, sklearn). From this directory:

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python adaptive.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python audit.py
python -m unittest -v test_adaptive
sha256sum -c SHA256SUMS
```

Audit reconstructs 297 fixed-budget and 336 timed frontiers, 36 training episodes and Q tables, verifies 669 feasible certificates, 2,026 rational dual witnesses, 282,639 clique checks, 1,969 mini-bucket replays and 144 brute-force bound checks. Timed runs are reconstructed from stored node histories, not wall-time replayed. Audit uses shared problem/completion and mini-bucket functions; independent-in-code integer arithmetic and exhaustive enumeration do not constitute independent scientific replication. `prior_ids.json` captures previous v2.2/v2.3 fingerprints and is used if the earlier directories are absent. Numerical solver labels are not formal certificates. `SHA256SUMS` attests packaged bytes, not provenance or correctness. Regeneration changes timings and therefore hashes.
