# ApplyPilot 🚀

An autonomous, end-to-end job application pipeline designed to scale high-quality, tailored job applications. Built with a three-loop resilient architecture, ApplyPilot leverages local LLMs (via Ollama) to bypass anti-bot systems, perform semantic keyword matching, write tailored cover letters, and automate form-filling on application portals.

---

## 🏗️ Architecture: The Three-Loop Design

ApplyPilot organizes its responsibilities into three decoupled loops to ensure fault tolerance and modular execution:

```mermaid
graph TD
    A[LinkedIn Scraper] -->|Loop 1: The Scout| B[(SQLite Database)]
    B -->|Loop 2: The Brain| C[Ollama Local LLM]
    C -->|Calculate Score & Write Cover Letter| B
    B -->|Loop 3: The Pilot| D[Workday Automator]
    D -->|Submit Application| E[Target Company Portal]
```

1. **Loop 1: The Scout (harvester)**
   - Leverages Playwright with persistent session cookies and stealth flags to search LinkedIn.
   - Extracts job listings, titles, company names, descriptions, and follows redirects to capture the direct Application Portal URL (e.g. Workday).
   
2. **Loop 2: The Brain (core/intelligence)**
   - Compares raw job descriptions against the candidate's master resume (`data/resumes/resume.txt`) using a local Ollama instance (`llama3.2`).
   - Generates a **Match Score (0-100)**, details matching/missing skills, drafts a tailored cover letter, and suggests resume bullet points modifications.
   
3. **Loop 3: The Pilot (submission)**
   - Reads your configuration profile (`config/profile.yaml`).
   - Registers/Logs in on target company Workday portals automatically.
   - Automates the multi-step form-filling, uploads your resume/cover letter, and optionally submits the application.

---

## 📁 Repository Structure

```text
ApplyPilot/
├── bin/                 # Executables (Local Ollama binary)
├── config/              # User Configuration
│   └── profile.yaml     # Personal profile details and credentials
├── core/                # Core Database & AI Orchestrator
│   ├── database.py      # DatabaseManager & Schema definitions
│   └── intelligence.py  # IntelligenceAgent (Ollama prompt engine)
├── harvester/           # Scrapers & Web Harvesters
│   └── linkedin.py      # Playwright LinkedIn Scout
├── submission/          # Submission Automators
│   └── workday.py       # Playwright Workday Form Filler
├── data/                # Local data storage (Git ignored)
│   ├── applypilot.db    # SQLite database file
│   ├── cover_letters/   # Scored cover letters & resume suggestions
│   ├── resumes/         # Master resume files
│   └── screenshots/     # Execution step screenshots for monitoring
├── tests/               # Unit and integration tests
├── main.py              # Main orchestrator CLI
└── requirements.txt     # Python Dependencies
```

---

## 🛠️ Setup & Installation

### 1. Prerequisites
Ensure you have **Python 3.12+** installed on your system.

### 2. Install Python Dependencies
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### 3. Initialize Ollama (Local LLM)
ApplyPilot is built to run fully locally to preserve privacy and keep API usage free.
Download Ollama and pull the default model:
```bash
# Start Ollama server in background
./bin/ollama serve &

# Pull Llama 3.2 model
./bin/ollama pull llama3.2
```

### 4. Setup Profile and Resume
1. **Resume**: Put your master resume text into `data/resumes/resume.txt`.
2. **Profile**: Update `config/profile.yaml` with your contact details, education history, and Workday credentials.

---

## 🚀 Execution & Command-Line Usage

You can run individual loops or the entire pipeline using the central orchestrator `main.py`.

### Run the Entire Pipeline (Default)
Scrapes LinkedIn, calculates AI match scores, generates cover letters, and fills out applications:
```bash
python main.py --query "Software Engineer" --location "Dublin, Ireland"
```

### Run Scraper (Loop 1) Only
```bash
python main.py --mode scrape --query "Python Developer" --location "Remote"
```

### Run AI Intelligence Scoring (Loop 2) Only
Processes all pending scraped jobs against your master resume:
```bash
python main.py --mode ai
```

### Run Submission Pilot (Loop 3) Only
Automates form-filling for already scored jobs:
```bash
# Dry-run mode (highly recommended, fills forms and takes screenshots without clicking final submit)
python main.py --mode apply --min-score 80

# Fully autonomous submission (will submit forms automatically while you are away)
python main.py --mode apply --min-score 85 --submit
```

---

## 📊 State Management & Monitoring
- **Database**: Open `data/applypilot.db` in any SQLite browser to inspect scraped postings, match scores, and status fields.
- **Monitoring**: Since the pilot runs autonomously, it captures screenshots of every major navigation step. Inspect `data/screenshots/` to verify submissions or debug failures.
