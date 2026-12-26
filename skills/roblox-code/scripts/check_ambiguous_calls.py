#!/usr/bin/env python3
"""Find Luau lines that start with "(" right after a statement that ends in a value: Luau parses
them as a CALL of that value, not as a new statement.

DEFECT IT EXISTS FOR (2026-10-08, a live game's travel system): the code was

    lastTravel[player] = now
    (char :: Model):PivotTo(cf)

which Luau reads as `lastTravel[player] = now(char :: Model):PivotTo(cf)`, a runtime error
("attempt to call a number value"). rojo build, selene, stylua and 31 lune specs all passed, and
stylua then JOINED the two lines, hiding it further. Only a playtest found it. Fix the source by
binding a local (`local model = char :: Model; model:PivotTo(cf)`) or with a leading ";".

    check_ambiguous_calls.py [src_dir ...]      # exit 1 on any finding
    check_ambiguous_calls.py --self-test
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

# a previous line ending like this opens a new statement or continues an expression: safe
SAFE_END = re.compile(
    r"(\bthen|\bdo|\belse|\bend|\bwhile|\bif|\belseif|\buntil|\brepeat|\breturn|\band|\bor|\bnot|\bin|[=(,{\[+\-*/%^.<>~]|\.\.|function\s*\([^)]*\))\s*$"
)


def scan(text: str, name: str) -> list[str]:
    out, prev = [], ""
    # Match the Luau long-comment delimiter including optional equal signs.
    closing = None
    for i, raw in enumerate(text.splitlines(), 1):
        if closing:
            if closing not in raw:
                continue
            raw = raw.split(closing, 1)[1]
            closing = None
        prefix, sep, tail = raw.partition("--")
        opening = re.match(r"\[(=*)\[", tail)
        if sep and opening and not prefix.strip():
            closing = "]" + opening[1] + "]"
            if closing not in tail:
                continue
            prefix = tail.split(closing, 1)[1]
            closing = None
        line = prefix.rstrip()
        s = line.strip()
        if not s:
            continue
        if (
            s.startswith("(")
            and prev
            and not SAFE_END.search(prev)
            and not prev.endswith(";")
        ):
            out.append(f"{name}:{i}: possible ambiguous Luau call")
        prev = s
    return out


def self_test() -> int:
    bad = "local t = {}\nt.x = now\n(char :: Model):PivotTo(cf)\n"
    good = "if back then\n\t(char :: Model):PivotTo(back)\nend\nlocal m = char :: Model\nm:PivotTo(cf)\n"
    ok = bool(scan(bad, "bad")) and not scan(good, "good")
    print("self-test", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    roots = [Path(a) for a in sys.argv[1:]] or [Path("src")]
    found = []
    checked = 0
    for root in roots:
        if root.is_symlink() or not root.is_dir():
            return 2
        for f in sorted(root.rglob("*.luau")):
            if f.is_symlink() or not f.is_file():
                continue
            checked += 1
            found += scan(f.read_text(encoding="utf-8", errors="replace"), str(f))
    if not checked:
        return 2
    print(f"{checked} files checked")
    for x in found:
        print(x)
    print(f"{len(found)} ambiguous call(s)")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
