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
        self._ensure_icons()
        
        # Load profile configurations
        self.profile_path = "config/profile.json"
        self.profile_data = {}
        if os.path.exists(self.profile_path):
            try:
                with open(self.profile_path, "r") as f:
                    self.profile_data = json.load(f)
            except Exception as e:
                print(f"Error loading profile config: {e}")

    def _ensure_directories(self):
        os.makedirs("data/cover_letters", exist_ok=True)
        os.makedirs("data/resumes/tailored", exist_ok=True)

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

    def _ensure_icons(self):
        icons = {
            "linkedin.png": self._draw_linkedin_icon,
            "email.png": self._draw_email_icon,
            "portfolio.png": self._draw_portfolio_icon,
            "github.png": self._draw_github_icon
        }
        for filename, draw_func in icons.items():
            path = os.path.join("data/resumes", filename)
            if not os.path.exists(path):
                print(f"Generating icon {filename} using PIL...")
                try:
                    img = draw_func()
                    img.save(path)
                except Exception as e:
                    print(f"Error generating {filename}: {e}. Creating fallback.")
                    self._write_fallback_png(path)

    def _draw_linkedin_icon(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([4, 4, 60, 60], radius=10, fill=(0, 119, 181, 255))
        draw.rectangle([18, 16, 24, 22], fill=(255, 255, 255, 255))
        draw.rectangle([18, 26, 24, 48], fill=(255, 255, 255, 255))
        draw.rectangle([28, 26, 34, 48], fill=(255, 255, 255, 255))
        draw.rectangle([34, 26, 46, 32], fill=(255, 255, 255, 255))
        draw.rectangle([40, 32, 46, 48], fill=(255, 255, 255, 255))
        return img

    def _draw_email_icon(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([6, 12, 58, 52], radius=6, fill=(80, 80, 80, 255))
        draw.polygon([(8, 14), (32, 34), (56, 14)], fill=(120, 120, 120, 255))
        draw.line([(6, 50), (28, 30)], fill=(200, 200, 200, 255), width=2)
        draw.line([(58, 50), (36, 30)], fill=(200, 200, 200, 255), width=2)
        return img

    def _draw_portfolio_icon(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse([8, 8, 56, 56], outline=(80, 80, 80, 255), width=4)
        draw.line([(8, 32), (56, 32)], fill=(80, 80, 80, 255), width=3)
        draw.arc([8, 16, 56, 48], 0, 360, fill=(80, 80, 80, 255), width=3)
        draw.line([(32, 8), (32, 56)], fill=(80, 80, 80, 255), width=3)
        draw.ellipse([20, 8, 44, 56], outline=(80, 80, 80, 255), width=3)
        return img

    def _draw_github_icon(self):
        from PIL import Image, ImageDraw
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse([4, 4, 60, 60], fill=(36, 41, 47, 255))
        draw.ellipse([20, 24, 44, 46], fill=(255, 255, 255, 255))
        draw.polygon([(18, 20), (26, 26), (20, 30)], fill=(255, 255, 255, 255))
        draw.polygon([(46, 20), (38, 26), (44, 30)], fill=(255, 255, 255, 255))
        draw.ellipse([24, 40, 40, 56], fill=(255, 255, 255, 255))
        return img

    def _write_fallback_png(self, path):
        import base64
        fallback_b64 = b"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
        with open(path, "wb") as f:
            f.write(base64.b64decode(fallback_b64))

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
            
            # Remove leading 'json' or 'JSON' label if it was captured inside the block
            json_str = json_str.strip()
            if json_str.lower().startswith("json"):
                json_str = json_str[4:].strip()
                
            data = json.loads(json_str)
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

    def _escape_latex(self, text):
        if not isinstance(text, str):
            text = str(text)
        # First escape backslash (must be first!)
        text = text.replace("\\", "\\textbackslash{}")
        # Escape other special LaTeX chars
        for char in ["_", "&", "%", "$", "#", "{", "}"]:
            text = text.replace(char, f"\\{char}")
        return text

    def _substitute_profile_details(self, latex_code):
        personal = self.profile_data.get("personal_info", {})
        links = self.profile_data.get("links", {})
        
        name = f"{personal.get('first_name', '')} {personal.get('last_name', '')}".strip() or "Pranav Bharadwaj M"
        email = personal.get("email", "") or "pranavbharadwajm@gmail.com"
        phone = personal.get("phone", "") or "+91-78994 89188"
        location = f"{personal.get('city', '')}, {personal.get('country', '')}".strip(", ") or "Bengaluru, India"
        
        linkedin = links.get("linkedin", "") or "https://www.linkedin.com/in/pranav-bharadwajm/"
        portfolio = links.get("portfolio", "") or "https://pranavbharadwajm.com"
        github = links.get("github", "") or "https://github.com/pranavbharadwajm"
        
        # Clean URLs to show as text
        linkedin_text = linkedin.replace("https://", "").replace("http://", "").replace("www.", "")
        portfolio_text = portfolio.replace("https://", "").replace("http://", "").replace("www.", "")
        github_text = github.replace("https://", "").replace("http://", "").replace("www.", "")
        
        if linkedin_text.endswith("/"):
            linkedin_text = linkedin_text[:-1]
        if portfolio_text.endswith("/"):
            portfolio_text = portfolio_text[:-1]
        if github_text.endswith("/"):
            github_text = github_text[:-1]
            
        replacements = {
            "%NAME%": name,
            "%EMAIL%": email,
            "%PHONE%": phone,
            "%LOCATION%": location,
            "%LINKEDIN%": linkedin,
            "%LINKEDIN_TEXT%": linkedin_text,
            "%PORTFOLIO%": portfolio,
            "%PORTFOLIO_TEXT%": portfolio_text,
            "%GITHUB%": github,
            "%GITHUB_TEXT%": github_text
        }
        
        for placeholder, value in replacements.items():
            val_escaped = value
            if placeholder in ["%NAME%", "%LOCATION%", "%PHONE%", "%LINKEDIN_TEXT%", "%PORTFOLIO_TEXT%", "%GITHUB_TEXT%"]:
                val_escaped = self._escape_latex(val_escaped)
            latex_code = latex_code.replace(placeholder, val_escaped)
            
        return latex_code

    def generate_latex_resume(self, job_id, job_title, company_name, job_desc, resume_text, template_text):
        # Substitute profile details in template before prompting
        prepopulated_template = self._substitute_profile_details(template_text)
        
        prompt = f"""
Analyze the Job Description and the Candidate's Resume to tailor the candidate's resume bullet points and skills list for this specific job.
Return a JSON object containing the tailored content for the following placeholders. Each bullet point should be professional, active-verb led, and highlight relevant keywords and requirements from the Job Description where possible, based strictly on the experiences in the candidate's resume. Do not invent details not supported by the resume.

Placeholders to fill:
- "%APERIO_BULLET_1%": Bullet point highlighting relevant market entry strategy/expansion tasks at Aperio Hub.
- "%APERIO_BULLET_2%": Second bullet point for Aperio Hub.
- "%APERIO_BULLET_3%": Third bullet point for Aperio Hub.
- "%SIEMENS_BULLET_1%": Bullet point highlighting test automation/pipelines/Excel/scrum tasks at Siemens Energy.
- "%SIEMENS_BULLET_2%": Second bullet point for Siemens Energy.
- "%SIEMENS_BULLET_3%": Third bullet point for Siemens Energy.
- "%K2_BULLET_1%": Bullet point highlighting sales/outreach tasks at K2 Learning.
- "%K2_BULLET_2%": Second bullet point for K2 Learning.
- "%BCG_PROJECT_DESC%": Description of BCG Strategy Consulting Simulation tasks.
- "%WRITING_PORTFOLIO_DESC%": Description of Business & Strategy Writing Portfolio.
- "%NOVAX_DESC%": Description of Team Coordinator role at Nova-X.
- "%LP_DESC%": Description of Volunteer Supervisor role at Linkin Park World Tour.
- "%BUSINESS_SKILLS%": Tailored list of business & strategy skills (e.g. Market Research, Business Analysis).
- "%ANALYTICS_SKILLS%": Tailored list of analytics & tools skills (e.g. Advanced MS Excel, Python).
- "%PROJECT_SKILLS%": Tailored list of project & delivery skills (e.g. Agile & Scrum, Jira).

Job Title: {job_title}
Company: {company_name}

Job Description:
{job_desc}

Resume Info:
{resume_text}

Return your answer ONLY as a JSON object inside a ```json ``` block with the placeholder keys and their tailored values.
"""
        system_prompt = "You are a professional resume writer and recruitment specialist. You output ONLY valid JSON inside a markdown block. No conversational filler."
        response = self.query_ollama(prompt, system_prompt)
        
        # Parse JSON
        replacements = {}
        try:
            match = re.search(r"```(?:json)?\s*(.*?)\s*```", response, re.DOTALL)
            json_str = match.group(1) if match else response
            json_str = json_str.strip()
            if json_str.lower().startswith("json"):
                json_str = json_str[4:].strip()
            replacements = json.loads(json_str)
        except Exception as e:
            print(f"Failed to parse tailored placeholders JSON: {e}. Raw response: {response}")

        # Perform replacements on the template
        latex_code = prepopulated_template
        for key, value in replacements.items():
            placeholder = key
            if not placeholder.startswith("%"):
                placeholder = f"%{placeholder}"
            if not placeholder.endswith("%"):
                placeholder = f"{placeholder}%"
            
            if isinstance(value, list):
                value = ", ".join([str(item) for item in value])
            
            escaped_val = self._escape_latex(value)
            latex_code = latex_code.replace(placeholder, escaped_val)
            
        # Sanitize company name and job title to build a descriptive filename
        clean_company = re.sub(r'[^a-zA-Z0-9\-_ ]', '', company_name).strip().replace(' ', '_')
        clean_title = re.sub(r'[^a-zA-Z0-9\-_ ]', '', job_title).strip().replace(' ', '_')
        file_base = f"{clean_company}-{clean_title}"
        file_base = re.sub(r'_+', '_', file_base)
        
        tex_path = f"data/resumes/tailored/{file_base}.tex"
        with open(tex_path, "w") as f:
            f.write(latex_code)
            
        print(f"  -> Generated LaTeX source: {tex_path}")
        
        # Compile using pdflatex
        import subprocess
        pdf_path = f"data/resumes/tailored/{file_base}.pdf"
        try:
            # We run pdflatex. We pass -interaction=nonstopmode so it doesn't prompt for input on errors.
            cmd = ["pdflatex", "-interaction=nonstopmode", f"-output-directory=data/resumes/tailored", tex_path]
            # Redirect stdout to a log file or null
            result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            if os.path.exists(pdf_path):
                print(f"  -> Successfully compiled PDF: {pdf_path}")
            else:
                print(f"  -> Warning: pdflatex completed but PDF file was not generated.")
                pdf_path = None
        except Exception as compile_err:
            print(f"  -> Failed to compile LaTeX resume: {compile_err}")
            pdf_path = None
        finally:
            # Cleanup intermediate LaTeX files (.aux, .log, .out, and .tex)
            for ext in [".aux", ".log", ".out", ".tex"]:
                file_to_del = f"data/resumes/tailored/{file_base}{ext}"
                if os.path.exists(file_to_del):
                    try:
                        os.remove(file_to_del)
                    except Exception as e:
                        print(f"Failed to remove intermediate file {file_to_del}: {e}")
        return pdf_path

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

        # Check if LaTeX template exists
        template_path = "data/resumes/resumetemplate.tex"
        template_text = None
        if os.path.exists(template_path):
            with open(template_path, "r") as f:
                template_text = f.read()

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

            # 3. Dynamic LaTeX Resume Compile or Suggestions
            resume_path_to_save = None
            if template_text:
                print("  -> Compiling dynamically tailored LaTeX resume...")
                resume_path_to_save = self.generate_latex_resume(job_id, title, company, desc, resume_text, template_text)
            
            # If LaTeX compilation failed or wasn't used, fallback to saving suggestions text path
            if not resume_path_to_save:
                suggestions = self.generate_resume_adjustments(desc, resume_text)
                sug_path = f"data/cover_letters/resume_suggestions_{job_id}.txt"
                with open(sug_path, "w") as f:
                    f.write(suggestions)
                resume_path_to_save = sug_path
                print(f"  -> Generated Resume Suggestions text file: {sug_path}")

            # Update job status in database
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE jobs 
                    SET ai_score = ?, cover_letter_path = ?, resume_path = ?, status = 'PROCESSED'
                    WHERE id = ?
                ''', (score, cl_path, resume_path_to_save, job_id))
                conn.commit()
            print(f"  -> Database updated for job ID {job_id}")

if __name__ == "__main__":
    agent = IntelligenceAgent()
    agent.process_pending_jobs()
