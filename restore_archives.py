"""Check and restore the 25 original research archives; never execute their code."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

ROOT = Path(__file__).resolve().parent
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archives", type=Path)
    p.add_argument("--output", type=Path, help="New empty destination; omit to verify only")
    a = p.parse_args()
    releases = json.loads((ROOT / "docs/archives.json").read_text())["releases"]
    for release in releases:
        path = a.archives / release["filename"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != release["sha256"]:
            raise ValueError(f"Hash mismatch: {path}")
        with zipfile.ZipFile(path) as z:
            for item in z.infolist():
                q = PurePosixPath(item.filename)
                if q.is_absolute() or ".." in q.parts or "\\" in item.filename or stat.S_ISLNK(item.external_attr >> 16):
                    raise ValueError(f"Unsafe member: {item.filename}")
            if z.testzip() is not None:
                raise ValueError(f"Bad ZIP member: {path}")
    if a.output is not None:
        a.output.mkdir(parents=True, exist_ok=False)
        for release in releases:
            with zipfile.ZipFile(a.archives / release["filename"]) as z:
                z.extractall(a.output)
    print(f"Verified {len(releases)} original archives")

if __name__ == "__main__":
    main()
