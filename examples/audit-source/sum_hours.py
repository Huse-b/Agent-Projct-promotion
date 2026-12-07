"""A fictional, deliberately small project for static-analysis examples."""

import csv
from pathlib import Path
import sys


def total_hours(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return sum(float(row["hours"]) for row in csv.DictReader(stream))


if __name__ == "__main__":
    print(total_hours(Path(sys.argv[1])))
