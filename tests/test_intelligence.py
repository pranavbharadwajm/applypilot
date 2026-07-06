import unittest
import os
import sys

# Ensure root path is in python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.database import DatabaseManager
from core.intelligence import IntelligenceAgent

class TestIntelligenceAgent(unittest.TestCase):
    def setUp(self):
        self.db_path = "data/test_applypilot.db"
        self.resume_path = "data/test_resume.txt"
        
        # Clean up any existing test DB/resume files
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        if os.path.exists(self.resume_path):
            os.remove(self.resume_path)
            
        self.db = DatabaseManager(self.db_path)
        
    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        if os.path.exists(self.resume_path):
            os.remove(self.resume_path)
        
        # Clean up cover letter and resume suggestions test files
        cl_path = "data/cover_letters/cover_letter_1.txt"
        sug_path = "data/cover_letters/resume_suggestions_1.txt"
        if os.path.exists(cl_path):
            os.remove(cl_path)
        if os.path.exists(sug_path):
            os.remove(sug_path)
        
        if os.path.exists("data/cover_letters"):
            try:
                os.rmdir("data/cover_letters")
            except OSError:
                pass

    def test_mock_scoring(self):
        # Insert a job
        job_desc = """We are looking for a Python Software Engineer with experience in Playwright and SQLite databases."""
        job_id = self.db.add_job("TechCorp", "Python Engineer", "http://example.com/job", "Easy Apply", job_desc)
        
        # Verify job details and description saved
        with self.db.get_connection() as conn:
            job = dict(conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone())
            self.assertEqual(job['company_name'], "TechCorp")
            self.assertEqual(job['job_description'], job_desc)

        # Run intelligence agent
        agent = IntelligenceAgent(db_path=self.db_path, resume_path=self.resume_path)
        agent.process_pending_jobs()

        # Check job was scored and status updated
        with self.db.get_connection() as conn:
            job = dict(conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone())
            self.assertEqual(job['status'], "PROCESSED")
            self.assertIsNotNone(job['ai_score'])
            self.assertGreaterEqual(job['ai_score'], 0)
            self.assertLessEqual(job['ai_score'], 100)
            self.assertTrue(os.path.exists(job['cover_letter_path']))
            self.assertTrue(os.path.exists(job['resume_path']))

if __name__ == "__main__":
    unittest.main()
