"""Run one candidate function against trusted cases in a separate process.

Started by app.repair with `python -I -S`, an empty environment, a temporary
working directory and a timeout. It reads JSON from stdin and prints JSON. The
candidate has no import machinery and only a few pure builtins. This limits
accidents and simple abuse; it is not an operating-system security boundary.
"""

import json
import sys

SAFE = {
    name: __builtins__[name]
    if isinstance(__builtins__, dict)
    else getattr(__builtins__, name)
    for name in (
        "abs",
        "all",
        "any",
        "bool",
        "dict",
        "enumerate",
        "float",
        "int",
        "isinstance",
        "len",
        "list",
        "max",
        "min",
        "range",
        "reversed",
        "round",
        "set",
        "sorted",
        "str",
        "sum",
        "tuple",
        "zip",
        "ValueError",
        "KeyError",
        "TypeError",
    )
}


def main() -> None:
    request = json.loads(sys.stdin.read())
    sys.setrecursionlimit(200)
    scope = {"__builtins__": SAFE}
    exec(compile(request["source"], "<candidate>", "exec"), scope)  # noqa: S102  # nosec B102
    function = scope[request["name"]]
    results = []
    for case in request["cases"]:
        rows = [tuple(row) for row in case["rows"]]
        try:
            actual = function(rows)
            error = ""
        except Exception as exc:  # noqa: BLE001 - report candidate failures as data
            actual, error = None, f"{type(exc).__name__}: {str(exc)[:200]}"
        results.append(
            {
                "name": case["name"],
                "rows": case["rows"],
                "expected": case["expected"],
                "actual": actual,
                "error": error,
                "passed": not error and actual == case["expected"],
            }
        )
    print(json.dumps(results))


if __name__ == "__main__":
    main()
