# PDF Table Extractor & QA Tool

Extracts tables from PDFs into clean pandas DataFrames — not flattened,
whitespace-guessed text — and answers questions directly against the
structured data.

## Why this is harder than it sounds
Plain-text PDF extraction (pdftotext, pypdf, etc.) reads a document in
linear order and loses column alignment entirely, so a table becomes a
jumble of numbers with no relationship to their headers. This tool uses
`pdfplumber`'s layout-aware table detection, which reads actual cell
boundaries from the PDF's structure instead of guessing from whitespace,
then coerces numeric-looking columns (stripping `$`, `,`, `%`) so
downstream math works without manual cleanup.

## How the QA layer works
Questions are answered with a **rule-based layer first, LLM as an optional
fallback** — deliberately, not as a shortcut. Routing simple arithmetic
("what's the total revenue?") to an LLM is slower, costs money, and is
less reliable than just running `df['Revenue'].sum()` directly — the same
"don't make the model do arithmetic" principle behind my FleetMind agent.
The rule-based layer handles:
- Aggregates: total / sum, average, highest / max, lowest / min, count
- Row lookups: "what is the headcount for Engineering?" matches a cell
  value and returns the full row

Only when neither rule matches does it fall back to an LLM (if a client is
passed in) with the table serialized as CSV — for genuinely open-ended
questions the rule-based layer can't parse. If no LLM client is connected
and no rule matches, it says so explicitly rather than guessing.

## Usage
```bash
pip install -r requirements.txt

# Extract tables and print a summary
python cli.py extract report.pdf

# Extract and export each table to CSV
python cli.py extract report.pdf --csv output_folder/

# Ask a single question
python cli.py ask report.pdf "What is the total revenue?"

# Interactive Q&A loop
python cli.py chat report.pdf
```

## Demo
`generate_sample_pdf.py` builds a realistic two-table sales/headcount PDF
report (with real paragraph text mixed in, not just a bare table) so the
extractor can be tested against something messier than a clean CSV-to-PDF
conversion:
```bash
python generate_sample_pdf.py
python cli.py chat sample_report.pdf
```

Example:
```
> What is the total revenue?
[page1_table1] SUM of 'Revenue (USD)': 484,750.00

> What is the headcount for Engineering?
[page1_table2] Department: Engineering; Headcount: 27; Avg Tenure (yrs): 4.5

> How many departments are there?
[page1_table2] COUNT (rows): 4

> What is the weather like today?
Couldn't answer with rule-based matching. Available tables: page1_table1
(...); page1_table2 (...). Try mentioning a column name explicitly, or
connect an LLM client for open-ended questions.
```

## Connecting a real LLM for open-ended questions
```python
from anthropic import Anthropic
from qa import TableQA
from extractor import extract_tables

tables = extract_tables("report.pdf")
qa = TableQA(tables, llm_client=Anthropic(), llm_model="claude-sonnet-4-6")
qa.ask("Which region had the best cost-per-unit efficiency and why?")
```
