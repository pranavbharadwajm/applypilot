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
        """Creates tables if they don't exist and migrates schema if needed."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    company_name TEXT NOT NULL,
                    job_title TEXT NOT NULL,
                    job_url TEXT UNIQUE NOT NULL,
                    external_url TEXT,
                    ats_type TEXT,
                    ai_score INTEGER,
                    status TEXT DEFAULT 'DISCOVERED',
                    resume_path TEXT,
                    cover_letter_path TEXT,
                    screenshot_path TEXT,
                    error_log TEXT,
                    job_description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Migration check: add job_description column if it doesn't exist in existing DB
            cursor.execute("PRAGMA table_info(jobs)")
            columns = [info[1] for info in cursor.fetchall()]
            if 'job_description' not in columns:
                cursor.execute("ALTER TABLE jobs ADD COLUMN job_description TEXT")
            if 'external_url' not in columns:
                cursor.execute("ALTER TABLE jobs ADD COLUMN external_url TEXT")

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

    def add_job(self, company_name, job_title, job_url, ats_type="Unknown", job_description=None, external_url=None):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT INTO jobs (company_name, job_title, job_url, ats_type, job_description, external_url)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (company_name, job_title, job_url, ats_type, job_description, external_url))
                conn.commit()
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                return None

    def update_job_details(self, job_id, company_name, job_title, ats_type, job_description=None, external_url=None):
        """Updates the placeholders with real data scraped from the job page."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE jobs 
                SET company_name = ?, job_title = ?, ats_type = ?, job_description = ?, external_url = ?
                WHERE id = ?
            ''', (company_name, job_title, ats_type, job_description, external_url, job_id))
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

    def export_to_csv(self, csv_path="data/applications.csv"):
        """Exports the jobs table to an Excel-compatible CSV file."""
        import csv
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM jobs ORDER BY id DESC")
            rows = [dict(row) for row in cursor.fetchall()]
            
        os.makedirs(os.path.dirname(csv_path), exist_ok=True)
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            # Write headers
            writer.writerow([
                "ID", "Company Name", "Job Title", "Job URL", "External URL", 
                "ATS Type", "AI Score", "Status", "Resume Suggestions Path", 
                "Cover Letter Path", "Screenshot Path", "Error Log", "Created At"
            ])
            for r in rows:
                writer.writerow([
                    r.get("id"), r.get("company_name"), r.get("job_title"), 
                    r.get("job_url"), r.get("external_url"), r.get("ats_type"), 
                    r.get("ai_score"), r.get("status"), r.get("resume_path"),
                    r.get("cover_letter_path"), r.get("screenshot_path"), 
                    r.get("error_log"), r.get("created_at")
                ])
        print(f"Exported database state to Excel-compatible CSV at: {csv_path}")

if __name__ == "__main__":
    db = DatabaseManager()
    print("Database initialized successfully at data/applypilot.db")