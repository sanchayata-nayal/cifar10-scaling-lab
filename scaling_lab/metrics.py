"""Validate one fixed-workload experiment and compute paired metrics."""

from collections import defaultdict
from math import isfinite
from statistics import median

FIELDS = {"seed", "workers", "train_s", "sync_s", "accuracy_pct"}


def _number(value):
    return type(value) in (int, float) and isfinite(value)


def compare(data):
    """Return one row per trial. Require a common set of seeds across sizes."""
    if type(data) is not dict or set(data) != {"origin", "epochs", "updates", "runs"}:
        raise ValueError("Expected origin, epochs, updates and runs only")
    if data["origin"] not in ("synthetic", "measured"):
        raise ValueError("Declare synthetic or measured data")
    epochs, steps = data["epochs"], data["updates"]
    if any(type(v) is not int or v <= 0 for v in (epochs, steps)) or steps % epochs:
        raise ValueError("Use positive epochs and a whole number of updates per epoch")
    if not isinstance(data["runs"], list) or not data["runs"]:
        raise ValueError("Provide at least one pair of runs")

    pairs = defaultdict(dict)
    for i, row in enumerate(data["runs"], 1):
        if type(row) is not dict or set(row) != FIELDS:
            raise ValueError(f"Run {i} has missing or extra fields")
        seed, n = row["seed"], row["workers"]
        if type(seed) is not int or type(n) is not int or n < 1:
            raise ValueError(f"Run {i} needs an integer seed and positive worker count")
        if n in pairs[seed]:
            raise ValueError(f"Duplicate seed {seed} and worker count {n}")
        t, c, a = row["train_s"], row["sync_s"], row["accuracy_pct"]
        if not all(_number(x) for x in (t, c, a)):
            raise ValueError(f"Non-finite or non-numeric values in run {i}")
        if t <= 0 or not 0 <= c <= t or not 0 <= a <= 100:
            raise ValueError(f"Invalid timing or accuracy in run {i}")
        if n == 1 and c != 0:
            raise ValueError("The single-worker reference must have zero collective time")
        pairs[seed][n] = row

    counts = set().union(*(p.keys() for p in pairs.values()))
    if 1 not in counts or len(counts) < 2:
        raise ValueError("Include one worker and a parallel configuration")
    result = []
    for seed in sorted(pairs):
        group = pairs[seed]
        if set(group) != counts:
            raise ValueError(f"Unmatched worker counts for seed {seed}")
        for n, trial in sorted(group.items()):
            ref = group[1]
            factor = ref["train_s"] / trial["train_s"]
            result.append(dict(
                **trial, speedup=factor, efficiency=100 * factor / n,
                epoch_s=trial["train_s"] / epochs,
                sync_ms=1000 * trial["sync_s"] / steps,
                sync_share=100 * trial["sync_s"] / trial["train_s"],
                gap=ref["accuracy_pct"] - trial["accuracy_pct"],
            ))
    return result


def summarize(trials):
    """Aggregate ratios only after matching each parallel run to its own baseline."""
    groups = defaultdict(list)
    for row in trials:
        groups[row["workers"]].append(row)
    result = []
    for n, group in sorted(groups.items()):
        keys = set(group[0]) - {"seed", "workers"}
        stats = {k: median(t[k] for t in group) for k in keys}
        speeds = [t["speedup"] for t in group]
        # Only parallel configurations count as comparisons. Round at display time.
        comparisons = speeds if n != 1 else []
        result.append(dict(workers=n, trials=len(group), low=min(speeds),
                           high=max(speeds),
                           faster=sum(x > 1 for x in comparisons),
                           tied=sum(x == 1 for x in comparisons),
                           slower=sum(x < 1 for x in comparisons), **stats))
    return result
