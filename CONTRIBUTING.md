# Working on the project

Use a small branch for one change, for example `feat/paired-summary`, `test/invalid-timings` or `docs/thread-budget`. Link the issue, explain the behaviour change and ask another contributor to review the result.

Run `python -m unittest discover -s tests -v` and check that the example still produces a labelled offline report. Add a regression test for a bug fix. Use synthetic examples only. Keep private files, documents, screenshots, datasets, raw logs, model weights and credentials out of commits and issues.

The ignore rules explicitly allow the project's source paths. Review every staged diff with `git diff --cached`. Add new paths deliberately. Avoid forced additions.
