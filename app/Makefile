PY := python3
CURRENT_PHASE ?= 99

.PHONY: help lint test check verify

help:
	@echo "targets:"
	@echo "  lint     - run layer + ledger lints"
	@echo "  test     - run unittest suite"
	@echo "  check    - lint + test"
	@echo "  verify   - like check, but expected-fail commands don't bubble up"

lint:
	@$(PY) scripts/lint_layers.py
	@CURRENT_PHASE=$(CURRENT_PHASE) $(PY) scripts/lint_ledger.py

test:
	@$(PY) -m unittest discover -v tests

check: lint test

# Wraps expected-fail verification commands so & && chains in docs don't
# trip on e.g. "argparse exits 2 on mutex". Addresses capability-gap
# "Expected-fail commands poison && chains" from Phase 0.
verify:
	@$(PY) scripts/lint_layers.py
	@CURRENT_PHASE=$(CURRENT_PHASE) $(PY) scripts/lint_ledger.py
	@$(PY) -m unittest discover tests > /dev/null && echo "tests: ok"
	@if $(PY) -m digest --since 2026-04-01 --last-week 2>/dev/null; then \
		echo "mutex check FAILED (command should have exited non-zero)" >&2; \
		exit 1; \
	else \
		echo "mutex check: ok (exited non-zero as expected)"; \
	fi
