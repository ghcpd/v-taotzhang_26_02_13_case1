# Fix for Tab Delimiter in Seed File CSV Settings

## Problem

When specifying escape sequences like `\t` (tab), `\n` (newline), or `\\` (backslash) in seed file `csv_settings`, they were not being properly converted to their actual character representations. Instead, the literal string `'\t'` was being passed to pandas' `read_csv` function, which interpreted it as two separate characters (`\` and `t`) rather than a single tab character.

This caused tab-delimited CSV files to fail parsing when specified with `delimiter='\t'` in the model definition.

## Root Cause

The issue was in the `_str_validator` method of the `CsvSettings` class in `sqlmesh/core/model/seed.py`. When SQLGlot parsed string literals from the model definition (like `delimiter='\t'`), it created `exp.Literal` objects with the escaped string value (`'\\t'`). The validator was simply returning `v.this` without unescaping the escape sequences.

## Solution

Modified the `_str_validator` method to use SQLGlot's `UNESCAPED_SEQUENCES` dictionary to properly unescape common escape sequences:

- `\t` → tab character
- `\n` → newline character  
- `\\` → backslash character
- And other standard escape sequences

### Changes Made

1. **Added import**: Imported `UNESCAPED_SEQUENCES` from `sqlglot.dialects.dialect`

2. **Updated `_str_validator` method**: Changed the method to look up the string value in `UNESCAPED_SEQUENCES` and return the unescaped character if found, otherwise return the original value.

### Code Changes

```python
# Before
@field_validator(...)
def _str_validator(cls, v: t.Any) -> t.Optional[str]:
    if v is None or not isinstance(v, exp.Expression):
        return v
    return v.this

# After  
@field_validator(...)
def _str_validator(cls, v: t.Any) -> t.Optional[str]:
    if v is None or not isinstance(v, exp.Expression):
        return v
    result = v.this
    return UNESCAPED_SEQUENCES.get(result, result)
```

## Testing

- The provided test script `test_tab_delimiter_seed.py` now passes
- All existing tests continue to pass, including `test_seed_csv_settings`
- Verified that escape sequences `\t`, `\n`, and `\\` are properly handled

## Impact

This fix enables users to specify escape sequences in CSV settings for seed models, making it possible to work with tab-delimited files and other special characters in delimiters and other CSV parameters.</content>
<parameter name="filePath">c:\Users\v-taotzhang\26_02_13\Bugbash_workflow\grok-fast\README.md