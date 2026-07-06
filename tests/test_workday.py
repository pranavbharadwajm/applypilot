import unittest
import os
import sys

# Ensure root path is in python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from submission.workday import WorkdayFiller

class TestWorkdayFiller(unittest.TestCase):
    def setUp(self):
        self.profile_path = "config/profile.yaml"

    def test_profile_loading(self):
        self.assertTrue(os.path.exists(self.profile_path))
        filler = WorkdayFiller(profile_path=self.profile_path)
        profile = filler.profile
        self.assertIn('personal_info', profile)
        self.assertEqual(profile['personal_info']['first_name'], "John")
        self.assertEqual(profile['personal_info']['last_name'], "Doe")
        self.assertEqual(profile['personal_info']['workday_username'], "johndoe_applypilot@example.com")

if __name__ == "__main__":
    unittest.main()
