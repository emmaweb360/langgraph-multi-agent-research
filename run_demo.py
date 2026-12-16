"""Run the multi-agent research demo on fictional sample data.

Usage: python3 run_demo.py
Search is stubbed (sample_data.csv); no LLM or network calls are made.
"""

from pathlib import Path

from workflow import load_saved_rows, run_pipeline

BRIEF = (
    "Find small logistics companies that mention fleet tracking or "
    "delivery operations. Cite every factual claim. Do not send anything."
)


def main() -> None:
    rows = load_saved_rows(str(Path(__file__).parent / "sample_data.csv"))
    # Human decisions: approve Alpha only; Epsilon left undecided on
    # purpose to show undecided rows do not export.
    decisions = {"Alpha Logistics (fictional)": True}
    state, csv_text = run_pipeline(BRIEF, rows, decisions)

    print("=== Exported CSV (approved rows only) ===")
    print(csv_text)
    print("=== Rejected rows (visible, with reasons) ===")
    for row in state.rejected:
        print(f"- {row['company']}: {row['reject_reason']}")
    print("\n=== Run log ===")
    for entry in state.log:
        print(f"{entry['node']}: {entry['note']} ({entry['seconds']}s)")


if __name__ == "__main__":
    main()
