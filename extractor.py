"""
extractor.py — extracts tables from a PDF into clean pandas DataFrames.

Plain text extraction (pdftotext, pypdf, etc.) mangles tables because it
flattens everything into a single reading order and loses column
alignment. This uses pdfplumber's layout-aware table detection instead,
which reads actual cell boundaries rather than guessing from whitespace.
"""

from dataclasses import dataclass

import pandas as pd
import pdfplumber


@dataclass
class ExtractedTable:
    page: int
    index_on_page: int
    dataframe: pd.DataFrame

    @property
    def name(self) -> str:
        return f"page{self.page}_table{self.index_on_page}"


def _clean_cell(value):
    if value is None:
        return ""
    return str(value).strip()


def _numeric_if_possible(series: pd.Series) -> pd.Series:
    """Try to convert a column to numeric (stripping $, commas, %) — leave
    it as text if it doesn't cleanly convert, rather than forcing errors."""
    cleaned = series.astype(str).str.replace(r"[\$,%]", "", regex=True).str.replace(",", "")
    numeric = pd.to_numeric(cleaned, errors="coerce")
    # only adopt the numeric version if we didn't lose more than 20% of values
    if numeric.notna().sum() >= 0.8 * len(series):
        return numeric
    return series


def extract_tables(pdf_path: str) -> list[ExtractedTable]:
    """Extract every table found in the PDF as a list of ExtractedTable."""
    results = []
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            raw_tables = page.extract_tables()
            for i, raw in enumerate(raw_tables, start=1):
                if not raw or len(raw) < 2:
                    continue  # skip empty or header-only detections
                header = [_clean_cell(c) for c in raw[0]]
                rows = [[_clean_cell(c) for c in row] for row in raw[1:]]
                df = pd.DataFrame(rows, columns=header)

                # attempt numeric coercion column by column so downstream
                # QA can do sum/avg/max without the caller pre-cleaning data
                for col in df.columns:
                    df[col] = _numeric_if_possible(df[col])

                results.append(ExtractedTable(page=page_num, index_on_page=i, dataframe=df))
    return results


def summarize(tables: list[ExtractedTable]) -> str:
    lines = [f"Found {len(tables)} table(s):"]
    for t in tables:
        lines.append(f"  - {t.name}: {t.dataframe.shape[0]} rows x {t.dataframe.shape[1]} cols "
                      f"({', '.join(t.dataframe.columns)})")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "sample_report.pdf"
    tables = extract_tables(path)
    print(summarize(tables))
    for t in tables:
        print(f"\n--- {t.name} ---")
        print(t.dataframe.to_string(index=False))
