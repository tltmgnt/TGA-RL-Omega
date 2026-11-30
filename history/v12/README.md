# TGA-RL Ω v1.2 — Representation diagnostics and calibration

Bounded synthetic navigation research. No frontier-model training, scientific superiority, deployment approval, independent replication, native TECT or Lean execution claimed.

## Reproduce
Python 3.13 in the recorded run. Install `requirements.txt`. From this directory:

```sh
OPENBLAS_NUM_THREADS=1 python experiment.py
OPENBLAS_NUM_THREADS=1 python compare.py
OPENBLAS_NUM_THREADS=1 python -m unittest -v test_topology
OPENBLAS_NUM_THREADS=1 python audit.py
sha256sum -c SHA256SUMS
```

The final command checks the supplied snapshot; regenerated NPZ archives or logs can differ at the byte level. Do integrity checking on the original extracted snapshot before rerunning. The copied v1.1 training and legacy modules are dependencies, not new integrations. `source/bc_*.npz` are frozen v1.1 supervised checkpoints, and `source/demonstrations.jsonl` is the v1.1 training-only demonstration corpus. `source/prior_masks.json` excludes 1,460 distinct obstacle fingerprints from the v0.1–v0.4 navigation datasets. Exact exclusion does not exclude all isomorphic or similar maps.

## Primary experiment
600 new reachable 7×7 grids, 200 diagnostic fit maps, 100 threshold-tuning maps and 300 final test maps, disjoint by exact obstacle fingerprint. Standard generator obstacle probability 0.16, proxy shift 0.30 for fit/tune, stronger shift 0.42 for test. Reachability rejection affects actual density distribution. Each frozen policy (seeds 11,22,33) runs a greedy trajectory capped at 50 actions. Diagnostics are restricted to trajectories still unfinished after action 8 (415 total, 200 test trajectories over 73 distinct maps). No final outcome is used in features. Features are confidence (maximum action probability, margin, entropy, means/standard deviations/last), conventional (confidence plus density, goal distance, visited fraction, action count at eighth decision, pairwise hidden-vector distances and dispersion), topology (conventional plus count, sum, maximum of positive H0 and H1 lifetimes). Hidden vectors of candidate actions in the first eight decisions are uniformly subsampled in sequence order to at most 16 points in 24 dimensions. Rips filtration uses floating-point Euclidean distances and GF(2) boundary reduction through triangles; positive intervals shorter than 1e-10 omitted; essential H0 omitted. Does not compute H2. This is a local representation diagnostic, not a differentiable topological training loss. Fit standardized logistic models for eventual success and shift using fit split only. Thresholds from tune quantiles 20% (success) and 80% (shift); no guarantee of target test coverage. Brier, log loss, AUROC, equal-width ten-bin ECE. Map-level 500-replicate paired bootstrap of topological-minus-conventional Brier difference is exploratory, conditional on fitted models and three fixed seeds; not independent population inference. See `run/plan.json` for experiment configuration, not an externally timestamped preregistration.

## Results
Frozen policy: 94.44% standard and 87.78% shifted success, 450 runs per group. On 200 eligible test trajectories (120 successes), conventional outcome Brier 0.1219 vs 0.2401 confidence-only and 0.1280 topology-augmented. Topological Brier difference +0.00616 (map bootstrap 95% percentile interval −0.01473,+0.02969). Shift AUROC conventional 0.9808, topology 0.9872. Shift Brier difference −0.00294 (interval −0.00907,+0.00371). Neither incremental improvement established. Shift label is defined by generator probability and conventional features include actual density; this is not general OOD detection.

## Exploratory add-on
After the primary diagnostic results, compared freshly trained shared and grid-only 288-parameter policies with identical 17,298 SGD updates per model (three seeds each; sampling with replacement from their respective v1.1 training pools). Shared: 94.44%/87.56%; grid-only: 94.00%/88.22% standard/shifted. No established transfer benefit; mixed training gives unequal grid label exposure despite equal updates. A post-hoc density-only unscaled logistic classifier obtains shift AUROC 0.99955, underscoring the generator shortcut; probability calibration worse than full feature models. No new RL or language-model pretraining performed. Earlier versions remain separate.

## Verification
Audit regenerates 600 tasks, checks exact mask exclusions, verifies and replays 3,600 trajectories and their saved-checkpoint decisions, regenerates 415 diagnostic feature rows, refits six diagnostic models, reproduces 1,200 held-out probabilities, primary metrics, bootstrap values and comparison success rates. Seven unit tests including separate boundary-rank Betti oracle at intervals between filtration values. Does not replay training optimizer updates or post-hoc density-only metric; independently authored verification and external review remain open. No GitHub repositories modified. Canonical TECT and Lean execution are still pending; no claim of integration in this version. All artifacts are local research outputs.
