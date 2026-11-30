# TGA-RL Ω v1.4: differentiable topology ablation

Local executable research prototype. No GitHub writes or live TECT/Lean execution.

## Design

Four arms, three fixed seeds (11,22,33), identical initial weights and minibatch sequences per seed. 100 AdamW updates of 8 graphs per run, 3,293 parameters, six rounds of shared directional graph message passing. Baseline: cross-entropy against uniform optimal actions plus 0.5 smooth L1 distance regression (distance/10). Additional objectives: 0.2 persistence signature MSE, 0.2 pairwise metric MSE, or both. No hyperparameter search or validation-based selection. The metric loss is supervised metric stress, not InfoNCE or a negative-pair contrastive loss.

All 160 training maps are random 7x7. 40 validation maps use same generator, plus 80 held-out maps each for 7x7 random, 7x7 barrier, 9x9 barrier and 11x11 barrier. Approximately 20.4% blocked cells (rounded), wall with one opening and start/goal on opposite sides on barrier maps. All start-goal pairs reachable, shortest path >=4. Exact prior obstacle masks excluded for 2,620 masks found in previous run/task JSON files (not a comprehensive audit of all historic datasets or isomorphism). Fresh exact masks across all splits. Coordinate input scales remain /6 for larger grids, so size shift includes larger coordinate range. Legal-action masking, deterministic greedy policy; stop at goal, first repeated position (deterministic cycle), or 2*n*n steps. Exact BFS is a reachability/shortest-path reference, not compute-matched.

## Differentiable topology

Sample eight reachable nodes per training map deterministically using task hash. Target Rips filtration uses all-pairs graph shortest-path metric /6. Learned filtration uses Euclidean pairwise distances of 24-dimensional final embeddings /sqrt(24). Standard GF(2) boundary reduction through triangles identifies H0/H1 positive finite interval endpoints using detached distances. Endpoints are then gathered from the original differentiable distance tensor. Sort lifetimes descending separately for H0 and H1, pad to 7 and 28 respectively, compare by MSE. This is piecewise differentiable away from ties/pairing changes, not a globally smooth diagram distance or a proof of topology preservation. The infinite H0 bar is excluded. H1 targets are nonzero in 51 of 160 training clouds. Padding and unbalanced dimensions can dilute H1 gradients. The comparison metric stress uses all entries of the 8x8 distance matrices. Exact graph metric supervision is shared in principle across baseline and auxiliary arms, but auxiliary arms access additional pairwise distances.

## Results

See run/results.json for per-seed outcomes, run/representation.json for exploratory held-out representation metrics, and run/audit.json for paired 2,000 replicate map bootstrap confidence intervals (fixed seeds averaged; not seed uncertainty). The PH arm does not show a generalization advantage. Combined loss improves H0 signature alignment by 31.4% but does not improve navigation. H1 error is not improved by PH alone. All maps are reachable by BFS. Training timing is local, not a reliable equal-compute comparison; equal optimizer updates do not mean equal compute.

## Reproduce

Python, NumPy, PyTorch (versions in requirements.txt). From package root:

```
python -m unittest -v
python experiment.py
python audit.py
```

The experiment uses the frozen run/excluded_masks.json when available, overwrites run outputs, and measures local elapsed training time. Preserve a copy if comparing original hashes. Audit replays every saved model's evaluation, checks legal transitions and outcomes with separate route logic, verifies reference distances using layer-by-layer search, checks task hashes and split separation, and reproduces metrics. The seven unit tests include known H0/H1 examples, permutation invariance and a finite-difference gradient check. This is independent-in-code, not independently authored replication. Training itself is not replayed by the audit. SHA256SUMS binds shipped files; verify before modifying them.

## Next research gate

Compare recurrent or variable-depth message passing, planning/search hybrid, and H1-balanced losses on unseen graph families and larger graph sizes. Predeclare primary metrics and acceptance rule; keep topology only if useful beyond metric stress. Introduce topology-guided RL only with equal-budget RL ablations. No foundation model pretraining, new RL, native TECT, Lean verification, or repository integration in this release.
