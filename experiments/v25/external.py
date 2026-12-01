"""Compare bounded search with exact max-sum elimination on public graph topologies."""
import json
import random
from pathlib import Path

import legacy
from memory import RUN, search

HERE = Path(__file__).resolve().parent
POLICIES = ("cheap", "root", "adaptive_cold", "fresh")


def main():
    graphs = json.loads((HERE / "fixtures/social_graphs.json").read_text())
    results = []
    for name, graph in sorted(graphs.items()):
        n = len(graph["nodes"])
        for seed in range(10):
            rng = random.Random(seed)
            task = dict(n=n, edges=graph["edges"], values=[
                [0] + [rng.randint(3, 25) for _ in range(3)] for _ in range(n)
            ])
            reference = legacy.eliminate(task)
            assert reference["status"] == "exact"
            optimum = reference["objective"]
            for policy in POLICIES:
                result = search(task, policy, db=None)
                lower, upper = result["lower"], result["upper"]
                assert legacy.verify(task, result["assignment"]) == lower
                assert lower <= optimum <= upper, (name, seed, policy)
                results.append(dict(graph=name, seed=seed, policy=policy, optimum=optimum,
                                    lower=lower, upper=upper, lp_calls=result["lp"]))
    RUN.mkdir(exist_ok=True)
    legacy.dump(RUN / "external.json", results)
    for policy in POLICIES:
        rows = [r for r in results if r["policy"] == policy]
        loss = sum((r["optimum"] - r["lower"]) / r["optimum"] for r in rows)
        calls = sum(r["lp_calls"] for r in rows)
        print(f"{policy:14} mean objective shortfall {100*loss/len(rows):.2f}%"
              f"   mean LP calls {calls/len(rows):.2f}")


if __name__ == "__main__":
    main()
