# TGA-RL Ω v1.0 — indexed proof memory and evidence-gated reasoning

A standalone standard-library research release extending v0.9, not a consolidated foundation-model training platform. No remote repositories were modified. Python 3.10+; no paid services. Run from this directory:

```sh
python -m unittest -v test_engine
python engine.py
python audit.py
```

`engine.py` recreates the run outputs (including the local SQLite evidence store); use a copy to preserve original artifacts. `audit.py` checks logical certificates independently in code, replays deterministic search, reconstructs memory, checks revocation and rejects tampered records. Latency is recorded rather than replayed. `SHA256SUMS` binds the shipped artifacts; reruns change latency/logs. `sha256sum -c SHA256SUMS` checks original bytes.

## Experiment

460 fresh task fingerprints: 160 training, 60 validation, 240 test (60 each standard/deep/cyclic/random shift). Generator families are shared across splits; fingerprint uniqueness is not structural independence. All 400 v0.9 fingerprints were excluded in the original audit. Four conditions × three primitive firing budgets (32,64,96). The old v0.9 code is included as `memory.py` plus `tasks.py`. Candidate macro choices and proof results of indexed retrieval are exactly equivalent to the v0.9 scan in all 900 paired cases including validation. No new neural or RL training takes place in this release.

The discovered arm mines canonical ordered rule windows of length 2–4 from successful training proofs. First rule has one or two premises; later rules may reference only already mapped atoms and must introduce a fresh head. Canonicalization enumerates initial premise permutations. Source support >=3 distinct training tasks, then top 8 by support, length and lexical tie-break. Counts of source tasks do not prove independent evidence. Matches are grounded via a premise-tuple index and checked against original rules. Precomputation still happens per task; only first-ready-rule lookup is indexed during inference. No arbitrary theorem discovery or cross-context theorem assumption. A negative result is a full original-theory countermodel; unknown never counts as a negative certificate. SQLite hashes are integrity checks, not external identity or tamper-proof custody. Revocation is tested for the mined store, not an externally deployed live service.

## Recorded test results, 96 firings, 240 tasks

| Method | Resolved | Primitive firings | Decisions | Selection checks | Schema lookup work | Mean latency ms |
|---|---:|---:|---:|---:|---:|---:|
| Primitive | 240 | 29.271 | 29.271 | 86.775 | 0* | 0.212 |
| v0.9 scan | 240 | 29.196 | 15.354 | 504.904 | 0* | 0.335 |
| Indexed | 240 | 29.196 | 15.354 | 93.800 | 0* | 0.312 |
| Discovered | 240 | 29.246 | 14.604 | 219.917 | 1343.300 | 1.918 |

*Zero means no separately instrumented generic-schema lookup work; fixed macro matching and other preprocessing still occur. Latency includes search preprocessing but not corpus mining, memory loading, certificate checking or file I/O. Single local CPU run, randomized method order, no confidence intervals. Counts are not equal-cost operations. Indexed selection checks fall by 81.4% vs v0.9 but latency superiority is not established. Primitive search is faster at the 96 budget. Resolution for all methods: 173/240 at 32, 206/240 at 64, 240/240 at 96.

## Local promotion policy

Before test evaluation, validation requires each budget to preserve resolved count, not increase mean primitive firings, and improve either decisions or selection checks plus instrumented generic lookups. Indexed passes all 3; discovered fails primitive-work condition at all 3. `run/promotion.json` records this local selection, not deployment authority. Timing is descriptive, not a gate. Revocation does not automatically invalidate a previously exported selection packet; re-mine/revalidate before using an updated memory. No independent confidence or safety guarantee.

## Integration boundary

The canonical [ResearchOS interoperability contract](https://github.com/tltmgnt/ResearchOs/blob/main/docs/INTEROPERABILITY.md) (Git blob 366fe2683e0fdd7d0888e1d61e003a2de00e0ceb) requires explicit versioned adapters; `tect_runtime.Controller` is not interchangeable with the legacy controller. [MathOS competitive gaps](https://github.com/tltmgnt/MathOS/blob/main/docs/portfolio/COMPETITIVE_GAPS.md) (blob 3f83aa01ba9f67d1333974deb2fdd4dde08f18d0) requires real external benchmarks and fresh Lean kernel replay. Local clone could not resolve github.com; Lean unavailable. No actual TECT or MathOS API was executed, no canonical gate closed. `run/promotion.json` is an adapter input candidate, not a TECT-native packet. Next: implement real pinned cross-repository adapters, external benchmark and Lean verification, then connect neural/RL proposal modules and calibrated abstention. The historical v0.1–v0.8 code is not unified here.
