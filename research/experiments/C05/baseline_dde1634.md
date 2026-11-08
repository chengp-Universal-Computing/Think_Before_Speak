# Baseline at dde1634 (Cycle 05 preflight)

Commands, run in /Users/user/Think_Before_Speak on branch dev/tbs-stabilization-cycle-05 (HEAD dde1634e4fcc475633b67e9d1c84547c909153c1, clean tree):

    python3 -m unittest discover -s tests -t .
    python3 -m gates check

Started: 2026-11-06T04:37:20Z. Finished: 2026-11-06T04:45:00Z. git status --short after both: (empty).
Python: Python 3.14.10.

## unittest (last lines)

```
Ran 1385 tests in 229.892s

OK (skipped=1)
UNITTEST_EXIT=0
```

## gates check (full JSON)

```
{
  "passed": true,
  "results": [
    {
      "name": "evaluator_integrity",
      "passed": true,
      "detail": "protected files match pin",
      "data": {
        "changed": []
      }
    },
    {
      "name": "no_secrets",
      "passed": true,
      "detail": "clean",
      "data": {
        "hits": []
      }
    },
    {
      "name": "file_size",
      "passed": true,
      "detail": "ok",
      "data": {
        "large": []
      }
    },
    {
      "name": "unit_tests",
      "passed": true,
      "detail": "Ran 1385 tests in 228.772s |  | OK (skipped=1)",
      "data": {
        "ran": 1385,
        "returncode": 0
      }
    },
    {
      "name": "benchmark_non_regression",
      "passed": true,
      "detail": "f1=0.9388 champion=0.9388",
      "data": {
        "benchmark": "elicitation_v1",
        "items": 32,
        "tp": 23,
        "fp": 1,
        "fn": 2,
        "precision": 0.9583,
        "recall": 0.92,
        "f1": 0.9388,
        "readiness_accuracy": 0.9375
      }
    }
  ]
}
GATES_EXIT=0
```
