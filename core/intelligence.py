import json
import os
import requests
import re
import sys

# Ensure root path is in python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.database import DatabaseManager

class IntelligenceAgent:
    def __init__(self, db_path="data/applypilot.db", model_name="llama3.2", ollama_url="http://localhost:11434", resume_path="data/resumes/resume.txt"):
        self.db = DatabaseManager(db_path)
        self.model_name = model_name
        self.ollama_url = ollama_url
        self.resume_path = resume_path
        self._ensure_directories()
        self._ensure_resume()

    def _ensure_directories(self):
        os.makedirs("data/cover_letters", exist_ok=True)
        os.makedirs("data/resumes", exist_ok=True)

    def _ensure_resume(self):
        if not os.path.exists(self.resume_path):
            default_resume = """Pranav Bharadwaj
Email: pranav@example.com | Phone: +353 87 123 4567 | Dublin, Ireland

SUMMARY
Results-driven Software Engineer with experience in Python, automated systems, web scraping, and database management. Skilled in building scalable automation pipelines and integrating LLMs.

EXPERIENCE
Software Engineer | Automation Corp (2024 - Present)
- Designed and built end-to-end Python automation scripts using Playwright, reducing data collection cycles by 40%.
- Implemented robust SQLite database architectures and migrations for workflow state tracking.
- Secured pipelines using stealth features and proxy rotation to bypass bot detectors.

Junior Software Developer | Tech Solutions (2022 - 2024)
- Developed and maintained RESTful APIs in Python/FastAPI.
- Managed relational databases and wrote complex SQL queries.
- Participated in Agile development and code reviews.

SKILLS
Programming: Python, SQL, JavaScript, HTML/CSS
Tools & Tech: Git, Docker, Playwright, SQLite, PostgreSQL, Ollama
Core Competencies: Web Scraping, Test Automation, LLM Integration, Database Schema Design
"""
            with open(self.resume_path, "w") as f:
                f.write(default_resume)
            print(f"Created default master resume at {self.resume_path}")

    def query_ollama(self, prompt, system_prompt="You are a helpful assistant."):
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {
                "temperature": 0.2
            }
        }
        try:
            response = requests.post(f"{self.ollama_url}/api/generate", json=payload, timeout=180)
            if response.status_code == 200:
                return response.json().get("response", "")
            else:
                print(f"Ollama error (status {response.status_code}): {response.text}")
                return ""
        except Exception as e:
            print(f"Failed to query Ollama: {e}")
            return ""

    def calculate_match_score(self, job_title, company_name, job_desc, resume_text):
        prompt = f"""
Compare the following Job Description against the Resume and calculate a match score.
Return your answer ONLY as a JSON object inside a ```json ``` block with these keys:
- "match_score": integer between 0 and 100
- "reason": brief explanation (2-3 sentences)
- "matching_skills": list of strings
- "missing_skills": list of strings

Job Title: {job_title}
Company: {company_name}

Job Description:
{job_desc}

Resume:
{resume_text}
"""
        system_prompt = "You are an AI recruitment specialist. You analyze resumes against job descriptions to assess suitability. You must strictly output valid JSON in a markdown block."
        response = self.query_ollama(prompt, system_prompt)
        
        # Parse JSON
        try:
            match = re.search(r"```(?:json)?\s*(.*?)\s*```", response, re.DOTALL)
            if match:
                json_str = match.group(1)
            else:
                json_match = re.search(r"(\{.*\})", response, re.DOTALL)
                json_str = json_match.group(1) if json_match else response
            data = json.loads(json_str.strip())
            return data
        except Exception as e:
            print(f"Failed to parse match score JSON: {e}. Raw response: {response}")
            # fallback
            return {
                "match_score": 50,
                "reason": "Failed to parse LLM response. Defaulting score.",
                "matching_skills": [],
                "missing_skills": []
            }

    def generate_cover_letter(self, job_title, company_name, job_desc, resume_text):
        prompt = f"""
Write a professional, tailored, single-page cover letter (under 300 words) from the candidate to the hiring team at {company_name} for the '{job_title}' role.
Draw on experience and skills listed in the resume that match the job description. Do not invent details not present in the resume.

Job Description:
{job_desc}

Resume:
{resume_text}
"""
        system_prompt = f"You are a professional cover letter writer. Write a tailored, persuasive cover letter. Return only the letter, no conversational filler."
        return self.query_ollama(prompt, system_prompt).strip()

    def generate_resume_adjustments(self, job_desc, resume_text):
        prompt = f"""
Review the resume against the job description and suggest 2-3 bullet-point adjustments or additions to emphasize keywords and requirements from the job description.
Return the suggestions in a clear bulleted format.

Job Description:
{job_desc}

Resume:
{resume_text}
"""
        system_prompt = "You are a professional resume writer. Return only the bulleted suggestions, no conversational filler."
        return self.query_ollama(prompt, system_prompt).strip()

    def process_pending_jobs(self):
        # Fetch jobs where status is DISCOVERED and job_description is not NULL
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, company_name, job_title, job_url, job_description 
                FROM jobs 
                WHERE status = 'DISCOVERED' AND job_description IS NOT NULL AND job_description != ''
            ''')
            jobs = [dict(row) for row in cursor.fetchall()]

        if not jobs:
            print("No pending jobs to process.")
            return

        with open(self.resume_path, "r") as f:
            resume_text = f.read()

        for job in jobs:
            job_id = job['id']
            company = job['company_name']
            title = job['job_title']
            desc = job['job_description']

            print(f"\nProcessing AI matching for job ID {job_id}: {title} at {company}...")
            
            # 1. Match Score
            match_data = self.calculate_match_score(title, company, desc, resume_text)
            score = match_data.get("match_score", 0)
            reason = match_data.get("reason", "")
            print(f"  -> Match Score: {score}/100. Reason: {reason}")
            
            # 2. Cover Letter
            cover_letter = self.generate_cover_letter(title, company, desc, resume_text)
            cl_path = f"data/cover_letters/cover_letter_{job_id}.txt"
            with open(cl_path, "w") as f:
                f.write(cover_letter)
            print(f"  -> Generated Cover Letter: {cl_path}")

            # 3. Suggest Resume adjustments
            suggestions = self.generate_resume_adjustments(desc, resume_text)
            sug_path = f"data/cover_letters/resume_suggestions_{job_id}.txt"
            with open(sug_path, "w") as f:
                f.write(suggestions)
            print(f"  -> Generated Resume Suggestions: {sug_path}")

            # Update job status in database
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE jobs 
                    SET ai_score = ?, cover_letter_path = ?, resume_path = ?, status = 'PROCESSED'
                    WHERE id = ?
                ''', (score, cl_path, sug_path, job_id))
                conn.commit()
            print(f"  -> Database updated for job ID {job_id}")

if __name__ == "__main__":
    agent = IntelligenceAgent()
    agent.process_pending_jobs()
