"""Render only validated numbers and fixed labels. No remote scripts or fonts."""


def comparison_text(row):
    """Use the same comparison labels in the terminal and offline report."""
    if row["workers"] == 1:
        return "Single-worker reference"
    return "{faster} faster / {tied} tied / {slower} slower".format(**row)


def html_report(data, trials, summary):
    source = ("Synthetic example. These numbers are illustrative."
              if data["origin"] == "synthetic" else
              "Measured summaries supplied by the operator.")
    rows = []
    peak = max(row["speedup"] for row in summary)
    for row in summary:
        width = 100 * row["speedup"] / peak
        rows.append(f"""<div class="result">
          <strong>{row['workers']} worker{'s' if row['workers']>1 else ''}</strong>
          <div class="track"><div class="bar" style="width:{width:.2f}%"></div></div>
          <b>{row['speedup']:.2f}×</b>
          <small>{row['low']:.2f}–{row['high']:.2f}×</small>
          <span class="outcomes">{comparison_text(row)}</span></div>""")
    body = []
    for trial in trials:
        body.append(("<tr><td>{seed}</td><td>{workers}</td><td>{train_s:.2f}</td>"
                     "<td>{epoch_s:.2f}</td><td>{speedup:.2f}×</td><td>{efficiency:.1f}%</td>"
                     "<td>{sync_ms:.2f}</td><td>{sync_share:.1f}%</td>"
                     "<td>{accuracy_pct:.2f}%</td><td>{gap:+.2f}</td></tr>").format(**trial))
    return """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CPU scaling | CIFAR-10</title>
<style>
*{box-sizing:border-box}body{font:16px/1.55 system-ui,sans-serif;color:#18364c;margin:0;background:#f3f6f7}
main{max-width:1100px;margin:4vh auto;background:white;padding:clamp(18px,5vw,50px);border-top:7px solid #08766e}
h1{font-size:clamp(26px,5vw,44px);letter-spacing:-.04em;line-height:1.16;margin:12px 0}
h2{font-size:20px;margin:34px 0 4px}p,small{color:#486173}p{margin:6px 0 18px}
.label{font-size:14px;color:#8b430b;background:#fff1d8;display:inline-block;padding:6px 12px}
.result{display:grid;grid-template-columns:100px minmax(50px,1fr) 64px 105px;gap:12px;align-items:center;margin:10px 0}
.outcomes{grid-column:2/-1;margin-top:-9px;font-size:14px;color:#34576b}
.track,.bar{background:#e8f2f4;border-radius:3px;height:19px}.bar{background:#0b8078}
b,small,table{font-variant-numeric:tabular-nums}.scroll{overflow:auto}
table{border-collapse:collapse;text-align:right;width:100%;font-size:14px}
th,td{padding:11px 9px;white-space:nowrap;border-bottom:1px solid #d3e2e6}
th{background:#173850;color:white}tbody tr:nth-child(even){background:#f3f8f8}
@media(max-width:560px){.result{grid-template-columns:85px 1fr 64px}.result small{grid-column:2/4}}
</style><main>""" + f"""
<div class="label">{source}</div><h1>Does more parallelism save time?</h1>
<p>CIFAR-10 · CPU training · {data['epochs']} epochs · {data['updates']:,} updates per run</p>
<h2>Median speedup by worker count</h2>
<p>Each seed is paired with its own single-worker run. The range shows the lowest and highest speedups.
Counts use unrounded speedups, so a displayed 1.00× can still be faster or slower.</p>
{''.join(rows)}
<h2>Paired runs</h2><div class="scroll">
<table aria-label="Performance by run"><thead><tr>
<th>Seed</th><th>Workers</th><th>Train (s)</th><th>Epoch (s)</th><th>Speedup</th>
<th>Efficiency</th><th>Sync (ms/step)</th><th>Sync share</th><th>Accuracy</th><th>Gap (pp)</th>
</tr></thead><tbody>{''.join(body)}</tbody></table></div>
<p>A positive gap means lower test accuracy than the paired baseline. Sync share includes time waiting for peers.</p>
</main></html>"""
