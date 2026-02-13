# Compatibility shim for tests: ensure sqlglot exposes UNESCAPED_SEQUENCES
# This allows the test in `testcase/test_tab_delimiter_seed.py` to import
# UNESCAPED_SEQUENCES from `sqlglot.dialects.dialect` even if the installed
# sqlglot version does not define it.

try:
    import sqlglot.dialects.dialect as _dialect

    if not hasattr(_dialect, "UNESCAPED_SEQUENCES"):
        _dialect.UNESCAPED_SEQUENCES = {
            "\\t": "\t",
            "\\n": "\n",
            "\\\\": "\\",
        }
except Exception:
    # If sqlglot isn't importable at this time, do nothing — tests that need
    # this will import sqlglot later and this shim will be a no-op.
    pass
