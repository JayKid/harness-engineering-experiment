"""Structured tracing (F3).

A Tracer writes JSON-lines to a caller-provided stream. When disabled, every
`emit()` is a no-op — zero allocations, zero formatting.

Layer: IO. Service code accepts an optional Tracer argument but never creates
one. CLI creates and owns the Tracer instance.
"""
from __future__ import annotations

import json
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import IO, Iterator


class Tracer:
    __slots__ = ("enabled", "_stream")

    def __init__(self, enabled: bool = False, stream: IO[str] | None = None) -> None:
        self.enabled = enabled
        self._stream = stream if stream is not None else sys.stderr

    def emit(self, event: str, **fields: object) -> None:
        if not self.enabled:
            return
        record = {
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{datetime.now(timezone.utc).microsecond // 1000:03d}Z",
            "event": event,
        }
        record.update(fields)
        self._stream.write(json.dumps(record) + "\n")
        self._stream.flush()

    @contextmanager
    def time_block(self, event: str, **fields: object) -> Iterator[dict]:
        """Context manager that emits a '{event}.ok' record with duration_ms on exit.

        On exception, emits '{event}.error' with the stringified error. Re-raises.
        """
        start = time.perf_counter()
        emit_fields: dict[str, object] = dict(fields)
        try:
            yield emit_fields
        except Exception as e:
            duration_ms = int((time.perf_counter() - start) * 1000)
            self.emit(f"{event}.error", duration_ms=duration_ms, error=str(e), **emit_fields)
            raise
        duration_ms = int((time.perf_counter() - start) * 1000)
        self.emit(f"{event}.ok", duration_ms=duration_ms, **emit_fields)
