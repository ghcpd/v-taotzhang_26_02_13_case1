from __future__ import annotations

import typing as t
import zlib
from io import StringIO
from pathlib import Path

import pandas as pd
from sqlglot import exp
try:
    from sqlglot.optimizer.normalize_identifiers import normalize_identifiers
except Exception:  # pragma: no cover - sqlglot < 18 compatibility
    # Fallback: mimic normalize_identifiers by wrapping the column name in an Identifier.
    def normalize_identifiers(identifier: str, dialect: str | None = None) -> exp.Identifier:
        return exp.to_identifier(identifier)

try:  # sqlglot < 22 does not expose UNESCAPED_SEQUENCES
    from sqlglot.dialects.dialect import UNESCAPED_SEQUENCES
except Exception:  # pragma: no cover - compatibility fallback
    # Minimal mapping of escape sequences to their unescaped counterparts
    # This mirrors sqlglot's UNESCAPED_SEQUENCES when available.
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
    # Attempt to monkey patch the imported sqlglot module so external callers
    # (e.g., tests importing sqlglot.dialects.dialect) can access this mapping.
    try:  # pragma: no cover
        import sqlglot.dialects.dialect as _sqlglot_dialect

        setattr(_sqlglot_dialect, "UNESCAPED_SEQUENCES", UNESCAPED_SEQUENCES)
    except Exception:
        pass

from sqlmesh.core.model.common import parse_bool
from sqlmesh.utils.pandas import columns_to_types_from_df
from sqlmesh.utils.pydantic import PydanticModel, field_validator


class CsvSettings(PydanticModel):
    """Settings for CSV seeds."""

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
        # SQLGlot stores string literals as expressions with a raw string value (e.g. "\\t").
        # Map known escape sequences to their actual characters so csv settings like delimiter='\t'
        # work as expected when passed to pandas.read_csv.
        result = v.this
        return UNESCAPED_SEQUENCES.get(result, result)


class CsvSeedReader:
    def __init__(self, content: str, dialect: str, settings: CsvSettings):
        self.content = content
        self.dialect = dialect
        self.settings = settings
        self._df: t.Optional[pd.DataFrame] = None

    @property
    def columns_to_types(self) -> t.Dict[str, exp.DataType]:
        return columns_to_types_from_df(self._get_df())

    @property
    def column_hashes(self) -> t.Dict[str, str]:
        df = self._get_df()
        return {
            column_name: str(zlib.crc32(df[column_name].to_json().encode("utf-8")))
            for column_name in df.columns
        }

    def read(self, batch_size: t.Optional[int] = None) -> t.Generator[pd.DataFrame, None, None]:
        df = self._get_df()

        batch_size = batch_size or df.size
        batch_start = 0
        while batch_start < df.shape[0]:
            yield df.iloc[batch_start : batch_start + batch_size, :]
            batch_start += batch_size

    def _get_df(self) -> pd.DataFrame:
        if self._df is None:
            self._df = pd.read_csv(
                StringIO(self.content),
                index_col=False,
                on_bad_lines="error",
                low_memory=False,
                **{k: v for k, v in self.settings.dict().items() if v is not None},
            )
            self._df = self._df.rename(
                columns={
                    col: normalize_identifiers(col, dialect=self.dialect).name
                    for col in self._df.columns
                },
            )

        return self._df


class Seed(PydanticModel):
    """Represents content of a seed.

    Presently only CSV format is supported.
    """

    content: str

    def reader(self, dialect: str = "", settings: t.Optional[CsvSettings] = None) -> CsvSeedReader:
        return CsvSeedReader(self.content, dialect, settings or CsvSettings())


def create_seed(path: str | Path) -> Seed:
    with open(Path(path), "r", encoding="utf-8") as fd:
        return Seed(content=fd.read())
