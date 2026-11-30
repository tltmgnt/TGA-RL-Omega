# TGA-RL Ω v1.5 — recurrent neural reasoning and graph-potential RL

Local executable continuation of v1.4. No repository writes or native TECT/Lean execution. The shipped `protocol.json` was set before the primary run. `exploratory.py` adds controls after observing primary results; they do not participate in promotion.

## Design

3 seeds (11,22,33); 3,293 shared parameters. Each seed uses the corresponding v1.4 frozen baseline checkpoint (included). Fresh exact masks: 160 training maps (96 random, 64 barrier), 80 validation maps (40 each), 240 test maps (60 each random 7x7, barrier 7x7, barrier 9x9, barrier 11x11). Excludes the 3,140 exact masks recorded by v1.4 plus its own new masks; not an exhaustive isomorphism or historical contamination audit. All tasks are reachable. Sizes 9 and 11 are unseen during training; barrier family itself is seen. Coordinates retain /6 scaling. Frozen model evaluated at 6,12,18 rounds; variable-depth training alternates 6 and 12 for 48 updates, batch 8, AdamW lr .001, cross entropy on optimal actions and distance regression inherited from v1.4. H1-balanced arm adds .2*(H0 mean squared error + H1 sum of squared lifetime errors per graph); 31/160 target signatures have positive H1. This removes H1 padding dilution but does not ensure balanced gradient norms. Gradient endpoint method is inherited from v1.4. No claim of better representation alignment in this release (not measured).

Both RL arms start from variable-depth checkpoint, 24 updates per seed, 8 episodes per update, horizon 24, AdamW lr .0003. Policy-gradient sampled legal actions, discounted returns with a per-timestep batch mean baseline (includes own return, hence not an unbiased baseline estimator), entropy coefficient .01, gamma .97. Base reward 1 on reaching goal minus .01 per step. Shaping adds gamma*Phi(next)-Phi(current), Phi=-.06*exact graph distance; terminal potential zero at goal or horizon. This uses shortest-path oracle geometry, not persistent-homology reward. Equal episode budgets, not equal sampled transition counts or equal compute. Training traces record actions and outcomes, not full stochastic model state per update. Local gate selects a depth-12 candidate only if validation success is nondecreasing on both distributions and strictly improves at least one, choosing greatest sum among eligible candidates. One of nine candidates eligible (seed 11 sparse RL); the other seeds retain variable supervised checkpoint. No test set used to select promotion. Gate does not guarantee held-out improvement.

## Findings

At 12 rounds, frozen large-map success 27.22%, variable supervised 56.39%; paired map bootstrap difference 29.17 pp (95% interval 22.50 to 36.11 pp). This comparison includes extra training and new training distribution. Exploratory fixed-depth control uses the same data and optimizer-update count (48) but 6 rounds each update: 50.56% at inference depth 6 and 29.44% at depth 12. Variable training at 12 is 5.83 pp better than fixed-depth at 6 (interval 2.50 to 9.44 pp), with higher compute. H1-balanced and RL-shaped arms do not establish improvements over variable supervised incumbent. Shaped vs sparse RL +2.78 pp (interval -1.39 to +6.94 pp). Bootstrap resamples maps with fixed seeds averaged, not seed uncertainty. No multiple comparison adjustment.

Exploratory A* search (32 expansions including goal pop; Manhattan admissible primary f, tie variants default smaller g, lower Manhattan/larger g, neural predicted distance). Learned tie improves over weak default but loses to conventional lower-Manhattan tie: 71.94% vs 77.50% on large maps. Neural inference overhead included in measured local time but not expansion count. Every successful A* route is optimal; failed searches return unknown/no path. Unlimited exact BFS solves all maps. Search and neural action counts are not equivalent costs. No online halting or actual compute-matched evaluation.

## Reproduce

Python/PyTorch/NumPy versions in requirements.txt. Run in package root:

```
sha256sum -c SHA256SUMS
python -m unittest -v
python recurrent.py
python exploratory.py
python audit.py
```

Scripts overwrite output files. Timing and serialization may vary, so original hashes are not expected after rerunning. Audit verifies independent layer-based shortest paths, mask/task identity, every evaluation inference and route (including A* expansion order via deterministic search replay), RL trajectory validity and reward sums, aggregate success and expansion records, and 3 promotion decisions. Does not replay optimizer updates or independently verify training authorship. The 7 unit tests cover depth compatibility, route and A* budget behavior, potential telescoping and nonzero finite H1 gradient. `run/results.json` is primary, `run/exploratory.json` is post-primary, `run/audit.json` contains comparisons. `base.py` is the inherited v1.4 implementation; its standalone main is not part of v1.5 reproduction. Use `recurrent.py` entry point.

## Next gate

Investigate goal-conditioned recurrent halting and search with strong conventional tie-breaking, learned admissible lower bounds or certified heuristic corrections, and measured end-to-end cost. Freeze controls and primary metrics before fresh test execution. Separate graph-distance shaping from PH-derived rewards, test on non-grid graphs and harder planning families. Foundation-model pretraining, native ResearchOS/TECT and Lean execution, and independent replication remain open.
