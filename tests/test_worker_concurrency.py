import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import Base
from backend.email_delivery import _claim_outbox
from backend.models import EmailOutbox, JobLease, utcnow
from backend.sla import _acquire_lease, _release_lease


class WorkerConcurrencyTests(unittest.TestCase):
  def setUp(self):
    self.temp_dir = tempfile.TemporaryDirectory()
    database_path = Path(self.temp_dir.name) / "workers.db"
    self.engine = create_engine(f"sqlite:///{database_path.as_posix()}")
    Base.metadata.create_all(self.engine)
    self.sessions = sessionmaker(bind=self.engine, expire_on_commit=False)

  def tearDown(self):
    self.engine.dispose()
    self.temp_dir.cleanup()

  def test_only_one_sla_owner_can_hold_the_lease(self):
    with self.sessions() as first, self.sessions() as second:
      self.assertTrue(_acquire_lease(first, "sla_processor", "worker-one", timedelta(minutes=5)))
      self.assertFalse(_acquire_lease(second, "sla_processor", "worker-two", timedelta(minutes=5)))
      _release_lease(first, "sla_processor", "worker-one")
      self.assertTrue(_acquire_lease(second, "sla_processor", "worker-two", timedelta(minutes=5)))

  def test_outbox_claims_are_exclusive_and_stale_claims_recover(self):
    with self.sessions.begin() as db:
      db.add_all([
        EmailOutbox(id="EML-1", recipient="one@example.test", subject="One", text_body="One", kind="test"),
        EmailOutbox(id="EML-2", recipient="two@example.test", subject="Two", text_body="Two", kind="test"),
      ])
    with self.sessions() as first, self.sessions() as second:
      first_claim = _claim_outbox(first, "worker-one", 1, timedelta(minutes=10))
      second_claim = _claim_outbox(second, "worker-two", 2, timedelta(minutes=10))
      self.assertEqual([item.id for item in first_claim], ["EML-1"])
      self.assertEqual([item.id for item in second_claim], ["EML-2"])
      first.execute(
        EmailOutbox.__table__.update().where(EmailOutbox.id == "EML-1").values(claimed_at=utcnow() - timedelta(minutes=11))
      )
      first.commit()
      recovered = _claim_outbox(second, "worker-two", 1, timedelta(minutes=10))
      self.assertEqual([item.id for item in recovered], ["EML-1"])


if __name__ == "__main__":
  unittest.main()
