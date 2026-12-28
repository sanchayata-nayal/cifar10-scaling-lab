# CIFAR-10 Scaling Lab

How much training time does an extra CPU worker actually save? This small Python tool compares matched training summaries and turns them into an offline HTML report. It highlights cases where more workers spend longer waiting to exchange gradients.

**Example data are synthetic.** The project currently demonstrates the reporting workflow. It makes no claim about measured training speed or accuracy.

## Run it in a minute

Use Python 3.10 or newer. Everything uses the standard library. From this directory run

```powershell
python -m unittest discover -s tests -v
python -m scaling_lab examples/demo.json --html build/demo.html
```

Open `build/demo.html` in a browser. Pick a different output name to keep several reports. The tool refuses to overwrite an existing file. Omit `--html` for a console summary.

## What the demo illustrates

Across the three invented seed pairs, the median two-worker speedup rounds to 1.52×. The four-worker example shows a larger synchronization share and finishes more slowly than two workers. Use this example to check the arithmetic or try a different scaling scenario locally.

## How it works

1. Validate each timing, accuracy and worker count. Reject missing or duplicate seed pairs.
2. Match each configuration to its own single-worker baseline before computing speedup.
3. Show the median and range of the paired speedups. Count how often each configuration was faster, tied or slower than its paired baseline.
4. Report time, efficiency, communication and accuracy for each run. The terminal and offline report use the same comparisons.

See [the measurement guide](docs/method.md) for the schema, formulas, timing boundaries and interpretation.

## Project layout

| Path | Purpose |
| --- | --- |
| `scaling_lab/metrics.py` | Input validation, paired metrics and aggregation |
| `scaling_lab/report.py` | Standalone HTML report with a comparison chart |
| `scaling_lab/__main__.py` | Command line interface |
| `examples/demo.json` | Three synthetic trials at each of three worker counts |
| `tests/test_metrics.py` | Regression checks for valid and invalid inputs |
| `docs/method.md` | Measurement and comparison conventions |

## Using a different input

Create a local file under `local/` using the exact example schema. Use only numbers you are authorized to process. Keep local results and reports out of version control. Use one input per host and training recipe. Set `origin` to `measured` only for observed data. The program cannot verify data provenance.

## Next experiments

- Compare resource scaling with a fixed total thread budget.
- Add a time-to-accuracy view using a separate, validated series of checkpoints.
- Explore whether synchronization time tracks imbalance across workers.

See [contribution guidelines](CONTRIBUTING.md) before making a pull request.
