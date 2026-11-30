# TGA-RL Ω v0.5 — Neuro-symbolic proof learning

A bounded research pilot, not an arbitrary theorem prover. Tasks are finite propositional definite-Horn systems (facts, conjunction-to-atom implications, query atom). A proof is a valid sequence of rule firings. A countermodel is a Boolean assignment satisfying the premises but not the query; `refuted` means non-entailment, not proof of negation. Budget exhaustion returns `unknown`.

## Reproduce

Python 3.10+ and PyTorch (tested with 2.10.0+cpu). From this directory:

```sh
python proof.py
python audit.py
python -m unittest -v
sha256sum -c SHA256SUMS
```

The last command checks the original distributed bytes; regenerated PyTorch files may differ in serialization. Run it before rerunning training if you want to verify the distributed archive. `proof.py` overwrites run outputs. No network, API key, paid provider, or GitHub write is needed.

## Design

- 180 training, 60 validation, 100 standard test (20 atoms), 100 larger test (40 atoms); half of each split is entailed, by construction. 440 unique labeled rule systems, no exact rule-system overlap after rule ordering is normalized. Isomorphic systems and abstract template overlap are not ruled out.
- 257-parameter MLP scores enabled rule firings from six structural/state features, including relaxed backward graph distance. The conjunction structure remains in the exact action legality check. The teacher extracts a valid proof DAG from a forward closure, not necessarily a shortest proof.
- Three seeds, 277 expert decisions per seed; 12 supervised epochs; 240 sampled REINFORCE episodes per seed with binary checked resolution reward. All budgeted evaluation policies have at most eight rule firings; the exhaustive closure reference is allowed n. This equalizes rule firings, not inference FLOPs, training compute, teacher information or wall time.
- Validation-only gate promotes RL if both proof and countermodel counts are nondecreasing and at least one improves. No candidate was promoted. Test datasets are not used by the gate.
- `audit.py` independently implements parallel fixed-point labels and trajectory replay without importing the trainer. It checks aggregate counts and gate arithmetic from recorded validation totals, not model inference or training reproducibility. The author is not independent.
- `run/examples.lean` exports five proof terms for Lean 4. Lean was not available in the environment; kernel checking is open. There is no live MathOS or canonical TECT integration. No GitHub changes were made.

## Results (mean of three seeds; percent of all tasks resolved)

| Method | Standard | Larger |
|---|---:|---:|
| Fixed rule order | 67 | 25 |
| Structural distance heuristic | 77 | 40 |
| Untrained neural scorer | 64.67 | 17.33 |
| Supervised rule scorer | 78 | 37 |
| Supervised + RL | 78 | 37 |
| Gated RL | 78 | 37 |
| Exhaustive closure | 100 | 100 |

The larger-task performance of structural ordering exceeds learned ordering, and RL does not increase resolution. A major limitation is the eight-firing budget, especially for constructing countermodels on larger systems. Exhaustive closure is an exact polynomial-time reference for these tasks; neural ranking is only a budgeted heuristic. This is supervised rule-ranking initialization, not language-model pretraining or a demonstration of mathematical discovery. No statistical superiority is established.

## Artifacts

`run/dataset.json`, `run/results.json`, `run/traces.json`, `run/audit.json`, `run/examples.lean`, six trained state dictionaries, `run.log`, and `tests.log`.
