"""Run from any directory after extracting the desired assets."""
from pathlib import Path
import hashlib, json, sys
here = Path(__file__).resolve().parent
root = here.parents[1]
missing, invalid, ok = {}, [], 0
for row in json.loads((here / "assets.json").read_text("utf8")):
    path = root / row["path"]
    if not path.is_file() and row["source"] != "git" and "--all" not in sys.argv:
        key = row["source"]
        missing[key] = missing.get(key, 0) + 1
        continue
    if not path.is_file() or path.stat().st_size != row["bytes"]:
        invalid.append(row["path"])
        continue
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            digest.update(block)
    if digest.hexdigest() != row["sha256"]:
        invalid.append(row["path"])
    else:
        ok += 1
print("Verified", ok, "Unavailable optional files", missing, "Errors", invalid)
sys.exit(bool(invalid))
