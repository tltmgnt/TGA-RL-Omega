# TGA-RL Ω — isolated pilot 0.1

A standard-library Python experiment on synthetic 7×7 grid graphs. This is not a foundation-model trainer or an implementation of persistent homology. Topology-guided means graph-distance potential shaping. The policy sees only local traversability and clipped relative goal coordinates. Demonstration initialization estimates action frequencies; it is not language-model pretraining.

## Reproduce

```sh
python -m unittest -v
python pilot.py --output reproduction --episodes 4000 --seeds 11 22 33
python audit.py reproduction
```

`run/` contains original generated tasks, training-only demonstration sequences, all held-out evaluation traces, and results. Output directory must not already exist. The audit checks dataset identities and replayed success counts; it does not attest independent scientific reproduction or verify every training update. Python 3.10+ recommended.

## Design

180 train, 100 same-distribution test and 100 obstacle-density-shift test maps. No exact obstacle map is repeated. Six arms; 3 seeds; 4,000 training episodes per RL arm. Episode budgets match but environment transitions and information access do not: shaped RL uses privileged training graph distances, and demonstration arms access an exact BFS teacher. Test policy uses no shortest-path distance; distance is used for evaluation path efficiency. Exact BFS is itself a superior planner when full maps are available; this pilot studies local-observation learned policies, not competition with BFS. No validation/tuning split, external tasks, independent operators, significance claims, model weights, or retained training traces. The audit independently reimplements action replay in the same codebase; it is not independently authored. The observation aliases distinct graph states, so no optimal-policy or convergence guarantee for this learner is claimed. Terminal potential is zero. Seed variability on a fixed test set is not population uncertainty.

## Result

Mean same-distribution / shifted success across three seeds: random 22.7% / 18.7%; demonstrations 76.3% / 64.3%; ordinary RL 40.0% / 38.3%; shaped RL 68.3% / 60.7%; demonstrations + RL 46.7% / 41.0%; demonstrations + shaped RL 75.3% / 63.0%. Shaping helps the chosen RL baseline but does not beat the demonstration-only baseline. Next: compare equal transitions, matched-information dense reward baselines, independent holdouts, explicit learning curves, and a real learned sequence model. No remote repositories were modified.
