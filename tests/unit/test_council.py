import tempfile
import unittest

from drawingharness.core.council import (ACCEPTED, NOT_HELD, PROPOSED, REJECTED, Council, brief, problem_of,
                                    without_problem)
from drawingharness.core.errors import CouncilError


def text(idea, demand):
    return f"{idea}\n\n## Problem\nThe design is not proven.\n\n## New demands\n- {demand}"


class ProblemSectionTest(unittest.TestCase):
    PROBLEM = "The roof is unknown.\nThe load is invented."
    SUMMARY = ("Keep it.\n\n## Problem\n" + PROBLEM + "\n\n## Solution\n- wait\n\n## New demands\n- state the slope")

    def test_the_problem_is_taken_apart_from_the_proposal(self):
        self.assertEqual(problem_of(self.SUMMARY), self.PROBLEM)
        rest = without_problem(self.SUMMARY)
        self.assertNotIn("roof is unknown", rest)
        self.assertIn("## Solution", rest)
        self.assertIn("state the slope", rest)

    def test_a_proposal_without_problem_keeps_all_its_text(self):
        plain = "Keep it.\n\n## New demands\n- a"
        self.assertEqual(problem_of(plain), "")
        self.assertEqual(without_problem(plain), plain)


class CouncilTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.council = Council(directory.name)

    def propose(self, idea="first idea", demand="verify the anchorage", simulation=1, system="commercial"):
        return self.council.propose(system, simulation, text(idea, demand), "2026-01-01")

    def test_a_proposal_waits_for_the_decision_of_the_user(self):
        self.assertEqual(self.council.state("commercial", 1), NOT_HELD)
        self.propose()
        self.assertEqual(self.council.state("commercial", 1), PROPOSED)
        with self.assertRaisesRegex(CouncilError, "already"):
            self.propose("second idea", "verify the earthing")
        self.council.decide("commercial", 1, ACCEPTED)
        self.assertEqual(self.council.state("commercial", 1), ACCEPTED)

    def test_every_simulation_needs_its_own_debate(self):
        self.propose()
        self.council.decide("commercial", 1, ACCEPTED)
        self.assertEqual(self.council.state("commercial", 2), NOT_HELD)
        self.assertEqual(self.council.state("industrial", 1), NOT_HELD)

    def test_each_debate_is_more_demanding_than_the_previous_ones(self):
        self.propose()
        with self.assertRaisesRegex(CouncilError, "more demanding"):
            self.propose("second idea", "Verify the anchorage.", simulation=2)
        with self.assertRaisesRegex(CouncilError, "more demanding"):
            self.council.propose("commercial", 2, "no demands at all\n\n## Problem\nx", "2026-01-01")
        self.propose("second idea", "verify the earthing", simulation=2)
        self.assertEqual(self.council.demands("commercial"), ["verify the anchorage", "verify the earthing"])

    def test_a_rejection_needs_a_reason_and_a_different_proposal(self):
        self.propose()
        with self.assertRaisesRegex(CouncilError, "reason"):
            self.council.decide("commercial", 1, REJECTED)
        self.council.decide("commercial", 1, REJECTED, "too costly")
        with self.assertRaisesRegex(CouncilError, "already rejected"):
            self.propose()
        self.assertEqual(self.propose("another idea", "bound the cost")["id"], 2)

    def test_a_proposal_without_problem_is_refused(self):
        for body in ("idea\n\n## New demands\n- a", "idea\n\n## Problem\n\n## New demands\n- a"):
            with self.assertRaisesRegex(CouncilError, "Problem"):
                self.council.propose("commercial", 1, body, "2026-01-01")

    def test_a_demand_on_a_number_without_check_gets_a_warning_not_a_refusal(self):
        entry = self.propose(demand="raise P90 production")
        self.assertEqual(len(entry["warnings"]), 1)
        self.assertEqual(self.propose("other", "raise P90 [check: production.p90 >= 5]", simulation=2)["warnings"], [])
        self.assertEqual(self.propose("third", "describe the access", simulation=3)["warnings"], [])

    def test_nothing_is_decided_without_a_proposal(self):
        with self.assertRaises(CouncilError):
            self.council.decide("commercial", 1, ACCEPTED)
        with self.assertRaises(CouncilError):
            self.council.propose("commercial", 1, "   ", "2026-01-01")

    def test_the_brief_carries_demands_open_matters_results_and_earlier_proposals(self):
        self.propose()
        self.council.decide("commercial", 1, REJECTED, "too costly")
        content = brief("commercial", 2, dict(blockers=dict(wind=["capacity unknown"])),
                        dict(modules=[dict(outputs=[dict(name="layout.count", value=4, unit="-"),
                                                    dict(name="site.latitude", value=1.5, unit="deg")])]),
                        self.council.proposals(), self.council.demands("commercial"))
        for expected in ("verify the anchorage", "wind: capacity unknown", "layout.count: 4",
                         "[rejected] first idea", "too costly", "more demanding"):
            self.assertIn(expected, content)
        self.assertNotIn("latitude", content)

if __name__ == "__main__":
    unittest.main()
