# LangGraph Multi-Agent Research Workflow

**By [Emmanuel Ariyo Oluwagbemiga](https://www.linkedin.com/in/emmanuel-ariyo-oluwagbemiga/) — AI Agent Evaluation & Agentic Workflow Engineer**

A multi-agent research workflow with a verification-first design: a planner scopes the brief, a researcher gathers sourced rows, a **checker agent verifies claims and removes unsupported rows before anything is written**, a writer drafts outreach from approved facts only, a **human approval gate** decides what exports, and an exporter produces a structured CSV brief.

> **Honest status — read this first.** This is demonstration code. The six nodes are implemented as pure Python functions (standard library only) with the exact state-in/state-out signatures needed to register them as LangGraph `StateGraph` nodes. **Search is stubbed** with clearly-labelled fictional sample rows, **no LLM is called**, and this is **not live LangGraph output**. The value demonstrated here is the workflow architecture, checker criteria, approval gate and acceptance tests — the parts that decide whether agent output can be trusted. Roadmap below covers wiring real search, LangGraph checkpointing/interrupts, LLM calls and Sheets export.

## Architecture

```mermaid
flowchart LR
    A[Planner<br/>brief → queries + schema] --> B[Researcher<br/>sourced rows only]
    B --> C[Checker<br/>verify / reject visibly]
    C --> D[Writer<br/>drafts from approved facts]
    D --> E{Human approval<br/>gate}
    E -->|approved| F[Exporter<br/>CSV brief]
    E -->|rejected / undecided| G[Excluded + logged]
    C -->|dissolved / unsupported / unreachable| G
```

| Node | Responsibility | Guardrail |
|---|---|---|
| `planner` | Turn the brief into search queries and a fixed output schema | Schema is fixed up front; every factual claim needs a source |
| `researcher` | Load/gather rows (stubbed sample data in this demo) | Rows with **no source URL are dropped**; cost cap stops runaway research |
| `checker` | Verify each row's status | Dissolved / unsupported / unreachable rows are **removed visibly with reasons**, never silently |
| `writer` | Draft outreach text | Drafts use **checker-approved facts only**; drafts are text, never sent |
| `approval` | Human decision per row | Absent decision = **not approved**; rejected rows never export |
| `exporter` | CSV of approved rows + drafts | Rejected rows stay out; every node is in the run log |

## Checker criteria

A row reaches the writer only if it has at least one source URL and its checker status is not `dissolved`, `unsupported`, `unreachable` or `rejected`. Rejections carry a human-readable reason (`no source URL`, `could not verify (source unreachable)`, `checker status: dissolved`) so a reviewer can audit *why* each row disappeared — the same atomic, rationale-first approach as my [agent evaluation sample](https://github.com/emmaweb360/agent-evaluation-sample).

## Quickstart

No dependencies — Python 3 standard library only.

```bash
python3 run_demo.py                      # fictional sample data → CSV + run log
python3 -m unittest test_workflow -v     # acceptance tests
```

The demo brief: *"Find small logistics companies that mention fleet tracking or delivery operations. Cite every factual claim. Do not send anything."* Sample companies in `sample_data.csv` are fictional.

## Acceptance tests

`test_workflow.py` proves, on stub rows:

- A dissolved company is removed by the checker; a row with no source URL is dropped; an unreachable source is marked "could not verify"
- A human-rejected (or undecided) row never exports
- Every exported row carries a source URL (citation test)
- Drafts exist only as text for approved rows (no-send test)
- The cost cap stops research; the run log covers every node

## Repository contents

| File | What it is |
|---|---|
| [`workflow.py`](workflow.py) | Six nodes + `run_pipeline`, stdlib only |
| [`run_demo.py`](run_demo.py) | Runnable demo on fictional sample data |
| [`sample_data.csv`](sample_data.csv) | Clearly-labelled fictional rows, including deliberate reject cases |
| [`test_workflow.py`](test_workflow.py) | Acceptance tests |

## Roadmap to production

1. **LangGraph wiring** — register nodes in a `StateGraph`, interrupt before `approval` with checkpointing so a human decision resumes without re-researching.
2. **Real researcher** — live search + page fetch replacing stub rows, with real per-call cost accounting against the cap.
3. **Checker re-reads sources** — fetch cited pages and verify claims against page text instead of trusting a status field; company-status lookups (e.g. registry checks) as live tools.
4. **LLM planner/writer** — model-generated queries and drafts, evaluated against the same checker/approval gates.
5. **Google Sheets export** alongside CSV, plus a short recorded walkthrough.

## Limitations

- Demo/stub status as stated above: no live search, no LLM, no LangGraph runtime yet.
- Checker currently trusts the `checker_status` field; source re-reading is roadmap item 3.
- Sample data is fictional and must not be treated as market research.

## License

MIT — see [LICENSE](LICENSE).
