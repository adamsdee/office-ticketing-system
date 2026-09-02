import unittest

from pydantic import ValidationError

from backend.schemas import PasswordChange, UserCreate
from backend.security import validate_password


class PasswordPolicyTests(unittest.TestCase):
  def test_six_characters_with_a_number_is_accepted(self):
    validate_password("abcde1")
    change = PasswordChange(current_password="old", new_password="abcde1")
    self.assertEqual(change.new_password, "abcde1")
    created = UserCreate(
      username="sample", first_name="Sample", last_name="User", email="sample@example.test",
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


if __name__ == "__main__":
  unittest.main()
