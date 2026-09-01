import os
import unittest
from datetime import timedelta

from sqlalchemy import delete, inspect

from backend.database import SessionLocal, engine
from backend.email_delivery import _claim_outbox
from backend.models import EmailOutbox


@unittest.skipUnless(os.getenv("BUYBETTER_POSTGRES_INTEGRATION") == "1", "PostgreSQL integration test")
class PostgresWorkerTests(unittest.TestCase):
  def test_migrations_and_atomic_outbox_claiming(self):
    self.assertEqual(engine.dialect.name, "postgresql")
    self.assertTrue(inspect(engine).has_table("job_leases"))
    ids = ["EML-PG-INTEGRATION-1", "EML-PG-INTEGRATION-2"]
    try:
      with SessionLocal.begin() as db:
        db.execute(delete(EmailOutbox).where(EmailOutbox.id.in_(ids)))
        db.add_all([
          EmailOutbox(id=ids[0], recipient="one@example.test", subject="One", text_body="One", kind="integration"),
          EmailOutbox(id=ids[1], recipient="two@example.test", subject="Two", text_body="Two", kind="integration"),
        ])
      with SessionLocal() as first, SessionLocal() as second:
        first_claim = _claim_outbox(first, "pg-worker-one", 1, timedelta(minutes=10))
        second_claim = _claim_outbox(second, "pg-worker-two", 2, timedelta(minutes=10))
        self.assertEqual(len(first_claim), 1)
        self.assertEqual(len(second_claim), 1)
        self.assertNotEqual(first_claim[0].id, second_claim[0].id)
    finally:
      with SessionLocal.begin() as db:
        db.execute(delete(EmailOutbox).where(EmailOutbox.id.in_(ids)))


if __name__ == "__main__":
  unittest.main()
