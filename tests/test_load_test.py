import unittest

from scripts.load_test import percentile


class LoadTestHelpersTests(unittest.TestCase):
  def test_percentile_uses_nearest_rank(self):
    self.assertEqual(percentile([10, 20, 30, 40], 0.50), 20)
    self.assertEqual(percentile([10, 20, 30, 40], 0.95), 40)

  def test_percentile_handles_empty_input(self):
    self.assertEqual(percentile([], 0.95), 0.0)


if __name__ == "__main__":
  unittest.main()
