Fix: Unescape CSV seed `csv_settings` string literals

What I changed

- Fixed `CsvSettings` string validator in `sqlmesh/core/model/seed.py` so that
  sqlglot string literals like "\\t", "\\n", "\\\\" are converted to
  their actual characters before being passed to `pandas.read_csv`.

Why

- Previously the code returned the raw sqlglot literal (e.g. "\\t"), so a
  tab delimiter specified as `delimiter='\\t'` was not recognized by the CSV
  parser. This caused tab-separated seed files to be parsed incorrectly.

How it was fixed

- The `_str_validator` now unescapes Python-style backslash sequences using
  the `unicode_escape` codec. The change is defensive: if unescaping fails we
  fall back to the raw literal.

How to verify

- Run the provided test that demonstrates the bug:

  ```bash
  python testcase/test_tab_delimiter_seed.py
  ```

- All assertions in that test should pass.

Notes

- The change is limited to validating and normalizing CSV-related string
  settings (delimiter, quotechar, escapechar, lineterminator, encoding).
- This keeps behavior transparent for other settings while ensuring escape
  sequences behave as users expect.
