#!/usr/bin/env python3
"""Do the tests notice? Changes one operator or constant of a module at a time and runs the tests on each change.

    python3 mutate.py <repo> src/sortnet.py [--lines 20:60] [--max 40] -- <python> -m pytest -q -x tests/test_x.py

Works in a temporary copy: the module's top folder and tests/ are copied, everything else is linked, so the repository is
never written. READ THE SURVIVORS, not the score: some mutants change no result (a block size of 65 instead of 64).

From sigGP/src/mutate.py (MIT, Benz Poobua); taught in the CS Book, chapter "Adversarial review".
"""
from __future__ import annotations

import argparse
import ast
import copy
import os
import random
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator
from pathlib import Path

SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult, ast.FloorDiv: ast.Mult,
        ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq}


def changes(node: ast.AST) -> Iterator[Callable[[ast.AST], None]]:
    if isinstance(node, (ast.BinOp, ast.AugAssign)) and type(node.op) in SWAP:
        yield lambda n: setattr(n, "op", SWAP[type(n.op)]())
    elif isinstance(node, ast.Compare) and type(node.ops[0]) in SWAP:
        yield lambda n: n.ops.__setitem__(0, SWAP[type(n.ops[0])]())
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        yield lambda n: setattr(n, "op", ast.UAdd())
    elif isinstance(node, ast.Constant) and isinstance(node.value, bool):
        yield lambda n: setattr(n, "value", not n.value)
    elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        yield lambda n: setattr(n, "value", n.value + 1)


def mutants(source: str, first: int, last: int) -> list[tuple[str, str]]:
    tree, out = ast.parse(source), []
    for k, node in enumerate(ast.walk(tree)):
        if not first <= getattr(node, "lineno", -1) <= last:
            continue
        for change in changes(node):
            other = copy.deepcopy(tree)
            target = next(n for i, n in enumerate(ast.walk(other)) if i == k)
            was = ast.unparse(target)
            change(target)
            out.append((f"line {node.lineno}: {was}  ->  {ast.unparse(target)}", ast.unparse(other)))
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("repo", type=Path)
    p.add_argument("module", type=Path, help="path inside the repository")
    p.add_argument("--lines", default="1:1000000000")
    p.add_argument("--max", type=int, default=40, help="a random sample of this size (seed 0)")
    p.add_argument("--timeout", type=float, default=120, help="seconds per run; a mutant that hangs counts as noticed")
    p.add_argument("command", nargs="+", help="the test command, after --")
    a = p.parse_args()
    repo = a.repo.resolve()
    source = (repo / a.module).read_text()
    first, last = (int(v) for v in a.lines.split(":"))
    todo = mutants(source, first, last)
    total = len(todo)
    if total > a.max:
        todo = random.Random(0).sample(todo, a.max)

    with tempfile.TemporaryDirectory() as d:
        work = Path(d) / repo.name
        work.mkdir()
        copied = {a.module.parts[0], "tests"}
        for item in repo.iterdir():
            if item.name in copied:
                (shutil.copytree if item.is_dir() else shutil.copy2)(item, work / item.name)
            elif item.name != ".git":
                (work / item.name).symlink_to(item)
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

        def noticed() -> bool:
            try:
                run = subprocess.run(a.command, cwd=work, env=env, capture_output=True, timeout=a.timeout, check=False)
                return run.returncode != 0
            except subprocess.TimeoutExpired:
                return True

        if noticed():
            print("the tests fail on the unchanged module in the copy: nothing to measure")
            return 1
        alive = []
        for what, text in todo:
            (work / a.module).write_text(text)
            if not noticed():
                alive.append(what)
    print(f"{len(todo) - len(alive)} of {len(todo)} mutants noticed ({total} possible); survivors:")
    print("\n".join(alive) or "(none)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
