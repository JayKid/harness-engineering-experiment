# Weekly Research Digest CLI

Phase-0 build of the target app for initiative 004. Reads a `project-dieci` repo and prints a markdown or JSON digest of resources and initiatives added recently.

> **Humans: don't edit this subtree.** Every hand-edit here counts against the current phase's `interventions` metric and should be logged in [`../capability-gaps.md`](../capability-gaps.md). Fix friction via harness investments in later phases, not direct edits.

## Run

```bash
cd initiatives/004-harness-engineering-experiment/app
python3 -m digest --last-week
python3 -m digest --since 2026-04-01 --tag agents
python3 -m digest --since 2026-04-01 --format json | jq .
python3 -m digest --help
```

Or install as a console script:

```bash
python3 -m pip install -e .
digest --last-week
```

## Test

```bash
python3 -m unittest discover -v tests
```

No external dependencies — Python 3.10+ stdlib only.

## Layout

```
app/
  SPEC.md              # product spec (source of truth for acceptance criteria)
  pyproject.toml       # PEP 621 config, `digest` console script
  digest/
    __init__.py
    __main__.py        # `python -m digest`
    cli.py             # argparse + main()
    parser.py          # frontmatter parser (stdlib only) + iterators
    repo.py            # repo-root auto-discovery
    formatter.py       # markdown + JSON renderers, filters, sorting
  tests/
    fixtures/
      sample_resources.md
      sample_initiative/README.md
    test_parser.py     # 11 tests: parser + repo + CLI integration
```

## Phase-0 decisions log

Decisions the agent made without harness guidance are recorded in [`../metrics/baseline.md`](../metrics/baseline.md). The short version: stdlib-only Python, handwritten YAML parser (scope strictly the shapes templates/*.md produce, loud failures on anything else), 4-file package layout.
