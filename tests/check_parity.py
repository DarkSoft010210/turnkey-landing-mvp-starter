"""Verify every available width, height, finish, door count and assembly option."""

from itertools import product
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.furniture import PRICES, Configuration, calculate  # noqa: E402

BROWSER = """
import {readFileSync} from "node:fs";
import {decode, encode, estimate} from "./docs/quote.mjs";
const prices = JSON.parse(readFileSync("./docs/pricing.json", "utf8"));
const specs = JSON.parse(readFileSync(0, "utf8"));
const results = specs.map(spec => {
  const reopened = decode(encode(spec), prices);
  return [reopened, estimate(reopened, prices)];
});
process.stdout.write(JSON.stringify(results));
"""


def cases():
    for columns, rows, finish, assembly in product(range(2, 6), range(2, 6), PRICES["finishes"], [True, False]):
        cells = [f"{chr(65 + x)}{y + 1}" for y in range(rows) for x in range(columns)]
        order = cells[::2] + cells[1::2]
        for count in range(len(order) + 1):
            yield dict(columns=columns, rows=rows, doors=order[:count], finish=finish, assembly=assembly)


def main():
    specs = list(cases())
    command = subprocess.run(
        ["node", "--input-type=module", "-e", BROWSER],
        input=json.dumps(specs), cwd=ROOT, capture_output=True, check=True, encoding="utf-8", timeout=30,
    )
    results = json.loads(command.stdout)
    for spec, (restored, quote) in zip(specs, results, strict=True):
        validated = Configuration(**spec)
        if restored != validated.model_dump() or quote != calculate(validated):
            raise AssertionError(f"Configuration or estimate changed while sharing {spec!r}")
    print(f"{len(specs):,} matching links and complete estimates for all available door counts")


if __name__ == "__main__":
    main()
