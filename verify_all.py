"""The gate: re-derive every table in the README, and fail if one drifted.

Numbers in prose go stale silently, so this script recomputes the tables from
the corpus and the code and compares. CI runs it, which means a README that
disagrees with the scanner is a build failure rather than something a reader has
to notice. The second table sets every certificate against a scholar's scansion.

    python verify_all.py          # check; about a minute
    python verify_all.py --wrong  # and list the certificates the scholar contradicts
    python verify_all.py --write  # recompute and rewrite the tables

Run --write only after looking at what changed: a table moving is either a
real improvement or a regression, and the diff is the evidence either way.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))

from greekscan import MAX_SYLLABLES, MIN_SYLLABLES, foot_patterns  # noqa: E402
from greekscan.metre import SYNIZESIS_MODES, scan, scan_all  # noqa: E402

ROOT = pathlib.Path(__file__).parent
CORPUS = ROOT / "corpus" / "sample.txt"
#: Poems with the feet a scholar gave each line.
SCANNED = (("*Iliad*", "iliad.tsv"), ("*Works and Days*", "works-and-days.tsv"))
README = ROOT / "README.md"
SAMPLE_HEAD = ("synizesis", "lines", "unique", "ambiguous", "unscannable")
SCANNED_HEAD = ("poem", "synizesis", "lines", "unique as spelled", "of these wrong",
             "unique with a departure", "of these wrong", "ambiguous", "unscannable")


def lines_of(path: pathlib.Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    return [l for l in (line.strip() for line in text.splitlines()) if l and not l.startswith("#")]


def measure_sample() -> list[tuple]:
    rows = []
    for mode in SYNIZESIS_MODES:
        verdicts = Counter(r.verdict for r in scan_all(lines_of(CORPUS), mode))
        rows.append((f"`{mode}`", sum(verdicts.values()),
                     *(verdicts[v] for v in ("unique", "ambiguous", "unscannable"))))
    return rows


def compare(name: str, file: str, mode: str) -> tuple[tuple, list[str]]:
    """One row of the table, and every certificate the scholar contradicts."""
    counts: Counter = Counter()
    wrong = []
    for line in lines_of(ROOT / "corpus" / file):
        where, feet, text = line.split("\t")
        result = scan(text, mode)
        kind = (result.verdict, bool(result.departures))
        counts[kind] += 1
        if result.unique and result.feet() != feet + "|":
            counts[kind, "wrong"] += 1
            wrong.append(f"{name} {where}: {result.feet()} {result.departures or ''} for {feet}| {text}")
    row = (name, f"`{mode}`", sum(n for key, n in counts.items() if key[1] != "wrong"),
           counts["unique", False], counts[("unique", False), "wrong"],
           counts["unique", True], counts[("unique", True), "wrong"],
           counts["ambiguous", False], counts["unscannable", False])
    return row, wrong


def table(head, rows) -> str:
    return "\n".join("| " + " | ".join(map(str, cells)) + " |"
                     for cells in (head, ["---"] * len(head), *rows))


def block(name: str, text: str) -> tuple[str, str, str]:
    """The README before, inside and after one measured table."""
    begin, end = f"<!-- {name}:BEGIN -->\n", f"\n<!-- {name}:END -->"
    head, rest = text.split(begin)
    inside, tail = rest.split(end)
    return head + begin, inside, end + tail


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="rewrite the README's tables")
    parser.add_argument("--wrong", action="store_true",
                        help="also print every certificate the scholar contradicts")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    failures = []
    if len(foot_patterns()) != 32:
        failures.append(f"the grammar has {len(foot_patterns())} foot patterns, not 32")
    if (MIN_SYLLABLES, MAX_SYLLABLES) != (12, 17):
        failures.append(f"syllable bounds are {(MIN_SYLLABLES, MAX_SYLLABLES)}, not (12, 17)")

    compared = [(compare(name, file, mode), mode)
                for name, file in SCANNED for mode in SYNIZESIS_MODES]
    text = README.read_text(encoding="utf-8")
    for name, measured in (
        ("MEASURED", table(SAMPLE_HEAD, measure_sample())),
        ("READER", table(SCANNED_HEAD, [row for (row, _), _ in compared])),
    ):
        print(measured + "\n")
        before, documented, after = block(name, text)
        if args.write:
            text = before + measured + after
        elif documented != measured:
            failures.append(f"README table {name} is not the one measured above; it says\n{documented}")
    if args.write:
        README.write_bytes(text.encode("utf-8"))

    if args.wrong:
        for (_, wrong), mode in compared:
            if mode == "minimal":
                print("\n".join(wrong))

    if failures:
        print("VERIFY FAILED")
        for failure in failures:
            print("  - " + failure)
        return 1
    print("VERIFY OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
