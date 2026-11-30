# TGA-RL Ω v2.7 — Neural mathematical certificate refinement

Experimental phase XXVIII; v2.5 remains the incumbent.

## Reproduce

From repository root with Python 3.12 recommended and assertions enabled:

    python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
    python -m pip install -r experiments/v27/requirements.txt
    cd experiments/v27
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest -v test_v27
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python refine.py
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python audit_v27.py

The experiment imports v2.5/v2.6 primitives and creates new checkpoints, SQLite memory, datasets and traces under run/. Rerunning overwrites run outputs. CI regenerates the evidence rather than relying on saved results. Timing and numerical optimizer choices may vary.

## Design and certification

57 synthetic tasks: 18 training, 9 validation, 30 test (18 changed-objective variants of training topologies, 12 novel labeled topologies). Three seeds, eight processed nodes, 240 training updates per seed with v2.6's imitation and differentiable dual-objective loss. Models are frozen for validation/test. No new RL. The database stores training-root LP witnesses; memory misses fall back to zero. Fusion chooses the lowest initial dual objective among zero, predicted and stored prices. Zero and neural initializers use 4 or 16 sweeps, memory/fusion use 4. Root LP reuse and fresh LP provide classical baselines.

For nonnegative integer-scaled prices y the dual objective is F + sum(y) + sum(max(0,c-A^T y)). At row i, let q_j be the positive residual excluding row i. Project the old price into [second-largest q, largest q] (lower endpoint zero for singletons). The objective cannot increase in a serial coordinate update. Exact integer arithmetic constructs the floored bound; a valid witness is not by itself a proof of global optimality. The nonsmooth coordinate method may stall. No actual simplex basis warm-start is implemented.

Online timings include preprocessing, inference, retrieval and search with an already-open database, but exclude training, database creation, offline reference LPs and audit. The LP counts describe search only. Validation on novel topologies selects a reference by certified gap + 0.002*LP calls, then requires non-worsening gap/objective and strictly lower median runtime for promotion. Root LP reuse is the selected reference; all neural candidates fail.

## Local results

| Method | Certified gap (%) | Mean LP calls | Median ms |
|---|---:|---:|---:|
| Cheap | 19.38 | 0 | 4.94 |
| Zero4 | 16.06 | 0 | 5.65 |
| Zero16 | 16.06 | 0 | 7.34 |
| Neural4 | 19.35 | 0 | 7.14 |
| Neural16 | 19.35 | 0 | 9.11 |
| Memory4 | 15.56 | 0 | 5.84 |
| Fusion4 | 17.55 | 0 | 7.63 |
| Root LP | 11.81 | 1 | 7.82 |
| Fresh LP | 11.08 | 7.50 | 22.86 |

Memory improves the related-topology zero-LP baseline; neural initialization is worse than zero, and selecting the best initial witness before refinement can be counterproductive. Four and sixteen sweeps give identical aggregate gaps. Root LP and fresh LP each certify 9 of 90 test runs, not 9 independent instances. No full MILP reference optima were computed. Gaps are certified upper-bound-relative gaps, not objective regret.

The audit checks 810 test and 243 validation frontiers, 8,316 nodes, 8,307 dual witnesses, 468 root refinements, 7,488 monotone sweeps, 3,648 slow coordinate checks, 36 exhaustive bounds over 147,456 assignments. Six unit tests pass. 372 prior task IDs from v2.2–v2.6 excluded. Labeled topology separation does not prove graph-isomorphism separation. Saved witness and frontier verification is not independent scientific replication. No new RL, unrolled differentiable refinement, foundation-model training, LP basis warm starts, native TECT or live external repository integration. Single-pass timing, not matched-quality or hard wall-clock budgets. Training updates not replayed.

Next: block-coordinate or proximal refinement, budgeted post-refinement portfolio selection, and training initializers on post-refinement quality. Preserve classical and LP comparisons.
