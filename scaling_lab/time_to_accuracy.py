"""Compare the first recorded checkpoint that reaches an accuracy target."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import NamedTuple


class Hit(NamedTuple):
    epoch: int
    seconds: float


def number(value: object, label: str) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"{label} must be numeric")
    try:
        result = float(value)
    except OverflowError as exc:
        raise ValueError(f"{label} is too large") from exc
    if not math.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def percent(value: object) -> float:
    value = number(value, "accuracy")
    if not 0 <= value <= 100:
        raise ValueError("accuracy must be in [0, 100]")
    return value


def first_hit(points: list, target: float) -> Hit | None:
    """Each point represents one epoch. Validate the entire trace, even after a hit."""
    target = percent(target)
    if not isinstance(points, list) or not points:
        raise ValueError("expected at least one checkpoint")
    hit, previous = None, 0.0
    for epoch, point in enumerate(points, 1):
        if not isinstance(point, list) or len(point) != 2:
            raise ValueError("expected [cumulative training seconds, accuracy percent]")
        elapsed = number(point[0], "time")
        accuracy = percent(point[1])
        if elapsed <= previous:
            raise ValueError("times must be positive and strictly increasing")
        if hit is None and accuracy >= target:
            hit = Hit(epoch, elapsed)
        previous = elapsed
    return hit


def compare(data: dict, target: float) -> str:
    """Require exactly one complete trace for each seed and worker count."""
    target = percent(target)
    if not isinstance(data, dict) or data.get("origin") not in ("synthetic", "measured"):
        raise ValueError("origin must be synthetic or measured")
    epochs, runs = data.get("epochs"), data.get("runs")
    if type(epochs) is not int or epochs <= 0 or not isinstance(runs, list) or not runs:
        raise ValueError("provide a positive epoch count and a nonempty runs list")
    hits = {}
    for row in runs:
        if not isinstance(row, dict):
            raise ValueError("expected a run object")
        seed, workers, trace = row.get("seed"), row.get("workers"), row.get("checkpoints")
        if type(seed) is not int or type(workers) is not int or workers < 1:
            raise ValueError("use integer seeds and positive integer worker counts")
        key = seed, workers
        if key in hits:
            raise ValueError(f"duplicate run {key}")
        if not isinstance(trace, list) or len(trace) != epochs:
            raise ValueError(f"expected {epochs} checkpoints for {key}")
        hits[key] = first_hit(trace, target)

    seeds = sorted({s for s, _ in hits})
    counts = sorted({w for _, w in hits})
    if counts[0] != 1 or len(counts) < 2:
        raise ValueError("need one worker and a higher worker count")
    if len(hits) != len(seeds) * len(counts):
        raise ValueError("match all seeds across worker counts")

    def label(hit: Hit | None) -> str:
        return "not reached" if hit is None else f"{hit.seconds:.2f}s (epoch {hit.epoch})"

    lines = [f"{data['origin'].upper()} | first recorded accuracy >= {target:g}%"]
    for count in counts[1:]:
        comparable = faster = tied = 0
        lines.append(f"1 vs {count} workers | {epochs} checkpoints each")
        for seed in seeds:
            base, other = hits[seed, 1], hits[seed, count]
            if base is None or other is None:
                result = "unpaired at target"
            else:
                comparable += 1
                faster += other.seconds < base.seconds
                tied += other.seconds == base.seconds
                result = f"{base.seconds / other.seconds:.3f}x"
            lines.append(f"seed {seed} | {label(base)} vs {label(other)} | {result}")
        lines.append(f"{comparable}/{len(seeds)} comparable | {faster} faster | "
                     f"{tied} tied | {comparable - faster - tied} slower")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--target", type=float, required=True, help="accuracy in percent")
    args = parser.parse_args()
    try:
        print(compare(json.loads(args.input.read_text(encoding="utf-8-sig")), args.target))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
