import unittest

from pydantic import ValidationError

from backend.schemas import BulkUserRow, PasswordChange, UserCreate, UserUpdate
from backend.security import validate_password


class PasswordPolicyTests(unittest.TestCase):
  def test_six_characters_with_a_number_is_accepted(self):
    validate_password("abcde1")
    change = PasswordChange(current_password="old", new_password="abcde1")
    self.assertEqual(change.new_password, "abcde1")
    created = UserCreate(
      username="sample", first_name="Sample", last_name="User", email="sample@example.com",
      role="user", temporary_password="abcde1",
    )
    self.assertEqual(created.temporary_password, "abcde1")

  def test_password_without_number_is_rejected(self):
    with self.assertRaisesRegex(ValueError, "at least one number"):
      validate_password("abcdef")

  def test_password_shorter_than_six_characters_is_rejected(self):
    with self.assertRaisesRegex(ValueError, "at least 6 characters"):
      validate_password("abc1")
    with self.assertRaises(ValidationError):
      PasswordChange(current_password="old", new_password="abc1")

  def test_internal_test_email_is_accepted_for_user_workflows(self):
    created = UserCreate(
      username="user2", first_name="User", last_name="Two", email="user2@buybetter.test",
      role="user", temporary_password="abcde1",
    )
    updated = UserUpdate(version=1, email="updated@buybetter.test")
    imported = BulkUserRow(
      username="bulk.user", first_name="Bulk", last_name="User", email="bulk.user@buybetter.test",
      role="user",
    )
    self.assertEqual(created.email, "user2@buybetter.test")
    self.assertEqual(updated.email, "updated@buybetter.test")
    self.assertEqual(imported.email, "bulk.user@buybetter.test")

  def test_malformed_email_is_still_rejected(self):
    with self.assertRaisesRegex(ValidationError, "Enter a valid email address"):
      UserCreate(
        username="invalid", first_name="Invalid", last_name="User", email="not-an-email",
        role="user", temporary_password="abcde1",
      )


if __name__ == "__main__":
  unittest.main()
