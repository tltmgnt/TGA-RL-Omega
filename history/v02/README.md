# TGA-RL Ω v0.2 — neural sequence experiment

This CPU-only synthetic graph pilot extends v0.1 with a 20,855-parameter causal Transformer, weighted autoregressive token prediction, actor-critic updates, graph-distance potential shaping and a KL retention penalty. It is not general language-model pretraining, persistent homology, or production AI. It is not connected to the GitHub portfolio.

## Reproduction

Python 3.11 recommended. Observed runtime dependencies: torch 2.10.0+cpu and numpy 2.3.5. Install compatible CPU PyTorch from its official distribution and NumPy. Run from the extracted directory:

```sh
python experiment.py --output reproduction --seeds 11 22 33 --pretrain-steps 200 --updates 30
python audit.py reproduction
python -m unittest -v
```

Tests reference the included original `run/` folder. The reproduction directory must not exist. The experiment uses deterministic CPU algorithms and 2 threads; identical bit-level outputs across versions or hardware are not guaranteed. The checkpoints are PyTorch state dicts; load using `weights_only=True`.

## Data and design

The included v01_tasks.json is the prior frozen corpus. Reuse 180 training maps; generate 60 validation, 100 standard test and 100 denser-obstacle test maps with no exact obstacle-map overlap with any prior map. 1,133 expert transition sequences; each sequence contains BOS, seven row bitmask tokens, goal and current position, teacher action and next position. All causal next-token targets are trained, with weights .15 on the first nine targets, 4 on the action, 1 on the next position. This is task-specific demonstration-conditioned sequence pretraining, not general text pretraining. The value head is untrained until RL.

Three seeds; shared initialization and pretrained checkpoint per seed. 200 AdamW pretraining steps with batch 64; three RL arms each run 30 updates of 24 environments x 16 transitions (11,520 transitions per seed per arm). RL uses bootstrapped n-step actor-critic returns, entropy regularization and advantage normalization. Base rewards +1 goal, -.1 collision, -.02 other. Graph shaping adds gamma*Phi(next)-Phi(current), with Phi=-.06 graph distance and terminal potential zero for goal and timeout. KL retention adds 2*KL(frozen pretrained action distribution || current action distribution) on 128 training demonstration states per update. RL arms have equal environment transitions but not equal information or compute; the shaping oracle uses BFS distances and retention uses extra teacher-state samples. Evaluation uses greedy unmasked actions, full map tokens, no teacher or distances. The random arm is a randomly initialized greedy model, not a uniform random walker. The model does not see episode time or prior actions. Metrics on teacher actions use a deterministic chosen shortest-path action, not all optimal actions.

## Outcomes (means across 3 seeds)

| Arm | Standard success | Shift success | Validation action accuracy |
|---|---:|---:|---:|
| Random initialization | 2.0% | 0.7% | 27.8% |
| Sequence pretraining | 8.0% | 5.3% | 51.2% |
| Pretraining + RL | 5.7% | 2.3% | 50.4% |
| Pretraining + shaped RL | 10.0% | 4.3% | 51.7% |
| Pretraining + shaped RL + retention | 8.7% | 5.0% | 52.0% |

Every unsuccessful trace revisited a state. Greedy decoding, collisions, insufficient training, lack of memory and poor generalization are plausible contributors. Full-map BFS is the exact oracle and can solve every generated task within horizon by construction; the neural policy is much worse. Do not compare v0.2 directly with v0.1 due to changed observations, test maps, policy class, evaluation and training budgets. Retention did not beat shaping on standard success, nor pretraining alone on shifted success. No significance, causal mechanism, broad robustness or independent replication is claimed. Fresh tests are synthetic, not externally blinded. Validation metrics were not used for checkpoint selection. The separate replay audit checks outcomes, task separation and aggregate arithmetic, not training gradients or actual checkpoint-policy equivalence. It is separately implemented but not independently authored.

## Artifacts

`run/results.json`: per-seed results, validation losses, training curves and configuration. `run/tasks.json`: frozen maps. `run/traces.jsonl`: 3,000 greedy trajectories. `run/audit.json`: replay and diagnostics. `run/tests.txt`: four tests. `run/*.pt`: 15 model checkpoints. `graph_env.py`: reused v0.1 source; only graph-generation and verifier helpers are needed. `manifest.sha256`: integrity hashes for packaged files, not source authenticity.

Next: freeze a fresh test set; compare legal-action masks, history-aware policy, graph message passing and search-assisted decoding under matched budgets, add a scratch RL arm and retention-only RL arm, increase the corpus and use the same tasks/observations for a tabular baseline. Only after an improved graph model should this be adapted to MathOS proof environments and TECT acceptance contracts.
