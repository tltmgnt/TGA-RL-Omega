# TGA-RL Ω v0.3 — graph-native learning

CPU-only synthetic 7×7 graph-navigation experiment. This is a research pilot, not a foundation model, deployment approval, or evidence of superiority over exact algorithms. No GitHub writes were made.

## Run and verify

Requires Python 3.10+ and the dependencies in requirements.txt (recorded run uses PyTorch 2.10.0+cpu and NumPy; exact versions in run/results.json).

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python experiment.py --output new-run
python audit.py new-run
sha256sum -c manifest.sha256
```

The output directory must not already exist. Retained checkpoint files are PyTorch state dictionaries; load with weights_only=True and only from trusted sources. Exact training determinism is scoped to the tested numerical environment. The audit uses separately implemented transition and shortest-distance checks, not independent authorship or replication.

## Method

180 maps reused from v0.2 training; 60 new validation maps, 100 new standard test maps (obstacle probability .18), 100 new denser maps (.32). All obstacle layouts are unique within v0.3 and the fresh maps exclude both earlier releases. Tasks are conditioned on reachable start/goal pairs and shortest distances 4–25. The graph network receives free/blocked, goal and goal-relative coordinates at each cell; six rounds of directional masked neighbor message passing share weights. Supervised graph pretraining uses all reachable non-goal states and shortest-path action distributions plus distance regression (not language-model pretraining). No shortest-path distances enter test policy inputs; training uses an exact graph-distance teacher. 160 gradient steps with 12 maps per step, 3 seeds. RL arms start from the same per-seed pretrained weights, use 25 updates × 16 maps × 16 transitions = 6,400 transitions per arm, masking invalid actions. Each rollout starts at task starts and bootstraps unfinished fragments. Shaping uses potential -0.06 times true graph distance during training, gamma .97. Retention adds 2× KL from the frozen pretrained policy to the current policy over reachable training-map states. All trained checkpoints saved.

At evaluation, compare greedy untrained and pretrained masked policies, unmasked pretrained policy, visited-state preference (choose a legal unvisited neighbor if one exists, not full backtracking), and learned-distance versus Manhattan bounded best-first search. Each search has 16 node expansions and shares the same pretrained memory-policy fallback. Full zero-heuristic graph search is the exact baseline. The learned heuristic is not guaranteed admissible. Counts are expansions, not equal wall-clock/compute budgets. All evaluation policies have a 50-action horizon. No evaluation labels used in training; no hyperparameter selection based on held-out results in this run.

## Observations (mean success across 3 seeds)

| Condition | Standard | Denser |
|---|---:|---:|
| Random masked | 6.33% | 6.00% |
| Pretrained raw | 95.00% | 88.00% |
| Pretrained masked | 95.00% | 88.00% |
| Pretrained memory | 98.00% | 95.33% |
| Learned search | 97.00% | 95.33% |
| Manhattan search | 98.67% | 99.00% |
| Standard RL masked | 89.33% | 86.00% |
| Shaped RL masked | 88.33% | 84.67% |
| Shaped RL + retention masked | 93.00% | 86.67% |
| Full graph search | 100.00% | 100.00% |

Learning-based search underperforms the handcrafted heuristic, and RL underperforms the pretrained model. The memory intervention helps but does not establish loop freedom. All three seeds use identical task splits, so 7,800 traces are not independent tasks. No inferential significance claimed. v0.1/v0.2 comparisons are confounded by architectures, supervision and task splits. All 780 full-search traces (including repeated seeds and validation) independently checked for shortest path length. Audit checks trace replay, split separation, reported expansion-count bounds and aggregate arithmetic, not saved-checkpoint inference, training provenance or actual expansion histories. Unit tests: 4 passed. No persistent homology, adaptive curriculum, hierarchical learning, MathOS or live TECT integration yet.

## Next research gate

Test DAgger or offline correction against RL with conservative checkpoint promotion, introduce truly held-out graph sizes and obstacle families, and compare against exact search under measured cost. Use a bounded MathOS/Lean environment only after a task adapter and trusted external kernel verification are available. Keep training and independent acceptance separate; do not promote model outputs solely on reward or replay integrity.
