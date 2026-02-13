import pandas as pd
import pytest
from sqlglot import exp

from sqlmesh.core.model.seed import CsvSettings, Seed


def test_read():
    content = """key,value,ds
1,one,2022-01-01
2,two,2022-01-02
3,three,2022-01-03
"""
    seed = Seed(content=content)
    # Since we provide "snowflake" as the dialect, all identifiers are expected to
    # be normalized according to its resolution rules, hence the uppercase names
    seed_reader = seed.reader(dialect="snowflake")

    assert seed_reader.columns_to_types == {
        "KEY": exp.DataType.build("bigint"),
        "VALUE": exp.DataType.build("text"),
        "DS": exp.DataType.build("text"),
    }

    expected_df = pd.DataFrame(
        data={
            "KEY": [1, 2, 3],
            "VALUE": ["one", "two", "three"],
            "DS": ["2022-01-01", "2022-01-02", "2022-01-03"],
        }
    )
    dfs = seed_reader.read(batch_size=2)
    pd.testing.assert_frame_equal(next(dfs), expected_df.iloc[:2, :])
    pd.testing.assert_frame_equal(next(dfs), expected_df.iloc[2:, :])

    with pytest.raises(StopIteration):
        next(dfs)


def test_read_custom_settings():
    content = """key,value,ds
1,'one','2022-01-01'
2,'two','2022-01-02'
3,'three','2022-01-03'
"""
    seed = Seed(content=content)
    seed_reader = seed.reader(settings=CsvSettings(quotechar="'"))

    expected_df = pd.DataFrame(
        data={
            "key": [1, 2, 3],
            "value": ["one", "two", "three"],
            "ds": ["2022-01-01", "2022-01-02", "2022-01-03"],
        }
    )
    dfs = seed_reader.read()
    pd.testing.assert_frame_equal(next(dfs), expected_df)


def test_column_hashes():
    content = """key,value,ds
1,one,2022-01-01
2,two,2022-01-02
3,three,2022-01-03
"""
    seed = Seed(content=content)
    assert seed.reader().column_hashes == {
        "key": "122302783",
        "value": "1969959181",
        "ds": "725407375",
    }

    content_column_changed = """key,value,ds
1,one,2022-01-01
2,two,2022-01-05
3,three,2022-01-03

"""
    seed_column_changed = Seed(content=content_column_changed)
    assert seed_column_changed.reader().column_hashes == {
        **seed.reader().column_hashes,
        "ds": "3396890652",
    }


def test_csv_settings_unescape_sequences_tab_and_backslash():
    """Ensure escape sequences like \t and \\ are unescaped for csv settings."""

    tab_content = "name\tage\nAlice\t30\nBob\t25"
    # SQLGlot returns string literal expressions with the raw escaped value (e.g. "\\t")
    delimiter_expr = exp.Literal.string("\\t")
    escapechar_expr = exp.Literal.string("\\\\")  # represents a single backslash

    settings = CsvSettings(delimiter=delimiter_expr, escapechar=escapechar_expr)

    assert settings.delimiter == "\t"
    assert settings.escapechar == "\\"

    df = Seed(content=tab_content).reader(settings=settings)._get_df()
    assert list(df.columns) == ["name", "age"]
    assert df.iloc[0]["name"] == "Alice"
    assert df.iloc[1]["age"] == 25


def test_csv_settings_unescape_other_sequences():
    """Verify other escape sequences like \n are unescaped when provided as expressions."""

    # Note: Using lineterminator to test \n unescaping; not typical but validates logic.
    newline_expr = exp.Literal.string("\\n")
    settings = CsvSettings(lineterminator=newline_expr)
    assert settings.lineterminator == "\n"

    # If a plain string (non-expression) is provided, it should be returned as-is.
    plain_settings = CsvSettings(delimiter=":")
    assert plain_settings.delimiter == ":"

    # Unknown escape sequences should pass through unchanged
    weird_expr = exp.Literal.string("\\q")
    weird_settings = CsvSettings(delimiter=weird_expr)
    assert weird_settings.delimiter == "\\q"
