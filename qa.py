"""
qa.py — answers questions against extracted table data.

Two modes:
  1. Rule-based (default, no API key needed): pattern-matches common
     question shapes (sum/average/max/min/count, filter-and-lookup) against
     column names and values using pandas.
  2. LLM-assisted (optional): if an Anthropic client is passed in, free-form
     questions that don't match a rule are sent to the model along with the
     table serialized as CSV, for genuinely open-ended questions the
     rule-based layer can't handle.

The rule-based layer exists because routing every question to an LLM is
slower, costs money, and is actually *less* reliable for exact arithmetic
than just running the pandas operation directly — the same "don't make the
model do arithmetic" principle from my FleetMind project.
"""

import re
from typing import Optional

import pandas as pd

from extractor import ExtractedTable


class TableQA:
    def __init__(self, tables: list[ExtractedTable], llm_client=None, llm_model: str = "claude-sonnet-4-6"):
        self.tables = tables
        self.llm_client = llm_client
        self.llm_model = llm_model

    def _find_column(self, df: pd.DataFrame, hint: str) -> Optional[str]:
        hint = hint.lower().strip()
        for col in df.columns:
            if hint == col.lower():
                return col
        for col in df.columns:
            if hint in col.lower() or col.lower() in hint:
                return col
        return None

    def _candidate_tables_ranked(self, question: str) -> list[ExtractedTable]:
        """Rank tables by column-word overlap with the question, using a
        crude singular/plural normalization (strip trailing 's') so
        'departments' still matches a 'Department' column."""
        def normalize(word):
            return word[:-1] if word.endswith("s") and len(word) > 3 else word

        q_words = {normalize(w) for w in re.findall(r"[a-zA-Z]+", question.lower())}
        scored = []
        for t in self.tables:
            col_words = {normalize(w) for w in re.findall(r"[a-zA-Z]+", " ".join(t.dataframe.columns).lower())}
            score = len(q_words & col_words)
            scored.append((score, t))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [t for _, t in scored]

    def _try_aggregate(self, question: str, df: pd.DataFrame) -> Optional[str]:
        q = question.lower()
        agg_map = {
            "total": "sum", "sum": "sum",
            "average": "mean", "avg": "mean", "mean": "mean",
            "highest": "max", "max": "max", "maximum": "max",
            "lowest": "min", "min": "min", "minimum": "min",
            "count": "count", "how many": "count",
        }
        for keyword, agg in agg_map.items():
            # word-boundary match so "count" doesn't false-positive inside
            # "headcount", "discount", etc.
            if not re.search(rf"\b{re.escape(keyword)}\b", q):
                continue
            for col in df.select_dtypes(include="number").columns:
                if col.lower() in q or any(w in q for w in col.lower().split()):
                    value = getattr(df[col], agg)()
                    return f"{agg.upper()} of '{col}': {value:,.2f}" if agg != "count" else f"COUNT: {int(value)}"
            if agg == "count":
                # "how many rows/entries/X are there" with no clear numeric
                # column target — answer with row count, not a column count
                return f"COUNT (rows): {len(df)}"
            numeric_cols = df.select_dtypes(include="number").columns
            if len(numeric_cols):
                col = numeric_cols[0]
                value = getattr(df[col], agg)()
                return f"{agg.upper()} of '{col}' (best guess column): {value:,.2f}"
        return None

    def _try_filter_lookup(self, question: str, df: pd.DataFrame) -> Optional[str]:
        """Handle 'what is X for Y' style lookups by matching a value from
        any text column mentioned in the question, then reading off the
        rest of that row."""
        q = question.lower()
        for col in df.select_dtypes(exclude="number").columns:
            for val in df[col].astype(str).unique():
                if val.lower() and val.lower() in q:
                    matched_rows = df[df[col].astype(str).str.lower() == val.lower()]
                    if len(matched_rows):
                        row = matched_rows.iloc[0]
                        return "; ".join(f"{c}: {row[c]}" for c in df.columns)
        return None

    def ask(self, question: str) -> str:
        candidates = self._candidate_tables_ranked(question)

        for table in candidates:
            df = table.dataframe
            answer = self._try_filter_lookup(question, df)
            if answer:
                return f"[{table.name}] {answer}"

        for table in candidates:
            df = table.dataframe
            answer = self._try_aggregate(question, df)
            if answer:
                return f"[{table.name}] {answer}"

        if self.llm_client:
            return self._ask_llm(question, candidates[0])

        cols_by_table = "; ".join(f"{t.name} ({', '.join(t.dataframe.columns)})" for t in self.tables)
        return (
            f"Couldn't answer with rule-based matching. Available tables: "
            f"{cols_by_table}. Try mentioning a column name explicitly, or "
            f"connect an LLM client for open-ended questions."
        )

    def _ask_llm(self, question: str, table: ExtractedTable) -> str:
        csv_data = table.dataframe.to_csv(index=False)
        prompt = (
            f"Here is a data table (CSV format):\n\n{csv_data}\n\n"
            f"Answer this question using only the data above. Be concise:\n{question}"
        )
        response = self.llm_client.messages.create(
            model=self.llm_model,
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text


if __name__ == "__main__":
    from extractor import extract_tables

    tables = extract_tables("sample_report.pdf")
    qa = TableQA(tables)

    demo_questions = [
        "What is the total revenue?",
        "What is the average units sold?",
        "What is the highest YoY growth?",
        "How many departments are there?",
        "What is the headcount for Engineering?",
        "What is the revenue for West Widgets?",
    ]
    for q in demo_questions:
        print(f"Q: {q}")
        print(f"A: {qa.ask(q)}\n")
