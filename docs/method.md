# Measurement guide

## One file, one controlled comparison

Keep the model, preprocessing, data split, optimizer, training length, global batch and machine fixed. Each run changes the number of processes. Record whether threads per process or total threads are fixed. Report these two studies separately. Run one configuration at a time and vary the order across repeats.

Use a new JSON file following [the example](../examples/demo.json). The reader accepts four fields at the top level.

| Field | Meaning |
| --- | --- |
| origin | synthetic or measured |
| epochs | Positive number of complete passes over the training data |
| updates | Total optimizer steps across the entire run, divisible by epochs |
| runs | An array of numeric summaries, one per seed and worker count |

Each row contains exactly five numbers.

| Field | Unit and meaning |
| --- | --- |
| seed | Integer trial identifier shared across worker counts |
| workers | Number of training processes. Include a one-worker baseline for each seed. |
| train_s | Total elapsed training seconds, including batch preparation and communication |
| sync_s | Mean across workers of their cumulative collective durations in seconds. Zero for the baseline. |
| accuracy_pct | Final test accuracy from 0 to 100, for example 73.6 |

For each epoch, align workers before timing and take the largest elapsed training time across workers. Sum those epoch times. Time blocking collectives separately. A wait inside a collective includes peer delay, so it cannot identify link bandwidth on its own. Exclude setup, evaluation and export from the training timer consistently.

## Reading the output

| Metric | Definition |
| --- | --- |
| Speedup | Baseline time divided by paired run time |
| Efficiency | 100 × speedup divided by worker count |
| Epoch seconds | Training time divided by epochs |
| Sync ms per step | 1,000 × sync seconds divided by updates |
| Sync share | 100 × sync seconds divided by training seconds |
| Accuracy gap | Baseline accuracy minus paired accuracy, in percentage points |

The baseline is paired before aggregation. A speedup below 1 means the parallel run took longer. Report slow trials as well as fast trials. A negative accuracy gap means the parallel configuration scored higher.

## How consistent is the speedup?

Each parallel configuration gets one comparison per seed. An unrounded speedup above 1 counts as faster, exactly 1 counts as tied and below 1 counts as slower. The reference has no comparisons. A ratio of 0.999 appears as 1.00x in the report and still counts as slower.

For example, speedups of 0.8x, 1.2x and 1.5x have a median of 1.2x. Two trials were faster and one was slower. The counts describe the observed trials and do not establish statistical significance.

## Limits

This tool processes aggregates. It cannot infer model equivalence, detect data leakage, identify a bottleneck from elapsed time alone or confirm the hardware used. Check those conditions before interpreting a comparison.
