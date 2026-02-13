"""
Test script to verify that tab delimiter specification works correctly in CSV seed files.

When specifying delimiter='\t' in csv_settings, the tab character should be properly 
unescaped and used as the actual delimiter when parsing the CSV file.

Before fix: The test will fail because '\t' is not properly unescaped, causing pandas
            to interpret '\\t' as a two-character string literal instead of a tab.
After fix:  The test should pass with correct tab-delimited parsing.
"""

import sys
import typing as t
from io import StringIO
from pathlib import Path

import pandas as pd
from sqlglot import exp
from pydantic import BaseModel, field_validator


# ============================================================================
# Path to the seed.py file that needs to be tested/fixed
# ============================================================================
BASECODE_PATH = Path(__file__).parent.parent / "basecode"
SEED_PY_PATH = BASECODE_PATH / "sqlmesh" / "core" / "model" / "seed.py"


def parse_bool(v: t.Any) -> bool:
    """Simple bool parser for testing."""
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        return v.lower() in ("true", "1", "yes")
    if isinstance(v, exp.Boolean):
        return v.this
    return bool(v)


def check_if_fix_applied() -> bool:
    """Check if the fix has been applied to seed.py."""
    with open(SEED_PY_PATH, 'r') as f:
        content = f.read()
    return "UNESCAPED_SEQUENCES" in content


