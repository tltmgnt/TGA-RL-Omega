"""Run the maintained local research experiment without mixing module namespaces."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
EXPERIMENT = ROOT / "experiments" / "v25"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["test", "run", "audit", "external", "all"])
    args = parser.parse_args()
    if not __debug__:
        parser.error("Assertions are required for verification")
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    env.pop("PYTHONOPTIMIZE", None)
    commands = {
        "test": [["-m", "unittest", "-v", "test_memory"]],
        "run": [["prepare.py"], ["memory.py"]],
        "external": [["external.py"]],
        "audit": [["audit.py"]],
    }
    for stage in (["test", "run", "audit", "external"] if args.stage == "all" else [args.stage]):
        for command in commands[stage]:
            subprocess.run([sys.executable, *command], cwd=EXPERIMENT, env=env, check=True)

if __name__ == "__main__":
    main()
