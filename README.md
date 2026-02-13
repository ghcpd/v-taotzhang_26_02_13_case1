# Fix: Tab Delimiter in `csv_settings` for Seeds

## What was wrong
- `CsvSettings._str_validator` returned `Expression.this` directly.
- When `csv_settings` were parsed from SQL, escaped literals like `\t`, `\n`, and `\\` were **not** unescaped.
- Result: `pandas.read_csv` saw the delimiter as the two-character string `"\\t"` instead of an actual tab, breaking tab-delimited seeds.

## What I changed
- Added unescaping logic that leverages `sqlglot.dialects.dialect.UNESCAPED_SEQUENCES` and a small fallback to Python’s `unicode_escape` decoding.
- The unescaping runs only when values come in as `sqlglot` expressions (the parse-time path).
- Added tests to verify both the validator behavior and end-to-end parsing of tab-delimited content.

### Files touched
- `basecode/sqlmesh/core/model/seed.py`
  - Import `UNESCAPED_SEQUENCES`.
  - Added `_unescape_csv_setting` helper and updated `_str_validator` to unescape expressions.
- `basecode/tests/core/test_seed.py`
  - New test `test_csv_settings_unescapes_expressions` covering `\t`, `\n`, and `\\` plus reading a tab-delimited seed.
- `basecode/tests/core/test_model.py`
  - Extended `test_seed_csv_settings` to include `delimiter='\\t'` in the model DSL and assert it unescapes to an actual tab.
- `testcase/test_tab_delimiter_seed.py`
  - Existing reproduction script now passes.

## How to run the tests
> `pytest` assumes dependencies are installed; if you’re running locally, install minimal deps first.

1. ✅ Quick reproduction script (no extra deps beyond `pandas` + `sqlglot`):
   ```bash
   python testcase/test_tab_delimiter_seed.py
   ```

2. ✅ Targeted unit tests (run from the `basecode` directory so relative fixtures resolve):
   ```bash
   cd basecode
   pytest tests/core/test_seed.py::test_csv_settings_unescapes_expressions \
          tests/core/test_model.py::test_seed_csv_settings
   ```

### Dependency tips
- `sqlglot==24.0.3` is required for `sqlglot.optimizer.normalize_identifiers` and `UNESCAPED_SEQUENCES`.
- To avoid the optional Rust dependency (`sqlglot[rs]`), install plain `sqlglot` first, then install the project with `--no-deps`:
  ```bash
  pip install sqlglot==24.0.3
  pip install -e basecode --no-deps
  ```

## Why this approach
- Using `UNESCAPED_SEQUENCES` keeps behavior aligned with sqlglot’s own string handling.
- We preserve backward compatibility for already-unescaped strings and non-expression inputs.
- Tests cover both the validator-level mapping and the full seed-reading flow to prevent regressions.

## Result
- Escaped delimiters like `\t` now become actual tab characters before hitting `pandas.read_csv`.
- Repro script and added unit tests pass.
