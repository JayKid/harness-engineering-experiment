# CLAUDE.md

LLM-facing quick reference for this repo.

## One-line pitch

The exercised Python CLI (`digest`) and operational record of the April-2026 harness-engineering experiment. Distilled learnings live in [`adobe-rnd/dieci`](https://github.com/adobe-rnd/dieci/tree/main/projects/harness-engineering-experiment).

## File map

| File / Folder | Role |
|---|---|
| `README.md` | Experiment log: hypothesis, phase plan, per-phase log, outcome. Source of truth for *what happened*. |
| `AGENTS.md` | House rules for edits in this repo (hard + soft). |
| `app/` | The exercised CLI. Entry points: [`app/SPEC.md`](app/SPEC.md), [`app/README.md`](app/README.md), [`app/AGENTS.md`](app/AGENTS.md). Has its own governance. |
| `ROADMAP.md` | Frozen feature roadmap F1–F5. Do not extend retroactively. |
| `BIAS_DISCLOSURES.md` | Known confounds (the big one: spec-author was also the implementer). |
| `capability-gaps.md` | 15 per-phase entries logging agent limitations + harness fixes. Append-only. |
| `metrics/baseline.md` | Phase 0 raw numbers. |
| `metrics/phases.md` | Phase-by-phase metric movement. |
| `phase-artifacts/` | Non-doc outputs (e.g., Phase 4 multi-persona review). |
| `resources/`, `initiatives/` | Bundled demo fixtures so the CLI + 66 tests run self-contained. **Not** real research data. |

## Dispatch

- **"What did we learn?"** → [dieci `BLOGPOST.md`](https://github.com/adobe-rnd/dieci/blob/main/projects/harness-engineering-experiment/BLOGPOST.md)
- **"Show me the numbers."** → [`metrics/phases.md`](metrics/phases.md) + [dieci `CASE_STUDY.md`](https://github.com/adobe-rnd/dieci/blob/main/projects/harness-engineering-experiment/CASE_STUDY.md)
- **"How do I adopt this in another repo?"** → [dieci `harness-template/INSTALL.md`](https://github.com/adobe-rnd/dieci/blob/main/projects/harness-engineering-experiment/harness-template/INSTALL.md)
- **"How do I run the CLI locally?"** → [`app/README.md`](app/README.md)
- **"Where did the agent get stuck?"** → [`capability-gaps.md`](capability-gaps.md)

## Running the app

```sh
cd app
python3 -m pip install -e .
make check       # lint + 66 tests; the single blocking gate
```

## Key constraints

- **Root-level research artifacts are frozen** (ROADMAP, BIAS_DISCLOSURES, phase-artifacts, metrics/baseline, metrics/phases, per-phase log entries). Don't retroactively edit.
- **Distilled learnings (case study, deck, blog, harness template) are not here.** They live in dieci. Do not duplicate.
- **`resources/` and `initiatives/` are fixtures, not a research tracker.**
- **`.trace.log` at the repo root is gitignored** and produced by `digest --trace`.
