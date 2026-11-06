"""Print cited line ranges from files in a tree, counting newlines only (as git does).

Usage: python3 -I -B print_lines.py ROOT SPEC...
SPEC is path:start-end or path:line. Lines are cut at 260 characters.
"""
import sys
from pathlib import Path


def main(argv):
    root = Path(argv[0])
    for spec in argv[1:]:
        path, rng = spec.rsplit(":", 1)
        if "-" in rng:
            a, b = (int(x) for x in rng.split("-"))
        else:
            a = b = int(rng)
        data = (root / path).read_bytes().decode("utf-8")
        lines = data.split("\n")
        print("=== " + spec + " (file has " + str(len(lines) - (1 if data.endswith("\n") else 0)) + " lines)")
        for i in range(a, b + 1):
            if i - 1 < len(lines):
                t = lines[i - 1]
                t = t.replace(" ", "<U+2028>")
                print(str(i) + ": " + (t if len(t) <= 260 else t[:260] + " [...]"))
            else:
                print(str(i) + ": <past end>")


main(sys.argv[1:])