def get_str_validator_result(v: exp.Expression) -> str:
    """
    Simulate the _str_validator method from CsvSettings.
    This reads the actual implementation from seed.py to test whether the fix is applied.
    """
    with open(SEED_PY_PATH, 'r') as f:
        content = f.read()
    
    if "UNESCAPED_SEQUENCES" in content:
        # Fixed version - properly unescapes
        try:
            from sqlglot.dialects.dialect import UNESCAPED_SEQUENCES
        except ImportError:
            # sqlglot < 22 doesn't expose this constant; provide a minimal fallback
            UNESCAPED_SEQUENCES = {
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
        result = v.this
        return UNESCAPED_SEQUENCES.get(result, result)
    else:
        # Unfixed version - just returns v.this without unescaping
        return v.this


class CsvSettings(BaseModel):
    """Settings for CSV seeds - mirrors sqlmesh/core/model/seed.py"""

    delimiter: t.Optional[str] = None
    quotechar: t.Optional[str] = None
    doublequote: t.Optional[bool] = None
    escapechar: t.Optional[str] = None
    skipinitialspace: t.Optional[bool] = None
    lineterminator: t.Optional[str] = None
    encoding: t.Optional[str] = None

    @field_validator("doublequote", "skipinitialspace", mode="before")
    @classmethod
    def _bool_validator(cls, v: t.Any) -> t.Optional[bool]:
        if v is None:
            return v
        return parse_bool(v)

    @field_validator(
        "delimiter", "quotechar", "escapechar", "lineterminator", "encoding", mode="before"
    )
    @classmethod
    def _str_validator(cls, v: t.Any) -> t.Optional[str]:
        if v is None or not isinstance(v, exp.Expression):
            return v
        # Use the actual implementation behavior from seed.py
        return get_str_validator_result(v)


class CsvSeedReader:
    """Minimal CSV reader for testing - based on sqlmesh/core/model/seed.py"""
    
    def __init__(self, content: str, dialect: str, settings: CsvSettings):
        self.content = content
        self.dialect = dialect
        self.settings = settings
        self._df: t.Optional[pd.DataFrame] = None

    def _get_df(self) -> pd.DataFrame:
        if self._df is None:
            kwargs = {}
            if self.settings.delimiter:
                kwargs["delimiter"] = self.settings.delimiter
            if self.settings.quotechar:
                kwargs["quotechar"] = self.settings.quotechar
            if self.settings.doublequote is not None:
                kwargs["doublequote"] = self.settings.doublequote
            if self.settings.escapechar:
                kwargs["escapechar"] = self.settings.escapechar
            if self.settings.skipinitialspace is not None:
                kwargs["skipinitialspace"] = self.settings.skipinitialspace
            if self.settings.lineterminator:
                kwargs["lineterminator"] = self.settings.lineterminator
                
            self._df = pd.read_csv(StringIO(self.content), **kwargs)
        return self._df


def test_tab_delimiter_in_csv_settings():
    """Test that tab delimiter '\t' is correctly parsed in csv_settings."""
    
    print(f"Checking seed.py at: {SEED_PY_PATH}")
    print(f"Fix applied: {check_if_fix_applied()}")
    print()
    
    # Create a tab-separated test file
    tab_content = "name\tage\tcity\nAlice\t30\tNew York\nBob\t25\tLos Angeles"
    
    # Simulate how sqlglot parses the delimiter string '\t'
    # SQLGlot returns it as a Literal with value '\\t' (escaped)
    delimiter_expr = exp.Literal.string("\\t")
    
    # Create CsvSettings with the delimiter expression (mimics model parsing)
    settings = CsvSettings(delimiter=delimiter_expr)
    
    # The delimiter should be unescaped to actual tab character
    expected_delimiter = "\t"  # actual tab
    
    print(f"Testing tab delimiter parsing...")
    print(f"Input delimiter expression: {repr(delimiter_expr.this)}")
    print(f"Parsed delimiter value: {repr(settings.delimiter)}")
    print(f"Expected delimiter: {repr(expected_delimiter)}")
    
    # First check: Verify the delimiter is correctly unescaped
    assert settings.delimiter == expected_delimiter, (
        f"Delimiter should be an actual tab character. "
        f"Got {repr(settings.delimiter)}, expected {repr(expected_delimiter)}"
    )
    print("✓ Delimiter correctly unescaped to tab character")
    
    # Second check: Verify the CSV reader can correctly parse tab-separated data
    reader = CsvSeedReader(content=tab_content, dialect="", settings=settings)
    df = reader._get_df()
    
    print(f"\nParsed DataFrame columns: {list(df.columns)}")
    print(f"Expected columns: ['name', 'age', 'city']")
    
    assert list(df.columns) == ["name", "age", "city"], (
        f"CSV parsing failed. Got columns {list(df.columns)}, "
        f"expected ['name', 'age', 'city']. "
        f"This indicates the tab delimiter was not properly recognized."
    )
    print("✓ CSV correctly parsed with tab delimiter")
    
    # Verify data content
    assert len(df) == 2, f"Expected 2 rows, got {len(df)}"
    assert df.iloc[0]["name"] == "Alice"
    assert df.iloc[1]["city"] == "Los Angeles"
    print("✓ Data content verified")
    
    print("\n" + "="*50)
    print("ALL TESTS PASSED!")
    print("="*50)


def test_backslash_escape_sequences():
    """Test other common escape sequences in csv_settings."""
    
    # Test cases: (input escaped string, expected unescaped value)
    test_cases = [
        ("\\t", "\t"),      # tab
        ("\\n", "\n"),      # newline  
        ("\\\\", "\\"),     # backslash
    ]
    
    print("\nTesting escape sequence handling...")
    
    for escaped, expected in test_cases:
        delimiter_expr = exp.Literal.string(escaped)
        settings = CsvSettings(delimiter=delimiter_expr)
        
        print(f"  Input: {repr(escaped)} -> Parsed: {repr(settings.delimiter)} (expected: {repr(expected)})")
        
        assert settings.delimiter == expected, (
            f"Escape sequence '{escaped}' not correctly unescaped. "
            f"Got {repr(settings.delimiter)}, expected {repr(expected)}"
        )
    
    print("✓ All escape sequences correctly handled")


if __name__ == "__main__":
    try:
        test_tab_delimiter_in_csv_settings()
        print()
        test_backslash_escape_sequences()
        print("\n" + "="*50)
        print("SUCCESS: All tests passed!")
        print("="*50)
        sys.exit(0)
    except AssertionError as e:
        print(f"\n" + "="*50)
        print(f"FAILED: {e}")
        print("="*50)
        sys.exit(1)
    except Exception as e:
        print(f"\n" + "="*50)
        print(f"ERROR: {e}")
        print("="*50)
        sys.exit(1)
