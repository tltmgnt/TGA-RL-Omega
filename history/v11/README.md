# TGA-RL Ω v1.1 — unified learning interface and cross-repository handoff

This is a local research prototype, not a deployed or independently assured learning platform. It joins the v0.2 grid dataset and v1.0 Horn dataset under a versioned finite-action API, and supplies a native-format ResearchOS/TECT scenario and pinned external-runtime runner. No GitHub repositories were changed.

## Reproduce locally

Python 3.10+ and NumPy (recorded versions in `run/source_manifest.json`). Work in a copy to preserve the supplied evidence. From this directory:

```sh
python train.py
python audit.py
python tect_adapter.py
python lean_export.py
python -m unittest -v test_v11
sha256sum -c SHA256SUMS  # run before retraining; reruns may change saved bytes
```

`source/grid.json` and `source/horn.json` are previous releases' actual datasets. `source/v10_promotion.json` retains the earlier local policy record for provenance, but is not consumed by the model. `legacy/` contains the v1.0 indexed proof engine and its dependencies. No new independent benchmark is claimed. 900 unique exact map/rule fingerprints, including 340 train, 120 validation and 440 test tasks. These test splits were used in previous releases; structural overlap and historical design exposure are not eliminated. The term fingerprint here denotes exact obstacle-map or serialized rule-system identity, not canonical graph isomorphism.

The common API is `Env`, `legal()`, `candidates()`, `step()`, `result()`, and a separate `verify(row, result)` checker. Grid actions are legal cardinal movements, capped at 50. Horn actions are legal query-cone rule firings, capped at min(96,n); a negative conclusion requires a full-theory countermodel. Unknown is not a negative certificate. The symbolic Horn teacher expands verified indexed macros into primitive rule firings. Model features are hand-engineered and domain-conditioned, so the experiment does not establish emergent cross-domain transfer. Grid teacher uses shortest-path distances; policy features use Manhattan distance and visit history, not oracle distances. Horn policy receives structural distance, not ground-truth proof labels at evaluation.

## Learning experiment

`run/corpus.jsonl`: 340 train-only demonstrations with 2,883 candidate-selection observations; a task with an initial terminal state may have zero decisions. `train.py` trains a 288-parameter shared MLP ranker via six epochs of demonstration cross-entropy, then 120 alternating-domain policy-gradient episodes per seed (11, 22, 33). Reward is -0.01 per action plus 1 at an action-caused resolved terminal state; initial terminal states contribute no action reward. Gamma .97. Stochastic training, deterministic greedy evaluation. Verification rejects invalid outputs before policy-gradient updates; numerical gradients are locally implemented, not a foundation-model training system. No new language-model pretraining was performed. This is a shared supervised initialization and RL interface, not a unified checkpoint across all prior releases.

| Method | Grid standard (300) | Grid shift (300) | Horn tests (720) |
|---|---:|---:|---:|
| Random legal policy | 85 | 101 | 720 |
| Shared supervised | 263 | 243 | 720 |
| Shared supervised + RL | 262 | 243 | 720 |
| Symbolic reference | 300 | 300 | 720 |

Each denominator includes three runs over the same tasks; observations are correlated. The Horn budget saturates resolution; action count still varies on some families. No statistically significant improvement is asserted. The validation-only selection rule was specified in the post-run audit (not preregistered): per seed, both domains must preserve resolved count and not increase total actions, with at least one strict gain. All three candidates tie on validation and are rejected; no candidate becomes the local selected checkpoint. No external deployment. Symbolic and learned methods share primitive action caps, but preprocessing and compute are not resource-matched.

The audit rebuilds the corpus, checks split identities, replays all 6,720 evaluation outputs including saved-checkpoint inference and random baselines, checks 5,994 successful certificates and replays 360 training episode trajectories (3,458 transitions). It does not reproduce the training weight updates. Nine unit tests cover inventory, action legality, corpus boundaries, tampered proofs/countermodels, TECT evidence hashes, fail-closed source pin and the selection rule.

## ResearchOS / TECT handoff

The canonical controller is `tect_runtime.core.Controller`, not the legacy `researchos` controller. Source and contracts inspected via the GitHub connector, with Git blob IDs in `run/source_manifest.json`. `tect_adapter.py` generates `run/tect_scenario.json` with four claim nodes, two prerequisite edges in the canonical prerequisite-to-dependent direction, three local evidence packets, and explicit transition attempts. Only local replay evidence is provided, no invented independent reproducer, attack results, or external verification. Weight/quality/reliability/independence and confidence are declared illustrative policy inputs, not measured probabilities. The minimum density of 0.15 is a local policy choice allowing the two-edge middle node's declared correlated evidence to meet the density threshold. The frozen as-of and expiry timestamps are for historical replay only. No claim is marked ASSURED by the adapter.

To execute against the actual canonical source, obtain the source file matching the Git blob and SHA-256 in `run/source_manifest.json` from [ResearchOS](https://github.com/tltmgnt/ResearchOs). On an authorized checkout:

```sh
python tect_adapter.py --core /path/to/ResearchOs/tect_runtime/core.py
```

The runner fails closed on a mismatched SHA-256 or Git blob hash, imports the pinned Python core only after byte verification, and checks two native replays agree. The scenario can also be passed to the canonical installed `python -m tect_runtime evaluate run/tect_scenario.json --output NEW_DIRECTORY`; exit 1 for a successfully produced but unassured bundle is expected by the documented CLI. Use the matching release and verify the resulting bundle. The local runtime could not resolve GitHub, and canonical core bytes were not installed; this release has not executed the native controller. The local schema/evidence tests are not native conformance tests. No assertion that the proposed transitions succeed is made until the canonical run.

## MathOS / REMETHEON handoff

`lean_export.py` emits six explicit Horn proof terms as ordinary Lean 4 theorem scripts with provenance in `run/lean_manifest.json`. These are not MathOS UMIR objects or admitted REMETHEON lemmas. Lean is absent from the local environment; `kernel_verified` is false. To test locally with a trusted Lean toolchain, run `python lean_export.py --verify`; inspect the log and capture the exact toolchain, source digest and exit status. The manifest deliberately remains unverified pending independent toolchain evidence. MathOS's structured learned-prover interface, UMIR mappings, and fresh kernel replay still require an explicit supported translation and native evaluation; do not submit arbitrary generated tactics to an external service. See the actual [MathOS integration contract](https://github.com/tltmgnt/MathOS/blob/main/docs/portfolio/COMPETITIVE_RESEARCH.md).

## Next milestone

Execute the pinned TECT and Lean paths on authorized infrastructure; implement a native MathOS UMIR adapter using a supported fragment, then use genuinely new independently curated tasks and stricter matched budgets. Add domain-specific and mixed-policy ablations to distinguish transfer from domain feature conditioning, evaluate calibration and abstention on meaningful non-saturated tasks, and only then evaluate continued pretraining of a suitable language model. No external source authentication, independent replication, production authorization or repository modifications are claimed.
