# TGA-RL Ω v0.9 — Persistent proof-backed macro memory

A standard-library CPU experiment in synthetic propositional definite-Horn logic. No new neural pretraining, reinforcement learning, general theorem proving, Lean kernel checking or GitHub changes.

## Reproduce

Python 3.10+; no third-party dependencies. Run without `-O` (local assertions are used).

```sh
python -m unittest -v test_memory
python memory.py
python audit.py
```

`memory.py` replaces the local run artifacts, including the SQLite database. Preserve the original archive to retain captured timings. The audit checks deterministic replay and recorded aggregate timing arithmetic, not wall-clock reproducibility. A prior v0.8 dataset is optional, checked only if available at the sibling path.

## Design

Two deliberately fixed pattern schemas (unary chain and binary diamond) are mined from verified positive training traces. The program does not discover unrestricted mathematical schemas. Exact injective substitution matches patterns in a new task, irrespective of atom names; every original rule and premise remains necessary. A macro batches primitive firings into one scheduling decision, not a logical shortcut or reduction in the primitive budget. Each macro's expanded proof is replayed; negative certificates satisfy the entire original theory. Unknown is not non-entailment.

The SQLite memory persists each evidence witness, source digest, schema version, instantiation and source proof. Retrieval after reopening checks digests, source existence, version, proof replay and macro membership in the proof. The active pattern set is frozen from the training corpus before evaluation. Source revocation removes its support; patterns with no active witnesses disappear on reload. Active in-process pattern snapshots must be refreshed after revocation. Digests are integrity checks, not signatures or trusted external attestations, and a database owner can rewrite/delete rows or reactivate evidence. The local database is not a multi-tenant authorization system.

## Experimental protocol

160 training and 240 test tasks, with 60 each standard, deep, cyclic and random-shift tasks; each split balanced for entailment. Generator seed 90919. All exact fingerprints are unique and disjoint from the 480 available v0.8 fingerprints. Shared task templates and symbol renaming do not establish structural independence. One deterministic trained memory and one deterministic search per condition; randomized condition order per task. Four methods: query-pruned primitive distance search, both learned pattern types, diamond only, chain only. All receive matched 32/64/96 primitive firing budgets. Matching and selection time are included in local search latency; database loading/mining, certificate replay, dataset generation and file I/O are excluded. Selection checks count ready-rule and macro candidate scans, not all operations. Training labels use the same bounded logic as the benchmark.

## Findings

498 evidence records: 265 chain witnesses (61 distinct source tasks), 233 diamond witnesses (54 distinct source tasks). At budgets 32/64/96 every method resolves 177/210/240 of 240 tasks. At 96 firings, ordinary mean scheduling decisions 28.346, combined memory 14.625, a 48.4% reduction. Primitive firings essentially unchanged (28.346 vs 28.342). Mean selection checks 82.246 vs 468.042; the combined memory is slower in all four split median latency comparisons. These are descriptive single-machine results, not superiority claims. Keep the ordinary solver as the latency baseline. No actual RL or neural update takes place in this release.

## Audit and files

- `tasks.py`: bounded generators copied from the v0.8 support module, with standard-library imports.
- `memory.py`: mining, SQLite evidence memory, matching, inference and experiment.
- `audit.py`: separate worklist closure oracle, primitive certificate replay, deterministic search replay, aggregate check, memory rebuild, revocation and tamper checks.
- `test_memory.py`: eight unit tests.
- `run/`: frozen dataset, SQLite memory, results, traces and audit report.
- `SHA256SUMS`: local artifact integrity checks.

Next: index ready macro instances incrementally, benchmark end-to-end retrieval cost, compare with a nonlearned fixed-schema macro planner, and integrate with MathOS/ResearchOS using pinned APIs and explicit evidence gates. The learned schema set is selected from two pre-specified patterns; gains cannot be attributed uniquely to learning rather than batching. Independent replication and live integration remain open.
