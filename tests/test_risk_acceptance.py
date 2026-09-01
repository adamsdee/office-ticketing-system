import unittest
from datetime import date

from scripts.check_risk_acceptance import validate_risks


def risk(**overrides):
  record = {
    "id": "GOV-001",
    "title": "Example risk",
    "status": "accepted",
    "owner": "owner",
    "accepted_on": "2026-09-01",
    "review_by": "2026-12-01",
    "scope": "Example scope",
    "rationale": "Example rationale",
    "compensating_controls": ["Example control"],
    "closure_condition": "Example closure",
  }
  record.update(overrides)
  return record


class RiskAcceptanceTests(unittest.TestCase):
  def test_current_acceptance_passes(self):
    self.assertEqual(validate_risks([risk()], date(2026, 12, 1)), [])

  def test_overdue_acceptance_fails(self):
    self.assertIn("expired", validate_risks([risk()], date(2026, 12, 2))[0])

  def test_closed_acceptance_does_not_expire(self):
    self.assertEqual(validate_risks([risk(status="closed")], date(2027, 1, 1)), [])

  def test_missing_governance_fields_fail(self):
    self.assertIn("missing", validate_risks([{"id": "GOV-002"}], date(2026, 9, 1))[0])


if __name__ == "__main__":
  unittest.main()
