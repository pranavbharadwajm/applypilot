import sqlite3
import os
from contextlib import contextmanager

class DatabaseManager:
    def __init__(self, db_path="data/applypilot.db"):
        self.db_path = db_path
        self._initialize_db()

    @contextmanager
    def get_connection(self):
        """Safely yields a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row 
        try:
            yield conn
        finally:
            conn.close()

    def _initialize_db(self):
        """Creates tables if they don't exist."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company_name TEXT NOT NULL,
                    job_title TEXT NOT NULL,
                    job_url TEXT UNIQUE NOT NULL,
                    ats_type TEXT,
                    ai_score INTEGER,
                    status TEXT DEFAULT 'DISCOVERED',
                    resume_path TEXT,
                    cover_letter_path TEXT,
                    screenshot_path TEXT,
                    error_log TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS dynamic_qna (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER NOT NULL,
                    question_text TEXT NOT NULL,
                    ai_answer TEXT,
                    status TEXT DEFAULT 'PENDING',
                    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE
                )
            ''')
            conn.commit()

    def add_job(self, company_name, job_title, job_url, ats_type="Unknown"):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT INTO jobs (company_name, job_title, job_url, ats_type)
                    VALUES (?, ?, ?, ?)
                ''', (company_name, job_title, job_url, ats_type))
                conn.commit()
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                return None

    def update_job_details(self, job_id, company_name, job_title, ats_type):
        """Updates the placeholders with real data scraped from the job page."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE jobs 
                SET company_name = ?, job_title = ?, ats_type = ?
                WHERE id = ?
            ''', (company_name, job_title, ats_type, job_id))
            conn.commit()
            
    def get_pending_extraction_jobs(self):
        """Fetches jobs that need their details scraped."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, job_url FROM jobs 
                WHERE company_name = 'Pending Extraction'
            ''')
            return cursor.fetchall()

if __name__ == "__main__":
    db = DatabaseManager()
    print("Database initialized successfully at data/applypilot.db")