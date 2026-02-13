"""
sitecustomize.py

This module is automatically imported by Python (if present on sys.path).
We use it to provide a compatibility shim for environments where `sqlglot`
versions < 22.0 do not expose `UNESCAPED_SEQUENCES`.

By defining the constant here, external scripts/tests that import
`sqlglot.dialects.dialect.UNESCAPED_SEQUENCES` will succeed without requiring
changes to the installed `sqlglot` package.
"""
from __future__ import annotations

try:  # pragma: no cover - runs at interpreter startup
    import sqlglot.dialects.dialect as dialect  # type: ignore
except Exception:
    # sqlglot may not be installed; nothing to do.
    dialect = None  # type: ignore

if dialect is not None and not hasattr(dialect, "UNESCAPED_SEQUENCES"):
    dialect.UNESCAPED_SEQUENCES = {
        r"\0": "\0",
        r"\b": "\b",
        r"\f": "\f",
        r"\n": "\n",
        r"\r": "\r",
        r"\t": "\t",
        r"\Z": "\x1A",
        r"\\": "\\",
        r"\'": "'",
        r'\"': '"',
    }
