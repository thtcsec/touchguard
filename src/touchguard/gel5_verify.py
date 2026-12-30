"""Recompute identities and saturation counts directly from the pinned source arrays."""
import csv
import hashlib
from pathlib import Path
import sys

from .gel5 import download, frames


def verify(cache, folder):
    with (folder/"inventory.csv").open(newline="") as stream:
        expected = {r["contact"]: r["digest"] for r in csv.DictReader(stream)}
    records = []
    for name, buf in download(cache):
        a = frames(buf)
        obj, grasp = name.split("/")[1:3]
        if expected.pop(obj+"/"+grasp) != hashlib.sha256(a.tobytes()).hexdigest():
            raise ValueError(name)
        count = int(((a < 0) | (a > 1)).sum())
        if count:
            records.append([obj, grasp, str(a.min()), str(a.max()), str(count)])
    if expected:
        raise ValueError("Incomplete inventory")
    with (folder/"clipping.csv").open(newline="") as stream:
        if records != list(csv.reader(stream))[1:]:
            raise ValueError("Saturation audit mismatch")
    print("Source arrays verified")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), Path("reports/v2-alpha5-evidence"))
