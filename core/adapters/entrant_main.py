"""Executed only INSIDE the isolated interpreter. Receive source over the pipe."""
import ast
import bisect
import collections
import functools
import heapq
import itertools
import json
import math
import operator
import random
import statistics
import sys

ALLOWED = {"math", "json", "sys", "collections", "itertools", "functools",
           "heapq", "bisect", "random", "statistics", "operator"}
DENY = {"open", "exec", "compile", "eval", "input", "globals", "locals", "vars",
        "getattr", "setattr", "delattr", "help", "breakpoint", "memoryview", "SystemRandom"}


def check(source):
    tree = ast.parse(source, "bot.py")
    if len(list(ast.walk(tree))) > 24000:
        raise ValueError("代码结构过大")
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module]
            if (getattr(n, "level", 0) or any(m not in ALLOWED for m in names)
                    or any(a.name.startswith("_") or a.name in DENY or a.name=="*" for a in n.names)):
                raise ValueError(f"第 {n.lineno} 行禁止导入该模块或成员")
        if isinstance(n, (ast.Name, ast.Attribute)):
            key = n.id if isinstance(n, ast.Name) else n.attr
            if key in DENY or (key.startswith("__") and key not in ("__name__", "__init__")):
                raise ValueError(f"第 {n.lineno} 行不允许使用 {key}")
    return compile(tree, "bot.py", "exec")


def run():
    try:
        entry = check(json.loads(sys.stdin.readline()))
    except (ValueError, SyntaxError, RecursionError) as exc:
        print("CHECK", str(exc).replace("\n"," ")[:160], flush=True)
        return

    def audit(event, args):
        if event in ("open", "import", "compile", "code.__new__", "function.__new__") or (
                event == "exec" and args[0] is not entry) or event.startswith((
                "os.", "socket.", "subprocess.", "ctypes.", "winreg.", "sys.")):
            raise PermissionError(event)

    random.seed(0)
    sys.addaudithook(audit)
    scope = {"__name__": "__main__"}
    exec(entry, scope)


if __name__ == "__main__":
    run()
