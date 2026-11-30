"""Reconstruct the exact v2.2–v2.4 task-ID exclusion list."""
import json
from pathlib import Path
import legacy, minibucket, adaptive

def main():
    ids = sorted({t["id"] for module in (legacy, minibucket, adaptive)
                  for t in module.dataset()})
    if len(ids) != 243:
        raise RuntimeError("Unexpected prior corpus")
    run = Path(__file__).resolve().parent / "run"
    run.mkdir(exist_ok=True)
    (run / "prior_ids.json").write_text(json.dumps(ids) + "\n")

if __name__ == "__main__":
    main()
