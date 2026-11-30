# TGA-RL Ω v0.4 — Conservative corrective learning

Research prototype on fully observed synthetic 7×7 grid tasks. This release extends the supplied v0.3 graph neural network and its three pretrained checkpoints. It compares **supervised** corrective training, not a new RL optimizer or language-model pretraining.

## Reproduce

Python 3 with PyTorch and NumPy (actual versions recorded in `run/results.json`). CPU only. From this directory:

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_conservative
python conservative.py --output reproduction
python audit.py reproduction
sha256sum -c manifest.sha256
```

The output directory must be new. The original v0.3 `experiment.py` and `graph_env.py` are retained as dependency modules; the v0.4 entrypoint is `conservative.py`. The original v0.3 standalone CLI expects its own input files, which are not needed for v0.4. Initial checkpoints are included; their training is not reproduced by this package. Only load trusted checkpoint files.

## Experimental design

Three seeds (11, 22, 33), 240 correction-training maps, 120 validation maps, and 200 held-out test maps. Each split is divided equally between obstacle probabilities 0.18 and 0.32. Maps are unique by obstacle-mask digest and excluded if present in the recorded 900-map inventory from v0.1–v0.3. All tasks are solvable with shortest paths of length 4–25. Higher obstacle density is a difficulty proxy, not a guarantee that any specific map is harder. The harder test stratum is sampled from the same generator settings as harder training and validation, not strictly out-of-distribution.

All policies use legal-action masking and greedy choices, with a 50-step horizon, without search or trajectory memory at evaluation. All three corrective arms start from the same pretrained weights for each seed, use three rounds, 48 selected maps per round, 8 label requests per map (with replacement when necessary), 12 AdamW updates per round, batch size 48, learning rate 0.0007. Each arm/seed therefore has 1,152 label requests and 36 updates; total 10,368 requests and 324 updates. Requests can repeat states; full shortest-path labels are computed in the bank, so request count is not actual oracle compute. All arms evaluate their current policy on the training bank at every round; transition and wall-clock compute budgets are not matched.

- Baseline: frozen v0.3 pretrained policy.
- Uniform: random reachable nonterminal states on evenly sampled maps.
- DAgger-style: aggregate shortest-path action labels for learner-visited states on evenly sampled maps.
- Adaptive: DAgger-style, with 3× sampling weight for maps the current policy fails and an increasing hard-map quota (12, 24, 36 of 48). The quota is fixed, only failure weighting is adaptive.
- Promoted: same adaptive candidates, selected on validation only. Start from baseline; require nondecreasing success and SPL on BOTH validation strata and strict improvement on at least one of the four measures (tolerance 1e-10). A rejection retains the deployed incumbent. The experimental training branch continues from its latest candidate, not the promoted checkpoint. No extra training is performed for the promoted arm.

SPL = mean of success × shortest path length / actual successful path length, with failed tasks contributing zero. This is distinct from mean efficiency among successes. Validation selection is descriptive, not a statistical noninferiority test. The final test is not used for promotion.

## Results (mean of three seeds)

| Arm | Standard success | Higher density success | Standard SPL | Higher density SPL |
|---|---:|---:|---:|---:|
| Baseline | 94.00% | 84.00% | 93.75% | 83.94% |
| Uniform | 92.33% | 83.67% | 92.10% | 83.67% |
| DAgger-style | 92.33% | 84.33% | 91.70% | 84.19% |
| Adaptive | 92.33% | 81.33% | 91.56% | 80.88% |
| Promoted | 93.67% | 83.67% | 92.97% | 83.51% |

2 of 9 candidate promotions accepted. Seed 11 selected adaptive round 2; seed 22 selected adaptive round 3; seed 33 retained baseline. Validation gate mitigated average test degradation relative to ungated adaptive training but did not surpass baseline. No superiority or formal safety claims. Test tasks shared across seeds; runs are not independent task samples. No power analysis or hypothesis test.

## Evidence and scope

`run/results.json` includes per-seed metrics, training counts and all gate inputs. `run/traces.jsonl` contains 4,800 validation/test traces. `audit.py` checks dataset mask uniqueness, prior map exclusion, path replay, independently coded BFS distances, aggregate per-run success/SPL, checkpoint inference replay for every final trace, candidate validation metrics, decisions and selected checkpoint equality. Five unit tests passed. The audit is local same-author software checking, not independent research replication. No live ResearchOS/TECT integration, persistent homology, hierarchical RL, larger grids, true training rollback, cross-domain generalization or GitHub modifications. This gate is a prototype inspired by ResearchOS and must not be described as canonical TECT acceptance.

Next: test a bounded search-and-repair policy against exact BFS and matched-budget baselines, then build a MathOS formal-proof task adapter with independently verified Lean outcomes. Use fresh validation and test splits and pre-registered promotion rules.
