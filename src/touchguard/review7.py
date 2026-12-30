from pathlib import Path
import csv,json,sys
from .alpha7 import OUT


def build(dest):
    with (OUT/"review.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for key in ["margin","value","calibrated","lower","upper","cutoff"]:
            row[key] = float(row[key])
    page = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    dest.write_text(page.replace("__DATA__",json.dumps(rows,allow_nan=False)),encoding="utf8")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
