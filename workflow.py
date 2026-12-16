"""Multi-agent research workflow demo (stub search, stdlib only).

Demonstration code by Emmanuel Ariyo Oluwagbemiga. This implements
the planner -> researcher -> checker -> writer -> human approval ->
exporter pattern as pure functions over a state object, ready to
register as LangGraph StateGraph nodes (with an interrupt before
`approval`) when LangGraph is wired in. It is NOT live LangGraph or
LLM output: search is stubbed with clearly-labelled fictional sample
rows, and no model is called.

Nothing in this module sends email or messages. Outreach drafts are
text for human approval only.
"""

from __future__ import annotations

import csv
import io
import time
from dataclasses import dataclass, field

SCHEMA = [
    "company",
    "location",
    "what_they_do",
    "fleet_or_scale",
    "likely_pain_point",
    "public_contact_route",
    "source_urls",
]

REJECT_STATUSES = {"dissolved", "rejected", "unsupported", "unreachable"}


@dataclass
class State:
    brief: str
    queries: list[str] = field(default_factory=list)
    rows: list[dict] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)
    drafts: dict[str, str] = field(default_factory=dict)
    approved: list[dict] = field(default_factory=list)
    log: list[dict] = field(default_factory=list)
    cost_units: float = 0.0
    cost_cap: float = 100.0


def _log(state: State, node: str, started: float, note: str) -> None:
    state.log.append(
        {"node": node, "seconds": round(time.time() - started, 4), "note": note}
    )


def planner(state: State) -> State:
    started = time.time()
    state.queries = [
        "small UK logistics company fleet tracking delivery operations",
        "UK pallet distribution company own fleet vehicles",
        "UK courier company own van fleet delivery",
    ]
    _log(state, "planner", started, f"{len(state.queries)} queries, schema={SCHEMA}")
    return state


def researcher(state: State, saved_rows: list[dict]) -> State:
    """Stub search: load saved rows. A fact with no source URL is dropped."""
    started = time.time()
    kept = []
    for row in saved_rows:
        state.cost_units += 1.0  # one stubbed search/fetch unit per row
        if state.cost_units > state.cost_cap:
            _log(state, "researcher", started, "cost cap reached, stopping")
            break
        if not (row.get("source_urls") or "").strip():
            state.rejected.append({**row, "reject_reason": "no source URL"})
            continue
        kept.append({key: (row.get(key) or "").strip() for key in SCHEMA} | {
            "checker_status": (row.get("checker_status") or "").strip().lower()
        })
    state.rows = kept
    _log(state, "researcher", started, f"{len(kept)} sourced rows kept")
    return state


def checker(state: State) -> State:
    """Remove dissolved / unsupported / unreachable rows, visibly."""
    started = time.time()
    approved = []
    for row in state.rows:
        status = row.get("checker_status", "")
        if status in REJECT_STATUSES:
            reason = (
                "could not verify (source unreachable)"
                if status == "unreachable"
                else f"checker status: {status}"
            )
            state.rejected.append({**row, "reject_reason": reason})
        else:
            approved.append(row)
    state.rows = approved
    _log(
        state,
        "checker",
        started,
        f"{len(approved)} approved, {len(state.rejected)} rejected total",
    )
    return state


def writer(state: State) -> State:
    """Drafts from checker-approved facts only. Drafts are never sent."""
    started = time.time()
    state.drafts = {
        row["company"]: (
            f"Hi {row['company']} team - I saw: {row['what_they_do']}. "
            f"If {row['likely_pain_point']} is a live problem, I can show "
            "you a short demo. Worth a 15-minute look?"
        )
        for row in state.rows
    }
    _log(state, "writer", started, f"{len(state.drafts)} drafts (text only, not sent)")
    return state


def approval(state: State, decisions: dict[str, bool]) -> State:
    """Human-approval interrupt stand-in: only approved rows export.

    In the LangGraph build this is where the graph pauses with
    checkpointing; resume supplies `decisions` without re-researching.
    Companies absent from `decisions` are treated as not approved.
    """
    started = time.time()
    state.approved = [r for r in state.rows if decisions.get(r["company"], False)]
    state.drafts = {
        name: text for name, text in state.drafts.items() if decisions.get(name, False)
    }
    _log(state, "approval", started, f"{len(state.approved)} rows approved by human")
    return state


def exporter(state: State) -> str:
    """CSV of approved rows only; rejected rows stay out and are logged."""
    started = time.time()
    buffer = io.StringIO()
    writer_csv = csv.DictWriter(buffer, fieldnames=SCHEMA + ["outreach_draft"])
    writer_csv.writeheader()
    for row in state.approved:
        writer_csv.writerow(
            {key: row.get(key, "") for key in SCHEMA}
            | {"outreach_draft": state.drafts.get(row["company"], "")}
        )
    _log(state, "exporter", started, f"{len(state.approved)} rows exported")
    return buffer.getvalue()


def run_pipeline(
    brief: str,
    saved_rows: list[dict],
    decisions: dict[str, bool],
    cost_cap: float = 100.0,
) -> tuple[State, str]:
    state = State(brief=brief, cost_cap=cost_cap)
    planner(state)
    researcher(state, saved_rows)
    checker(state)
    writer(state)
    approval(state, decisions)
    return state, exporter(state)


def load_saved_rows(csv_path: str) -> list[dict]:
    with open(csv_path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))
