# TGA-RL Ω — Topology-Governed Learning and Reasoning

An experimental framework for Topological Gap Analysis (TGA), reinforcement learning, neural pretraining, mathematical reasoning and certified neuro-symbolic optimization.

**Learn → Reason → Optimize → Verify → Remember → Adapt.**

## Quick start

The complete executable v2.5 source is in [experiments/v25](experiments/v25). It regenerates the synthetic reservation corpus, compares six bounded search policies, and checks feasible assignments, integer dual witnesses, and unresolved search frontiers.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r experiments/v25/requirements.txt
python reproduce.py test
python reproduce.py run
python reproduce.py audit
```

Use Python 3.11 or 3.12, with assertions enabled. Generated traces and SQLite data are placed in the experiment's run directory and are not committed. Runtime depends on hardware. The run command regenerates the prior exclusion list and executes the benchmark; audit replays it. The test command runs six unit tests. The numerical LP solver proposes multipliers; exact integer arithmetic checks their upper bounds.

## External topology benchmark

Run `python reproduce.py external` to benchmark four search policies on Zachary’s
karate club graph and the Florentine families graph. The unweighted edge lists
come from [NetworkX 3.4.2](https://github.com/networkx/networkx/blob/networkx-3.4.2/networkx/generators/social.py).
Each edge is interpreted as a scheduling conflict. Reservation values are synthetic,
with ten fixed seeds per graph. Each policy gets the same 16-node expansion cap.
Adaptive search uses threshold 0.12 with no stored witnesses.

Exact max-sum elimination computes the optimum for each instance. The benchmark
checks each returned assignment and verifies that its reported bounds contain
the optimum. Shortfall is the mean of (optimum − achieved objective) / optimum
across the 20 instances. Per-instance results are written to
`experiments/v25/run/external.json`.

| Policy | Mean objective shortfall | Mean LP calls |
| --- | ---: | ---: |
| Cheap bounds | 4.22% | 0.00 |
| Root LP | 2.91% | 1.00 |
| Cold adaptive LP | 2.22% | 2.65 |
| Fresh LP | 2.04% | 10.20 |

These two graphs test transfer to different conflict structures. They provide
no field measurements of scheduling performance or evidence of a learning advantage.

## Experimental neural optimization (v2.6)

[experiments/v26](experiments/v26) adds bipartite neural dual prediction, exact witness evaluation and Q-learning for LP escalation. Both learned candidates failed validation promotion; v2.5 remains the default. Run the experimental benchmark separately:

```sh
python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r experiments/v26/requirements.txt
cd experiments/v26
python -m unittest -v test_v26
python experiment.py
python audit_v26.py
```

See [v2.6 results](history/v26/README.md) and [local audit](history/v26/audit.json). The v0.1–v2.5 archive manifest remains unchanged.

## Experimental certificate refinement (v2.7)

[experiments/v27](experiments/v27) adds exact integer dual-coordinate refinement and compares classical, neural and persistent-memory initializers. The learned candidates fail validation promotion; v2.5 remains the default.

```sh
python -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r experiments/v27/requirements.txt
cd experiments/v27
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m unittest -v test_v27
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python refine.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python audit_v27.py
```

[Results](history/v27/results.json) · [Audit](history/v27/audit.json).

## Research history

See [research catalog](docs/RESEARCH.md) and the historical source/report snapshots under history/. The individual original archives contain complete earlier programs, dependency snapshots, checkpoints, datasets, traces and audits. They are not all vendored in this repository. Use the separately distributed archive bundle and [archive manifest](docs/archives.json) to restore those original releases. Do not treat an excerpt under history/ as a standalone runnable release.

## Evidence and limits

v2.5: 72 synthetic optimization instances, 48 held-out workloads, 288 search replays and 7,466 dual-witness checks in the local audit. Mean certified gaps: cheap bounds 23.32%, one root LP plus witness reuse 16.19%, adaptive LP 14.61%, fresh LP 14.27%. These are upper-bound-relative gaps, not regret against known optima. Adaptive reuse reduces LP calls relative to fresh LP but cross-instance memory adds no measured benefit to the adaptive controller. See the original experiment documentation and results for full caveats.

Earlier releases investigate graph-policy supervised pretraining, RL, Horn proof search, persistent homology, uncertainty routing, recurrent algorithmic reasoning and combinatorial optimization. They include negative findings; no general superiority over classical algorithms or foundation-model training is claimed.

## Interoperability

Targets: [ResearchOS/TECT](https://github.com/tltmgnt/ResearchOs), [MathOS](https://github.com/tltmgnt/MathOS), [TruthAI](https://github.com/tltmgnt/TruthAi), ManufacturingOS and QuantumOS. Historical TECT scenarios and adapters are handoff prototypes, not native execution evidence. Lean kernel replay, independent review and production integration remain open.

## License

Apache-2.0. See [LICENSE](LICENSE).
