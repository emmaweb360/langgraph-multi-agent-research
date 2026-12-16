"""Acceptance tests from the demo plan, against stub saved rows.

Run: python3 -m unittest test_workflow -v
"""

import unittest

from workflow import run_pipeline

BRIEF = (
    "Find 5 small logistics companies in the UK that mention fleet "
    "tracking or delivery operations on their website. Cite every "
    "factual claim. Do not send anything."
)


def row(company, status="approved", sources="https://example.com/source"):
    return {
        "company": company,
        "location": "Testville",
        "what_they_do": "pallet delivery with its own fleet",
        "fleet_or_scale": "20 vehicles",
        "likely_pain_point": "live delivery status",
        "public_contact_route": "website contact page",
        "source_urls": sources,
        "checker_status": status,
    }


class DemoAcceptanceTests(unittest.TestCase):
    def test_citation_and_checker_and_approval(self):
        rows = [
            row("Alpha Logistics"),
            row("Beta Courier", status="dissolved"),       # checker removes
            row("Gamma Freight", sources=""),              # no source, dropped
            row("Delta Haulage", status="unreachable"),    # could not verify
            row("Epsilon Transport"),                      # human rejects below
        ]
        decisions = {"Alpha Logistics": True, "Epsilon Transport": False}
        state, csv_text = run_pipeline(BRIEF, rows, decisions)

        # Only the human-approved, checker-approved, sourced row exports.
        self.assertEqual([r["company"] for r in state.approved], ["Alpha Logistics"])
        self.assertIn("Alpha Logistics", csv_text)
        for excluded in ("Beta Courier", "Gamma Freight", "Delta Haulage",
                         "Epsilon Transport"):
            self.assertNotIn(excluded, csv_text)

        reasons = {r["company"]: r["reject_reason"] for r in state.rejected}
        self.assertIn("dissolved", reasons["Beta Courier"])
        self.assertIn("no source", reasons["Gamma Freight"])
        self.assertIn("could not verify", reasons["Delta Haulage"])

        # Every exported row carries a source URL (citation test).
        self.assertTrue(all(r["source_urls"] for r in state.approved))
        # Drafts exist only as text for approved rows (no-send test).
        self.assertEqual(list(state.drafts), ["Alpha Logistics"])
        # Run log covers every node.
        self.assertEqual(
            [entry["node"] for entry in state.log],
            ["planner", "researcher", "checker", "writer", "approval", "exporter"],
        )

    def test_cost_cap_stops_research(self):
        rows = [row(f"Company {i}") for i in range(10)]
        state, _ = run_pipeline(BRIEF, rows, {}, cost_cap=3.0)
        self.assertLessEqual(len(state.rows) + len(state.rejected), 4)
        self.assertTrue(
            any("cost cap" in entry["note"] for entry in state.log)
        )


if __name__ == "__main__":
    unittest.main()
