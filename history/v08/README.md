# TGA-RL Ω v0.8 — Adaptive proof-search control

A reproducible CPU research pilot for multi-step reinforcement learning in bounded definite-Horn inference. This is not a general theorem prover, neural pretraining experiment, or production deployment.

## Run

Python 3.10+ and NumPy (used by the included v0.7 `cycle.py` support module). From this directory:

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_controller
python controller.py
python audit.py
```

`controller.py` regenerates and overwrites the run artifacts. Keep the delivered archive if preserving captured timing measurements. `audit.py` replays training, search decisions and aggregate calculations against saved traces, and separately checks certificates against original rules. Do not run with `python -O` (assertions are used for the local experimental checks).

## Protocol

480 synthetic tasks: 180 train, 60 validation, and 60 each standard, deep, cyclic, and random-shift test. Balanced entailment labels. Fresh random seed 81808; exact fingerprints unique and zero overlap with the supplied v0.7 dataset in the local comparison. This does not rule out isomorphic or template-related tasks. Three policy seeds (11, 22, 33), six epochs, 3,240 training episodes. The validation set is reported but not used to select or tune checkpoints. Each method receives identical tasks. Tests are not used in training. The capped methods use at most 96 rule firings (fixed32 and fixed64 have lower caps); exhaustive uses the number of atoms as a safe larger cap where required.

All policies share the query ancestor cone, SCC computation, incremental ready-rule index and terminal checks. The learned policy can choose distance or SCC ordering in chunks of 4 or 16 firings, FIFO in chunks of 16, or stop. It observes binned remaining cone size, budget left, ready-rule count, nearest structural distance and presence of nontrivial SCCs. Tabular Q-learning: alpha 0.20, undiscounted episodic objective, initial Q 0.12, epsilon decays from .35 to .15 over six epochs. This is a coarse observation abstraction and need not be Markov. The finite cap ensures termination.

Reward = terminal resolution indicator minus 0.008 per rule firing minus 0.015 per scheduling decision. No-decision immediately certified tasks receive 1. Every episode is certificate-checked; invalid output aborts the experiment. Costs are chosen illustrative weights, not calibrated prices. An early stop produces UNKNOWN, never a false negative certificate. Negative certificates set all atoms outside the dependency cone true, and are checked against every original rule.

Baselines: fixed 32/64/96 budgets, deterministic progressive chunks 8/16/32/40, SCC-aware structural scheduling, and exhaustive query-pruned distance search. All terminate as soon as resolved. Exhaustive is not a matched-cap competitor.

Latency includes SCC/ancestor preprocessing, search initialization and certificate construction, but excludes certificate verification, training, data generation and file I/O. Method order is shuffled per task and seed. Work proxy counts indexed rule visits, initial premise checks, ready-set inspections and pending-rule updates; it omits topology computation, state observation and Python overhead. Captured timings are descriptive single-machine samples, not independently replicated speedup claims. Audit recomputes their summaries but does not reproduce wall time.

## Results

Across 240 held-out tasks per seed, learned controller resolves standard 100%, deep 67.78%, cyclic 80%, random shift 100%. Fixed96 resolves 100%, 71.67%, 80%, 100% respectively. Learned mean utility .4905 versus fixed96 .5554. Learned mean firings 37.61 vs 38.63, scheduling decisions 5.21 vs .98, and recorded work proxy 822.49 vs 786.60. Learned policy explicitly stops 40 times out of 720 test episodes. The learned controller is not a demonstrated improvement; retain the fixed96 baseline for this objective and scope. Exhaustive query-pruned solver resolves all tasks, with a larger allowed cap.

No checkpoint promotion protocol was implemented; the validation figures are descriptive. Uncertainty is represented only by explicit abstention, not calibrated probabilities. No new neural training, persistent homology, cross-task lemma abstraction, live MathOS/TECT integration, external Lean kernel verification or independent replication is provided. GitHub repositories are unchanged.

## Files

- `controller.py`: multi-step controller and experiment.
- `cycle.py`: copied v0.7 task generators, graph topology and verifier (includes legacy bandit entrypoint; do not run it to reproduce v0.8).
- `audit.py`, `test_controller.py`: replay and tests.
- `run/`: datasets, learned Q tables, training logs, evaluation traces, results and audit.
- `SHA256SUMS`: local artifact integrity, not external attestation.
