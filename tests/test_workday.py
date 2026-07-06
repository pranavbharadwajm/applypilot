import unittest
import os
import sys

# Ensure root path is in python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from submission.workday import WorkdayFiller

class TestWorkdayFiller(unittest.TestCase):
    def setUp(self):
        self.profile_path = "config/profile.json"

    def test_profile_loading(self):
        self.assertTrue(os.path.exists(self.profile_path))
        filler = WorkdayFiller(profile_path=self.profile_path)
        profile = filler.profile
        self.assertIn('personal_info', profile)
        self.assertTrue(len(profile['personal_info']['first_name']) > 0)
        self.assertTrue(len(profile['personal_info']['last_name']) > 0)
        self.assertTrue(len(profile['personal_info']['workday_username']) > 0)

if __name__ == "__main__":
    unittest.main()
