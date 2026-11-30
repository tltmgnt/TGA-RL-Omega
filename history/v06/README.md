# TGA-RL Ω v0.6: hierarchical Horn reasoning

Offline synthetic research experiment. Python 3.10+ and PyTorch (executed with 2.10.0+cpu). No live provider or external service. Prior v0.5 policy source and three pretrained checkpoints are included. Run in this directory:

```
python hierarchy.py
python -m unittest -v
python audit.py
sha256sum -c SHA256SUMS
```

Run the integrity check before rerunning training; serialization may change bytes. The experiment reuses v0.5 forward neural policies and trains a new 145-parameter rule ranker on teacher proof membership, using 2,214 rule labels per seed. This is supervised task-specific learning, not RL or foundation-model pretraining in this release. Three seeds (11,22,33); deterministic symbolic baselines repeat across seeds. No test-driven parameter updates; the experiment is exploratory, not preregistered. Two additional backward-ranking conditions were added after examining an initial run.

## Dataset and algorithms
160 training and 300 evaluation systems; standard 4–5 modules, deep 8–10, cyclic 6–8. Training has 2–5 acyclic modules. Each module creates two conjunctive subgoals sharing a prerequisite, with distractors and alternative rules. Half are entailed, half not; exact content fingerprints are distinct, not proof of semantic independence or graph-isomorphism separation. Variable permutations and rule ordering vary; structural templates are shared.

Backward DFS recursively resolves conjunctions, cuts active recursion cycles and optionally reuses proven subgoals. Lemma memory is task-local and proof-backed; no cross-task theorem abstraction. Neural scores use syntactic features only; labels are generated from training closures. Structural ranking deprioritizes rules with a missing prerequisite that has no deriving rule. Hybrid allocates half of the 32-unit budget to backward search, then forward inference with preserved proven facts. Forward methods charge each firing, backward methods each attempted rule, including failed attempts; candidate enumeration, sorting, feature calculation and verification are uncharged. These are work proxies, not equal CPU budgets. Exhaustive uses up to n firings. A negative result requires a valid countermodel; failure to prove is not non-entailment.

## Results (mean overall resolution % across seeds)
| Method | Standard | Deep | Cyclic |
|---|---:|---:|---:|
| Fixed |87|35|52|
| Structural forward |100|35|75|
| v0.5 neural forward |100|35|74.67|
| Tree |0|0|0|
| Memo |50|10|25|
| Structural memo |50|50|26|
| Neural memo |50|50|3|
| Structural hybrid |91|0|11|
| Neural hybrid |95|0|15|
| Exhaustive |100|100|100|

Both ranked memo planners solve all positive deep tasks but none of the negative deep tasks. Neural ranking does not outperform structural ranking on deep tasks and performs substantially worse on cycles. Fixed hybrid budget wastes work on deep tasks. This is not a claim of general theorem-proving advantage; exhaustive forward closure solves every task with its larger budget.

## Evidence
`run/dataset.json`, `run/results.json`, `run/traces.json`, `run/audit.json`, trained and prior checkpoints, five Lean exports. Audit regenerates the dataset, calculates reference labels by synchronous closure, checks certificates with the prior separate checker, replays all search decisions from saved weights, and recomputes summaries. Same-author audit, not independent reproduction. Lean unavailable; exports not kernel checked. No GitHub modifications, MathOS or TECT integration. The next step is cycle-aware, adaptive proof/countermodel scheduling and testing on novel generators.
