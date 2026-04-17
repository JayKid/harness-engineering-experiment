#!/usr/bin/env python3
"""Enforce the 3-layer import rule documented in docs/ARCHITECTURE.md.

Rules (see docs/ARCHITECTURE.md §Layer model):
    cli       → may import anything in digest/
    service   → may import only io layer (for dataclass types)
    io        → may not import cli or service

This is a deliberately simple AST-based check, not a pylint plugin. Runs as
a pre-test step. Error messages include remediation guidance so an agent
can act on the failure without re-reading the architecture doc.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
PKG = APP_ROOT / "digest"

# Map each module to its layer.
LAYER: dict[str, str] = {
    "digest.cli": "cli",
    "digest.__main__": "cli",
    "digest.formatter": "service",
    "digest.parser": "io",
    "digest.repo": "io",
    "digest.trace": "io",
    "digest": "cli",   # __init__.py is a shim, treat as cli
}

# Allowed import targets for each layer.
ALLOWED: dict[str, set[str]] = {
    "cli": {"cli", "service", "io"},
    "service": {"io"},
    "io": set(),
}


def module_name_for(path: Path) -> str | None:
    try:
        rel = path.relative_to(APP_ROOT).with_suffix("")
    except ValueError:
        return None
    parts = rel.parts
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    if not parts:
        return None
    return ".".join(parts)


def imports_of(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.level == 0:
                found.append(node.module)
    return found


def check() -> int:
    violations: list[str] = []
    unregistered: list[str] = []
    for py in sorted(PKG.rglob("*.py")):
        mod = module_name_for(py)
        if mod is None:
            continue
        if mod not in LAYER:
            # Phase 5 GC fix: an unknown digest.* module must FAIL the lint,
            # not skip silently. Without this, new modules slip past the layer
            # rules until someone notices their imports are never checked.
            unregistered.append(f"{py.relative_to(APP_ROOT)} → module '{mod}' not in LAYER")
            continue
        my_layer = LAYER[mod]
        for imp in imports_of(py):
            if not imp.startswith("digest"):
                continue
            target_layer = LAYER.get(imp) or LAYER.get(imp.rsplit(".", 1)[0])
            if target_layer is None:
                continue
            if target_layer == my_layer:
                continue
            if target_layer not in ALLOWED[my_layer]:
                violations.append(
                    f"{py.relative_to(APP_ROOT)}: '{mod}' ({my_layer}) imports "
                    f"'{imp}' ({target_layer}) — not allowed."
                )

    if not violations and not unregistered:
        print("lint_layers: ok (all imports respect layer rules)")
        return 0

    print("lint_layers: FAIL", file=sys.stderr)
    for u in unregistered:
        print(f"  [unregistered module] {u}", file=sys.stderr)
    for v in violations:
        print(f"  [violation] {v}", file=sys.stderr)
    print(
        "\nHow to fix:\n"
        "  Unregistered module:\n"
        "  1. Decide which layer this module belongs to (cli/service/io) by\n"
        "     reading app/docs/ARCHITECTURE.md §Layer model.\n"
        "  2. Add an entry to the LAYER dict in scripts/lint_layers.py.\n"
        "  3. Log a ledger entry in docs/DECISION_LEDGER.md justifying the\n"
        "     layer assignment (options considered, why this one).\n"
        "\n"
        "  Violation:\n"
        "  1. Read app/docs/ARCHITECTURE.md §Layer model for the allowed imports.\n"
        "  2. If the import really belongs, move the importing code to a layer\n"
        "     that allows it (usually: move business logic to 'service',\n"
        "     move CLI glue to 'cli').\n"
        "  3. If the import is wrong (e.g. parser calling formatter), invert\n"
        "     the dependency — have the caller pass the needed values in.\n"
        "  4. Never 'fix' this by editing LAYER/ALLOWED in scripts/lint_layers.py\n"
        "     without first updating docs/ARCHITECTURE.md AND logging a ledger\n"
        "     entry in docs/DECISION_LEDGER.md explaining the new layering.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(check())
