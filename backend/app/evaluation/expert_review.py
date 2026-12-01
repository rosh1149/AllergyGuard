"""Summarize independent expert review verdicts against developer benchmark annotations.

Preserves original developer labels in `docs/expert-review-sheet.csv` and reports
pending vs reviewed counts, agreement rate, and every disagreement for adjudication.

    python -m app.evaluation.expert_review docs/expert-review-sheet.csv [--report out.md]
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path


def summarize_review(csv_path: Path) -> dict:
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    total = len(rows)
    reviewed = 0
    agrees = 0
    disagreements: list[dict[str, str]] = []
    invalid: list[dict[str, str]] = []
    by_set: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "reviewed": 0, "agrees": 0, "disagrees": 0})

    for idx, row in enumerate(rows, 1):
        s = (row.get("set") or "unknown").strip()
        by_set[s]["total"] += 1
        verdict = (row.get("reviewer agrees (yes/no)") or "").strip().lower()
        if not verdict:
            continue
        if verdict in {"yes", "y", "true", "1"}:
            reviewed += 1
            agrees += 1
            by_set[s]["reviewed"] += 1
            by_set[s]["agrees"] += 1
        elif verdict in {"no", "n", "false", "0"}:
            reviewed += 1
            by_set[s]["reviewed"] += 1
            by_set[s]["disagrees"] += 1
            disagreements.append({
                "row": str(idx),
                "set": s,
                "case": (row.get("case") or "").strip(),
                "allergen": (row.get("allergen") or "").strip(),
                "developer_label": (row.get("label") or "").strip(),
                "reviewer_note": (row.get("reviewer note") or "").strip(),
            })
        else:
            invalid.append({"row": str(idx), "case": (row.get("case") or "").strip(), "value": verdict})

    agreement_rate = round(agrees / reviewed, 4) if reviewed > 0 else None
    return {
        "total": total,
        "reviewed": reviewed,
        "pending": total - reviewed - len(invalid),
        "agrees": agrees,
        "disagrees": len(disagreements),
        "agreement_rate": agreement_rate,
        "invalid": invalid,
        "by_set": dict(by_set),
        "disagreements": disagreements,
    }


def render(summary: dict) -> str:
    rate = f"{summary['agreement_rate']:.1%}" if summary["agreement_rate"] is not None else "n/a (no rows reviewed)"
    lines = [
        "# Independent Expert Review Summary",
        "",
        f"- Total rows: {summary['total']}",
        f"- Reviewed: {summary['reviewed']}",
        f"- Pending: {summary['pending']}",
        f"- Agrees: {summary['agrees']}",
        f"- Disagrees: {summary['disagrees']}",
        f"- Agreement rate (reviewed rows): {rate}",
        "",
        "| Set | Total | Reviewed | Agrees | Disagrees |",
        "|---|---|---|---|---|",
    ]
    for s, counts in sorted(summary["by_set"].items()):
        lines.append(
            f"| {s} | {counts['total']} | {counts['reviewed']} | {counts['agrees']} | {counts['disagrees']} |"
        )
    if summary["disagreements"]:
        lines += ["", "## Disagreements for adjudication", ""]
        for d in summary["disagreements"]:
            note = d["reviewer_note"] or "(no note provided)"
            lines.append(f"- `{d['case']}` ({d['set']}, {d['allergen']}): developer=`{d['developer_label']}` — {note}")
    if summary["invalid"]:
        lines += ["", "## Invalid verdict values (must be yes/no)", ""]
        for inv in summary["invalid"]:
            lines.append(f"- Row {inv['row']} (`{inv['case']}`): `{inv['value']}`")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path", type=Path)
    ap.add_argument("--report", type=Path)
    a = ap.parse_args(argv)
    text = render(summarize_review(a.csv_path))
    if a.report:
        a.report.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
