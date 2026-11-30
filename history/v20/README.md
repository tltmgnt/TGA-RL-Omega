# TGA-RL Ω v2.0 — certified two-resource precedence optimization

Local research prototype following v1.9. Maximize integer value of a prerequisite-closed subset under two independent capacity constraints. This models abstract project selection, not a timed manufacturing schedule. No repository writes or live production integration.

## Reproduce

Python 3.13; install requirements in a virtual environment. Run with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1:

- `python optimize.py` generates 78 distinct synthetic instances, solves reference MILPs, trains three logistic policies and three policy-gradient schedulers, runs 432 evaluation trials and computes the validation gate.
- `python audit.py` reconstructs the deterministic branch-and-bound search using saved LP witnesses; checks exact integer dual bounds, primal feasibility tolerances, reference labels and all aggregates; checks 240 subproblems of 12 eight-variable problems by exhaustive enumeration. The released audit additionally refits and replays training via `training_replay.py`.
- `python training_replay.py` (after audit) reproduces the models and training records.
- `python timing.py` separately measures nominal 5/20 ms wall-clock budgets, randomized method order, seed 11. These are cooperative limits, not hard deadlines; LP calls and external MILP solver may overrun. Timing includes task construction, excludes loading and verification. Single pass, machine dependent.
- `python -m unittest -v` runs six tests.
- `python tect_adapter.py` generates native-format scenario; `python tect_adapter.py --core /trusted/ResearchOs/tect_runtime/core.py` optionally runs the pinned external canonical source. No native execution was performed here. Pins taken from previous ResearchOs contract inspection. No fake independence, attacks or external assurance.
- `sha256sum -c SHA256SUMS` validates the released files (before rerunning scripts).

## Protocol and results

The initial larger run timed out after one seed. Before completing the rerun, reduced training/validation/test sizes to 30/12/36, budget to 16 nodes, RL to 12 episodes per seed at 8 nodes. Thus this is an exploratory reduced experiment, not an untouched preregistered study. Classical arms evaluated once per map; learned arms 3 seeds. Train sizes 18/22, validation sizes 26/28, test sizes 32/40/48. Family correlated is held out. The validation rule compares RL against LP fractional branching by regret, certified gap, certificate rate and median recorded latency for both validation families, with strict regret or certificate-rate improvement. This gate rejects RL. The test results are not used in gate calculation (but all evaluation is performed before final calculation). Timing comparisons are separate, and timings in the gate are single-pass observations, not hard performance guarantees.

## Bound derivation

Let A x <= b include both capacities and all precedence inequalities, x binary, some coordinates fixed by a branch. For any nonnegative rational multiplier y, c*x <= y*b + (c - A^T*y)*x. Maximize this last affine expression coordinatewise over the box with fixed variables: fixed-one residuals are included; fixed-zero excluded; undecided contribute max(0,residual). The integer objective permits flooring the resulting rational upper bound. HiGHS LP marginals propose nonnegative multipliers on a grid with denominator 10000. Exact integer checks ensure the certificate does not rely on floating-point dual optimality. Vectorized arithmetic uses bounded integer magnitudes; audit recomputes with unbounded Python integers. Take the minimum with two single-resource fractional knapsack bounds. Branch inclusion propagates prerequisites, exclusion propagates descendants. The frontier covers all not-pruned assignments. An incumbent is always feasible; empty frontier or frontier upper bound <= incumbent establishes optimum. All 432 evaluation bounds enclose the independently re-solved MILP reference. Audit uses saved LP primal vectors for order selection; these need not be optimal for certificate correctness. No proof of independent solver correctness or formal kernel verification is claimed. Objective regret is (OPT-L)/OPT, certified gap is (U-L)/U. The MILP reference uses numerical solver status and zero reported MIP gap, not a formal proof artifact.

## Integration boundary

The native TECT handoff is an offline scenario and pin-checked runner, not tested live integration. MathOS and ManufacturingOS adapters, time-indexed scheduling, native TECT execution, Lean verification and actual language-model pretraining remain future work. Learned branch ordering is logistic regression and policy gradient over three choices, not a foundation model. Synthetic data, 36 held-out problems, 3 seeds, 36 RL episodes, local timing only; no superiority or external validation claim.
