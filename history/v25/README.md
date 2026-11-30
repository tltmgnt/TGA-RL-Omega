# TGA-RL Ω v2.5 — persistent optimization intelligence

A local, synthetic fixed-window reservation experiment. Each vertex selects reject (0) or one of three reservation slots. Conflicting adjacent vertices cannot select the same nonzero slot. The objective maximizes nonnegative integer values. This is not conventional manufacturing job-shop scheduling.

## Reproduction

Python with the versions in requirements.txt. Run in this directory:

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python memory.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python audit.py
python -m unittest -v test_memory
```

`memory.py` overwrites generated outputs and recreates the SQLite database. Timings vary. `run/prior_ids.json` contains the earlier v2.2–v2.4 exact task identifiers. Replay checks ignore timing fields. The included hash manifest describes the distributed snapshot, not fresh rerun outputs.

## Design

12 source graphs (four each of blocks, dense and grid), 12 related validation instances, 24 related test instances and 24 novel-topology test instances, totaling 72 unique objective/constraint fingerprints. Related instances perturb integer objective coefficients by up to five and retain the labeled graph. Novel instances have distinct labeled graph fingerprints, with two perturbations per graph. They are not necessarily distinct up to isomorphism. Graph sizes 24, 32, 40. Source witnesses are frozen in SQLite before validation/test. No online updates to the cross-instance database. All methods process at most 16 branch-and-bound nodes. Same branching and feasible completion routines, common cheap bounds. Exact graph topology keys use SHA-256 of size and labeled edges. Root LP row keys are topology-only, with same-job and same-slot conflict rows and greedy clique rows. The first development run exposed an objective-dependent clique row schema mismatch; fixed before collecting reported results. 

Six arms: cheap (simple and clique bounds); transfer (stored source dual only, falls back to cheap on miss); root (fresh LP once at root then inherited witness); fresh (fresh LP at every eligible node, retaining better inherited witness where applicable); adaptive (source and parent witness reuse, fresh LP only when remaining relative gap exceeds a threshold); adaptive_cold (same adaptive rule without persistent source memory). Select threshold from .02,.06,.12,.20 on related validation examples by mean certified gap + .002 times mean LP calls. Selected .12. This is validation-tuned threshold selection, not reinforcement learning or calibrated wall-clock optimization. No promotion gate or external assurance claim.

## Certification

For each node, remove options forbidden by fixed assignments and add fixed objective F. Every remaining row is a pairwise mutually exclusive set of options; its sum is at most one. Empty rows may be dropped. For any integer nonnegative price vector y representing rational multipliers y/S, S=1,000,000, the upper bound is F + floor((sum of active y + sum max(0,S*c_i - sum active prices incident to i))/S). This holds for any such prices, not only optimal LP duals. Source prices can therefore be re-evaluated under changed objectives and restricted subproblems; the old objective bound is never blindly reused. Feasible assignments give lower bounds. Search records allow reconstruction of the unresolved frontier, preserving its maximum upper bound on exit. Equality of lower and upper certifies optimality in this model. No full MILP optimum reference was run for the larger instances. Reported gaps are certified upper-bound-relative gaps, not observed regret against known optima.

SQLite stores source task ID, canonical row keys, multipliers, original upper bound, and payload digest. Corrupted bytes raise ValueError; deletion triggers cache miss. Digests do not authenticate origin or defend against an attacker able to rewrite payload and digest. The experiment uses trusted local Python and finite integer arithmetic; not formally kernel verified.

## Findings

All test means: cheap gap 23.3207%, transfer 22.9450%, root 16.1912%, fresh 14.2700%, adaptive and adaptive_cold 14.6073%. Mean LP calls: 0, 0, 1, 15.0208, 9.4583, 9.4583. Fresh certified 4/48, root and each adaptive 2/48, cheap/transfer 0/48. Persistent memory adds no improvement to the adaptive controller on this experiment. Within-instance root reuse gives substantial reduction in LP calls with weaker certificates. Single-pass CPU measurements include task preprocessing and SQLite lookup, but exclude offline memory creation, separate auditing, and model loading. No matched wall-clock trial. Training/validation workload shares graph templates by design; not independent graph generalization. Only exact labeled topology reuse, no isomorphism or learned abstraction. No incremental simplex warm starts, neural pretraining, new RL, native TECT/Lean execution, independent replication or live repository edits. The legacy files are copied from v2.4 and imported as shared utilities; their original experiment entry points are not part of this run.

## Evidence

`run/results.json` aggregate metrics; `run/traces.json` test node records and assignments; `run/tuning.json` validation traces; `run/tasks.json` corpus; `run/memory.sqlite` source certificates; `run/audit.json` replay counts; `run/tests.txt` unit test output. 288 deterministic test replays, 48 validation frontier reconstructions, 5,298 processed nodes, 7,466 independent-in-code dual witness checks, 147,456 exhaustive assignment iterations over 36 small-instance subproblem comparisons. Six unit tests passed. Audit uses same authorship and some shared utilities, not independent scientific review.
