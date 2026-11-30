# TGA-RL Ω v0.7: cycle-aware Horn reasoning

Research prototype. Python 3.10+ and NumPy (experiment: NumPy 2.3.5). No network, credentials, external model or GitHub write. Run from this directory:

```
python -m pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 python cycle.py
OPENBLAS_NUM_THREADS=1 python audit.py
python -m unittest -v
sha256sum -c SHA256SUMS
```

The first two commands regenerate saved artifacts in `run/` (the last command checks the originally packaged bytes; regenerate the manifest if a different numerical environment changes serialization). Seeds: 11, 22, 33; dataset seed 70711. 240 training tasks, 100 each standard, deep, cyclic, random-shift; half entailed and half non-entailed. Task fingerprints ignore rule order and goal, but not atom renaming. Fresh generator seed, not a cross-release isomorphism audit. Synthetic diamond chains and random Horn systems are deliberately limited. Training and test share generator families. No independent benchmark or formal Lean check.

## Methods

All methods use a shared incremental ready-rule index. A firing adds one new atom; budgets are 32 and 64 firings, except exhaustive (`n`). Preprocessing, readiness maintenance, memory and certificate checks are not charged; do not equate firings to CPU cost. All arms compute topology for comparability of the code path. `full_fifo` chooses lowest rule index (not temporal insertion-order FIFO); `full_distance` ranks by relaxed graph distance to query; `cone_distance` restricts to ancestors; `scc_topological` prioritizes SCC condensation order; `scc_adaptive` prefers continuity with last SCC unless a query firing is ready, then uses distance. The adaptive rule is deterministic, not learned. SCCs use Kosaraju on premise-to-head arcs; conjunctions remain intact during actual inference. SCC membership alone never licenses inference.

The query cone C contains the goal and all graph ancestors. Every rule whose head is in C has all premises in C by construction. Thus restricting forward chaining to heads in C preserves derivability of the query. If restricted search saturates without the query, extend its known atoms with every atom outside C: all rules with outside heads are satisfied, and rules with inside heads are satisfied by restricted saturation. This is a checkable countermodel of the entire original theory. Budget exhaustion without proof or saturation gives UNKNOWN, never false. Independent-in-code certificate checks validate all premises and all rules of countermodels. The mathematical argument is not a Lean formalization.

## Learning

Disjoint linear UCB contextual bandit over five static scheduling arms; features include graph size, query cone fraction, known facts, SCC size, and distance. Each seed sees 240 tasks in shuffled order, chooses one arm with UCB plus 15% random exploration, observes only that arm's reward (verified resolution minus 0.15 times fired-rule fraction), and updates its linear estimator. Held-out inference is greedy using frozen coefficients; 64-firing results use the same 32-firing-trained weights. This is one-step RL, not neural pretraining or multi-step learned budget allocation. The adaptive SCC arm schedules dynamically within a task, but the learned scheduler selects an arm once per task. No online evaluation updates. No test-based checkpoint selection. Results are descriptive, no statistical superiority claim.

## Findings

At 32 firings, cone pruning, both SCC methods and the learned scheduler resolve 100/50/50/97 percent across standard/deep/cyclic/random-shift; full-distance resolves 100/0/0/93. At 64 firings, all cone/SCC/learned methods resolve all four distributions. The learned scheduler does not outperform simple cone pruning; SCC decomposition has no incremental resolution benefit on these tasks. The 32-firing limit also constrains some positive chains (three firings per diamond) regardless of ordering. No direct matched comparison to v0.6 (different datasets and work units). The exhaustive solver remains the exact reference.

`run/results.json`: 168 condition records. `run/traces.json`: 16,800 trajectories (deterministic baselines repeated over three seeds and two budgets). `run/training.json`: 720 training interactions. `run/weights.json`: frozen coefficients. `run/audit.json`: replay, cross-check SCCs by pairwise reachability, reference labels by alternate saturation, verify all certificates and reproduce aggregate results. Eight unit tests cover seeded and unseeded cycles, conjunctions, budgets, pruning and invalid certificates. Same-author code audit, not independent scientific replication. Recursive SCC traversal is suited only to these small inputs, not large-scale production.

Next: adaptive budget escalation with a hard total resource cap; compare against exact query-cone worklists and measure wall time, rule inspections and peak memory. Integrate pinned MathOS/ResearchOS adapters only after independent benchmark evidence. Lean, persistent homology and live TECT integration remain open.
