# TGA-RL Ω v2.3: approximate topological decomposition

Local, executable research prototype. Extends v2.2's synthetic fixed-window reservations; each job has four options (reject or three unit-duration slots). Every graph edge is a distinct shared resource, and the endpoints cannot book that resource in the same slot. Maximize nonnegative integer value. This is not a general job-shop scheduler.

## Reproduce

Python 3 with `requirements.txt`; run from this directory:

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python experiment.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python audit.py
python -m unittest -v
sha256sum -c SHA256SUMS
```

The checksum manifest describes the distributed snapshot, not a rerun; timings and numerical MILP statuses can change. Save the original before rerunning. `run/prior_ids.json` is the v2.2 exact fingerprint inventory (114 IDs). `legacy.py` is the v2.2 helper module. Main experiment creates 84 fresh instances: 24 train, 12 validation, 48 test, four families (dense, grid, connected blocks, bipartite). Train/validation sizes 12/16/20; test sizes 24/32/40. Exact fingerprints exclude overlaps with v2.2 only, not graph isomorphism or all earlier releases. Fixed seeds, one learned decision tree, no additional RL or LM pretraining.

## Method and guarantee

For a feasible partial assignment, condition original unary value and pairwise conflict factors. A conflict is penalized by -1,000,000; this is larger in magnitude than the total possible value in the supplied instances. Every feasible extension receives its true objective. Partition factors containing the next variable (global min-fill order, filtered by fixed vertices) greedily into groups with at most w distinct variables. Replace each group by its maximum over the eliminated variable. Since max(sum f) <= sum(max f), this is an upper bound, by induction over eliminations. Integer arithmetic is exact within the bounded instance sizes. Also intersect with the independent per-variable upper bound. Penalty relaxation does not require claiming every relaxed assignment is feasible. Without group splitting the result is exact. Feasible completions use greedy assignment plus two coordinate sweeps.

Best-first branch-and-bound chooses the highest-degree remaining variable (then value and index). Branches include all feasible values given fixed neighbors. Parent bound also bounds children. The remaining frontier's largest upper bound, or incumbent when larger, certifies the global interval. On an incomplete expansion due to the table cap, restore the parent to the frontier, retaining any improved feasible incumbent. Record completed bounds and table digests; replay recomputes the full deterministic search including aborted work. The cap counts intermediate input-table entries, not total memory, preprocessing, or all arithmetic. A maximum of 25 completed bound evaluations includes root; partial aborted evaluations can consume table work without completing a bound. Root cap fits every supplied case. Zero-width means independent upper bounds; widths 2,3,4,5 count the eliminated variable too. No monotonic tightening across widths is assumed, because greedy partitionings are not necessarily nested.

## Adaptive selection and acceptance

Train depth-two decision tree on graph features and best per-instance width among 2–5 using utility = (U-L)/max(1,U) + 0.02*cells/250000. Select fixed incumbent width on validation by minimizing the same utility. Promote learned selector only if validation mean certified gap and cell count are no worse and utility strictly improves. The chosen incumbent is width 5, and promotion is rejected (validation gap 2.985% vs 1.664%). Test routing is offline selection from fixed-width runs; router inference is not included in timings. This is instance-level budget selection, not adaptive per-node RL. Gate and hyperparameters are design choices; not externally preregistered.

## Results and limits

On 48 test problems, simple bounds leave 22.107% mean certified gap; width 4 leaves 13.204%, width 5 leaves 14.094%, learned leaves 13.394%. Relative gap reduction for width 4 is 40.27%. The gap is a bound on regret, not observed regret to a known optimum. Width 4 is a retrospective best test method, not the validation-selected policy. Width 5 proves optimality on 3/48; width 4 on 1/48. For dense instances, even the best observed width (2) leaves 33.72%. All search outcomes have feasible assignments. Numeric MILP reported optimality on 39/48 test cases at a nominal 150 ms solver limit; it is a separate reference, not a matched-budget competitor or formally checked optimality proof. Search times exclude graph/order preprocessing; MILP times include its own preparation. No parallel, live ManufacturingOS/MathOS/TECT integration or external kernel verification. No repository modifications. One training run, small synthetic dataset; no statistical claim of superiority.

## Audit

`audit.py` reconstructs the dataset, checks prior fingerprints, replays 420 searches and 420 root bounds, checks 8,948 recorded completed bound evaluations, validates 504 feasible assignments and 68 exact bounded-search certificates across all splits, and compares 375 intervals with numerical solver-optimal references. Separately enumerates 192,000 assignments across 48 conditional small problems; 288 bound checks including 48 full-width exact checks. It refits the router and reproduces 84 predictions, 42 grouped summary records, and promotion. All six unit tests pass. Replay is independent in code only in the enumeration checks; the main replay uses the same algorithm, not a separately authored proof checker. A tuple-to-list normalization issue in the first audit was fixed; rerun passed. MILP solver status is not independently re-solved during audit. Timing is not reproduced. `run/traces.json` includes numeric MILP outputs, assignments, and table-digest records.

## Next

Investigate cost-aware, per-node escalation, LP and clique-cover bounds, and a stronger certified anytime baseline for dense instances, with matched end-to-end time. Prioritize canonical TECT execution and external replication before claiming integration.
