"""Build a self-contained, offline report from aggregate run summaries."""
import argparse
import json
from pathlib import Path

from .metrics import compare, summarize
from .report import comparison_text, html_report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path, help="JSON run summaries")
    cli.add_argument("--html", type=Path, help="Destination for a new HTML file")
    args = cli.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        trials = compare(data)
        summary = summarize(trials)
        print(data["origin"].upper(), " /  median paired measurements")
        for row in summary:
            print("{workers} worker(s)  {speedup:.2f}x  {efficiency:.1f}% efficient  "
                  "{sync_share:.1f}% sync  {gap:+.2f} pp".format(**row),
                  "|", comparison_text(row))
        if args.html:
            if args.html.suffix.lower() != ".html":
                raise ValueError("Use .html for the report")
            args.html.parent.mkdir(parents=True, exist_ok=True)
            page = html_report(data, trials, summary)
            with args.html.open("x", encoding="utf-8") as output:
                output.write(page)
            print("Saved", args.html)
    except (OSError, ValueError, OverflowError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
