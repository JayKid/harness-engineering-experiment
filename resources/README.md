# Example resources

Sample resource index used to exercise the `digest` CLI in this self-contained project. This is **demo data**, not a curated list — it exists only so `make test` and the CLI can run here without external dependencies.

Each `*.md` file contains one or more `---`-delimited YAML frontmatter blocks followed by a short takeaway. See [`app/SPEC.md`](../app/SPEC.md) for the parser's exact expectations.

| File | Focus |
|---|---|
| [`ai-agents.md`](./ai-agents.md) | Autonomous coding agents (Cursor, Claude Code, Codex CLI) |
| [`testing-tools.md`](./testing-tools.md) | AI-assisted testing and visual-regression agents |
| [`mcp-ecosystem.md`](./mcp-ecosystem.md) | Model Context Protocol servers and tooling |
| [`prompting.md`](./prompting.md) | Context / prompt engineering |
