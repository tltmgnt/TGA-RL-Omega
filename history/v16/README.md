# TGA-RL Ω v1.6 — adaptive recurrent computation and certified search

Scope: synthetic connected undirected unit-cost non-grid graphs, new from-scratch shared-weight GNN, three seeds. This is not continued language-model pretraining or RL. No repository changes. Protocol set before training in protocol.json.

## Reproduce
Python with PyTorch and NumPy (versions in run/results.json). From this directory:

```
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 python adaptive.py
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 python audit.py
python -m unittest -v test_adaptive
sha256sum -c SHA256SUMS
```

Check hashes before re-running: timing fields and checkpoint bytes may change. 160 train, 80 validation, 320 test graphs. Graph fingerprints are unique labeled edge lists, not isomorphism classes. 32-node random and modular train graphs; larger random64, modular64, and chain96 held out. Labels come from BFS. Input features goal indicator and degree. Network uses mean neighbor aggregation, 24 hidden channels and shared weights, 1369 parameters. Three seeds x 120 optimizer updates (cycled depths 4/8/16), plus 160 updates per 9-parameter linear halting classifier. Halting training examples are in-sample frozen-model outcomes, not independent. Validation selects from five thresholds, allowing 2pp degradation vs fixed16, minimizing average depth across pooled validation. No early stopping based on test labels. Threshold evaluation computes all depths in batch; online audit actually stops message passing and checks matching outputs. No calibrated probability guarantee.

## Certified heuristic
Given finite predicted distances p, define L=max(1,max_edges |p(u)-p(v)|), h(v)=max(0,(p(v)-p(goal))/L). Then h(goal)=0, h>=0 and h is 1-Lipschitz on each edge. Summing along a shortest path yields h(v)<=d(v,goal), so h is consistent and admissible for the unit undirected graph. Maximum with the one-landmark lower bound |d(0,v)-d(0,goal)| remains consistent. A* with goal popped returns optimal paths; budget exhaustion returns unknown. Certificate scaling scans all edges. Arithmetic is floating point; numerical verification tolerance 1e-9. No formal kernel proof.

## Held-out findings
320 maps x three seeds. Adaptive success 60.42%, fixed16 44.06%, fixed8 56.46%, fixed4 50.62%. Adaptive mean 10.81 rounds, 705.87 node-rounds; fixed16 1024, fixed8 512. A seed's fixed16 validation success is only 1.25%, so adaptive gains partly reflect avoiding this unstable baseline. Fixed8 uses less work. Online mean latency ~0.905 ms adaptive vs ~1.255 ms fixed16 using the same halting routine with an unreachable threshold for fixed control. Single local CPU timing pass, includes halting/decoding but not model loading or input tensors; not a full end-to-end speed claim. No online fixed8 timing collected.

32 expansion cap: zero 50%, certified learned 66.25%, landmark 81.56%, combined 85.94%; unrestricted zero heuristic 100%. Landmark requires BFS visiting all nodes; learned requires 16 full neural rounds plus edge scan. Search expansions exclude those costs. Unrestricted BFS is preferred for single-query exact answers in this small domain. No claim of compute superiority over classical methods. No statistical significance or independent replication claimed; seed instability and shared task templates matter.

## Audit
Audit reconstructs reference distances by edge relaxation (separate implementation), replays saved checkpoint inference, search expansion lists and paths, checks edge consistency and admissibility numerically, verifies shortest-path certificates, recomputes aggregate metrics and selected validation outcomes. It does not re-train the model or reconstruct all candidate threshold selection metrics. Online runs match batch routes and depths. No Lean or canonical TECT integration, no H1 reward, no additional RL, no language-model training. Next: stable recurrent architectures, actual end-to-end search timing and stronger one-query / amortized multi-query baselines, independent benchmark and canonical verification.
