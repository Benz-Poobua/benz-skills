#!/usr/bin/env python3
"""Who depends on a function? Follows the uses through a flat Python package (default folder: src).

    python3 callers.py <repo>/src xcorr.next_pow2

Prints every function that reaches it, with the number of steps, and what a text search for the name gets wrong.
Counts every USE of a name, not only calls (`pool.map(work, ...)` uses `work`). Blind to: names built from strings,
other languages, methods reached through an object, scripts outside the folder. Say so when you quote it.

From sigGP/src/review.py (MIT, Benz Poobua); taught in the CS Book, chapter "Adversarial review".
"""
from __future__ import annotations

import ast
import re
import sys
from collections import defaultdict
from pathlib import Path

DEF = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def call_graph(folder: Path) -> tuple[dict[str, set[str]], dict[str, str]]:
    graph: dict[str, set[str]] = defaultdict(set)
    text: dict[str, str] = {}
    for path in sorted(folder.glob("*.py")):
        source = path.read_text()
        lines, tree, mod, names = source.splitlines(), ast.parse(source), path.stem, {}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                base = node.module or ""
                inside = node.level > 0 or base == folder.name or base.startswith(folder.name + ".")
                source_mod = base.removeprefix(folder.name).lstrip(".")
                for a in node.names if inside else ():
                    names[a.asname or a.name] = f"{source_mod}.{a.name}" if source_mod else a.name
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.startswith(folder.name + "."):
                        names[a.asname or a.name] = a.name.split(".", 1)[1]
        own = {n.name for n in tree.body if isinstance(n, DEF)}
        for fn in (n for n in tree.body if isinstance(n, DEF)):
            key = f"{mod}.{fn.name}"
            graph[key]
            text[key] = "\n".join(lines[fn.lineno - 1:fn.end_lineno])
            for n in ast.walk(fn):
                if isinstance(n, ast.Name) and (n.id in names or n.id in own):
                    graph[key].add(names.get(n.id, f"{mod}.{n.id}"))
                elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in names:
                    graph[key].add(f"{names[n.value.id]}.{n.attr}")
    return graph, text


def callers(graph: dict[str, set[str]], changed: str) -> dict[str, int]:
    found, front, depth = {}, {changed}, 0
    while front:
        depth += 1
        front = {f for f, uses in graph.items() if uses & front and f not in found and f != changed}
        found.update(dict.fromkeys(front, depth))
    return found


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    graph, text = call_graph(Path(sys.argv[1]))
    changed = sys.argv[2]
    if changed not in graph:
        print(f"no function {changed!r}; the form is module.function")
        return 1
    reach = callers(graph, changed)
    word = re.compile(rf"\b{re.escape(changed.split('.')[-1])}\b")
    named = {k for k, t in text.items() if word.search(t)} - {changed}
    for name, depth in sorted(reach.items(), key=lambda kv: (kv[1], kv[0])):
        print(f"{depth}  {name}{'' if name in named else '   (a text search misses it)'}")
    print(f"{len(reach)} functions depend on {changed}; {len(named - set(reach))} more only mention the name")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
