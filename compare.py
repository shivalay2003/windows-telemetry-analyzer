"""Compare two telemetry runs: python compare.py before.csv after.csv"""
import sys

from analyzer import compare, load, summarize

if len(sys.argv) != 3:
    sys.exit("Usage: python compare.py before.csv after.csv")

before, after = load(sys.argv[1]), load(sys.argv[2])
print("BEFORE:", summarize(before))
print("AFTER: ", summarize(after))
c = compare(before, after)
print(f"Average CPU change:    {c['cpu_change_pct']}%  (negative = improvement)")
print(f"Average memory change: {c['mem_change_pct']}%  (negative = improvement)")
