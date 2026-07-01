"""
cli.py — command-line interface for the PDF Table Extractor & QA tool.

Usage:
    python cli.py extract report.pdf              # print/inspect tables
    python cli.py extract report.pdf --csv out/    # export each table to CSV
    python cli.py ask report.pdf "What is the total revenue?"
    python cli.py chat report.pdf                  # interactive Q&A loop
"""

import argparse
import os
import sys

from extractor import extract_tables, summarize
from qa import TableQA


def cmd_extract(args):
    tables = extract_tables(args.pdf)
    print(summarize(tables))
    if args.csv:
        os.makedirs(args.csv, exist_ok=True)
        for t in tables:
            out_path = os.path.join(args.csv, f"{t.name}.csv")
            t.dataframe.to_csv(out_path, index=False)
            print(f"  wrote {out_path}")


def cmd_ask(args):
    tables = extract_tables(args.pdf)
    if not tables:
        print("No tables found in this PDF.")
        sys.exit(1)
    qa = TableQA(tables)
    print(qa.ask(args.question))


def cmd_chat(args):
    tables = extract_tables(args.pdf)
    if not tables:
        print("No tables found in this PDF.")
        sys.exit(1)
    print(summarize(tables))
    qa = TableQA(tables)
    print("\nAsk questions about the extracted tables (Ctrl+C to exit).\n")
    while True:
        try:
            question = input("> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break
        if not question:
            continue
        print(qa.ask(question))


def main():
    parser = argparse.ArgumentParser(description="PDF Table Extractor & QA tool")
    sub = parser.add_subparsers(dest="command", required=True)

    p_extract = sub.add_parser("extract", help="Extract and print/export tables")
    p_extract.add_argument("pdf")
    p_extract.add_argument("--csv", help="Directory to export tables as CSV files")
    p_extract.set_defaults(func=cmd_extract)

    p_ask = sub.add_parser("ask", help="Ask a single question")
    p_ask.add_argument("pdf")
    p_ask.add_argument("question")
    p_ask.set_defaults(func=cmd_ask)

    p_chat = sub.add_parser("chat", help="Interactive Q&A loop")
    p_chat.add_argument("pdf")
    p_chat.set_defaults(func=cmd_chat)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
