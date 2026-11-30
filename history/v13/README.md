# TGA-RL Ω v1.3 — Uncertainty-aware hybrid routing

Local research prototype. No repository was modified. This is not a new RL or foundation-model training run.

## Run

Python 3 with NumPy and scikit-learn (see requirements.txt). From this directory:

```
OPENBLAS_NUM_THREADS=1 python routing.py
OPENBLAS_NUM_THREADS=1 python audit.py
python -m unittest test_routing -v
sha256sum -c SHA256SUMS
```

The run commands replace local JSON outputs. The integrity manifest covers the retained reference outputs and source files. Exact float equality during replay assumes the recorded numerical environment. `diagnostics.py`, `unified.py`, `train.py`, `topology.py` and `legacy/` are reused local modules; only the routing entry point is supported in this package. `source/bc_*.npz` are the frozen v1.1 supervised checkpoints copied from v1.2. No model weights were updated.

## Protocol

`run/plan.json` records the primary comparison (conventional vs confidence routing at matched batch quota). 560 maps, disjoint by exact obstacle fingerprint from the retained prior-mask inventory, are generated with 10 obstacles each. Standard maps have random obstacles; shifted maps have a wall with a single gap plus four extra obstacles, and endpoints across the wall. Fit/tune/test are 200/120/240 maps, balanced by generator; each uses 3 frozen checkpoint seeds. All maps have reachable goals. Exact fingerprint separation does not imply template independence. The diagnostic fit includes both generator families, so the structural shift is from the original frozen neural policy's training context, not an unseen shift for diagnostics. Endpoint sampling differs as well as obstacle structure.

At step 8, unfinished episodes become eligible. Confidence, conventional and topology-augmented logistic models estimate eventual neural-policy success using only prefix features. Topological features use the v1.2 bounded GF(2) Vietoris–Rips implementation. The model fitting uses the fit split only. The conventional threshold is chosen from the 25th percentile of eligible tuning probabilities. Matched quota methods sort each seed/split batch by risk and escalate floor(25% of eligible). This is a retrospective batch allocation requiring all prefix observations; it is not an online hard quota. Random allocation uses a deterministic hash ranking. The repeat heuristic uses the fraction of repeated positions in the first nine positions.

Fallback is FIFO BFS from the current position with at most 32 popped nodes (goal pop counts). A failed search returns the legal prefix and abstains; no retry or neural resumption. Successful paths must obey the 50-action episode cap. The symbolic-only baseline starts BFS immediately with the same 32-node cap. Uncapped BFS on these fully observed reachable maps is an exploratory reference; it solves all 240 test maps. Full-map access is assumed for symbolic search, whereas the frozen neural policy uses hand-engineered action features. Work counts are separate proxies; diagnostics, feature computation, search and neural evaluation have not been normalized to equal compute or measured in wall time. Offline counterfactual traces are generated in full for each method, but the reported work counts represent the selected hypothetical execution path, not total experimental computation.

## Results

See `run/results.json` for per-group and aggregate metrics, diagnostic Brier/AUROC, paired map-bootstrap intervals, and `run/audit.json` for replay counts. Conventional quota resolves 78.75% overall vs 72.78% neural alone, at 84/720 escalations. The primary comparison vs confidence quota is +1.94 percentage points; the paired 95% percentile bootstrap interval includes zero. Topological quota is 78.61%, with no clear incremental benefit. Always escalating eligible tasks gives 82.36%, at greater fallback work. Full BFS is the exact reference, not evidence of learned superiority. The paired bootstrap resamples maps while retaining three checkpoint outcomes; it is conditional on these fitted models and the original batch allocations, not a full retraining or reallocation bootstrap. No multiplicity correction.

## Verification and limits

Audit reconstructs maps, replays frozen policy and diagnostic fits, recalculates all routing decisions, independently checks movement legality and endpoint success, and verifies the quota and BFS expansion caps. The separate replay is independently implemented in code, not independently authored or scientifically replicated. SHA-256 detects byte changes relative to the included manifest, not malicious replacement of both. No actual TECT or Lean execution, repository integration, new pretraining/RL, or empirical real-world deployment is claimed.
