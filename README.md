# ApplyPilot 🚀
### *The Autonomous, Low-Overhead Enterprise Job Application Engine*

ApplyPilot is a resilient, three-loop autonomous agent pipeline designed to automate high-fidelity job applications, maximize interview conversion rates, and minimize human time overhead. By decoupling job discovery, local LLM evaluation, and browser-level automation, the system achieves consistent compliance, absolute data privacy, and robust execution.

---

## 📈 Strategic Business Outcomes

Instead of simply automating clicks, ApplyPilot behaves like a personalized talent agency, delivering tangible efficiency gains:

*   **90% Reduction in Application Overhead:** Shrinks a typically high-friction job search into a passive queue-monitoring task.
*   **Zero-Cost Tailoring at Scale:** Generates unique, bespoke cover letters and compiles PDF resumes customized to specific target profiles with no external API charges.
*   **Complete Data Privacy (100% On-Premise):** Processes sensitive resume information, contact details, and credentials locally, mitigating data leaks and third-party AI tracking risk.
*   **Resiliency & Anti-Lockout Defense:** Bypasses aggressive anti-bot detection systems on job boards, ensuring account safety.

---

## 🏗️ Architecture: The Resilient Three-Loop Design

To prevent system failures in one phase from breaking the entire application pipeline, ApplyPilot is built on a decoupled **three-loop architecture** connected by a transactional SQLite state layer:

```mermaid
graph TD
    A[LinkedIn Scraper] -->|Loop 1: The Scout| B[(SQLite Database State)]
    B -->|Loop 2: The Brain| C[Local Ollama / Llama 3.2]
    C -->|AI Match Score & Tailored PDFs| B
    B -->|Loop 3: The Pilot| D[Stealth Workday Automator]
    D -->|Submit Application| E[Target Company Portal]
```

1.  **Loop 1: The Scout (`harvester/`)**
    *   Uses Playwright with custom evasive profiles, persistent sessions, and Chromium-level flag overrides.
    *   Identifies open vacancies, extracts details, and captures redirect URLs.
2.  **Loop 2: The Brain (`core/intelligence.py`)**
    *   Compares raw postings to candidate credentials using a local Llama model.
    *   Calculates compatibility scores, formats resume suggestions, drafts cover letters, and compiles LaTeX source files directly into tailored PDFs.
3.  **Loop 3: The Pilot (`submission/`)**
    *   Pipes targeted jobs into automated application systems.
    *   Auto-logs into applicant portals, completes complex forms, uploads tailored assets, and executes dry-runs or final submissions.

---

## 🎯 Architecture & Decision-Making Explanations

### 1. Why Local AI Models (Ollama + Llama 3.2)?
*   **Data Integrity & Privacy:** Traditional cloud LLM calls send candidate information (contact numbers, home addresses, employment history) to third-party endpoints. Running a local instance of `llama3.2` ensures all data remains on your host.
*   **Predictable Economics:** Free-tier cloud LLMs have rate limits, and paid versions scale dynamically with usage. Local deployment permits unlimited evaluations.
*   **Deterministic JSON Interfacing:** Using specialized system prompts and low-temperature parameters (`temperature: 0.2`), Llama 3.2 consistently returns structured JSON schemas, allowing the database to ingest scores and skills lists without parsing errors.

### 2. Ensuring Data Integrity & Process Idempotency
*   **Relational Database State Machine:** We use SQLite to track jobs from `DISCOVERED` $\rightarrow$ `PROCESSED` $\rightarrow$ `SUBMITTED` $\rightarrow$ `FAILED`.
*   **Duplicate Prevention:** A `UNIQUE` constraint on the job URL prevents double applications, protecting candidate reputation.
*   **Transactional Isolation:** Python context managers enforce connection lifecycle management (`get_connection()`), preventing database locks during high-throughput scraping or submission processes.

### 3. Evading Anti-Bot Mitigations (Stealth Execution)
*   **Blink Feature Manipulation:** LinkedIn and Workday track automatic browsers through signatures like `navigator.webdriver`. Playwright configuration injects arguments to disable `--enable-automation` and `--disable-blink-features=AutomationControlled`.
*   **Persistent Context & Cookie Session Store:** Reuses local browser sessions. The agent prompts for manual human interaction only when session cookies expire, maintaining a natural usage pattern.

### 4. Minimizing Human Time Investment
*   **Threshold-Based Gating:** Candidates specify a score filter (e.g., `--min-score 85`). The system drops mismatched opportunities and processes only high-probability fits.
*   **Automated LaTeX PDF Compilation:** Generates structured LaTeX, updates sections dynamically using matched skills, and invokes `pdflatex` to output production-ready PDF resumes programmatically.
*   **Visual Audit Logging:** Loop 3 takes sequential screenshots of form-filling milestones (`data/screenshots/`), allowing users to audit applications asynchronously without watching the browser.

---

## 📁 Repository Structure

```text
ApplyPilot/
├── bin/                 # Executables (Local Ollama binaries)
├── config/              # User Configuration
│   └── profile.yaml     # Personal profile details and credentials
├── core/                # Database Operations & AI Intelligence
│   ├── database.py      # SQLite Schema definitions & context managers
│   └── intelligence.py  # LLM prompts, LaTeX builder & PDF compiler
├── harvester/           # Scrapers & Web Harvesters
│   └── linkedin.py      # Playwright LinkedIn Scout with cookie bypass
├── submission/          # Submission Automators
│   └── workday.py       # Playwright Workday Form Filler
├── data/                # Local data storage (Git ignored)
│   ├── applypilot.db    # SQLite database file
│   ├── cover_letters/   # Scored cover letters & resume suggestions
│   ├── resumes/         # Master resume files & compiled tailored PDFs
│   └── screenshots/     # Execution step screenshots for monitoring
├── tests/               # Unit and integration tests
├── main.py              # Main orchestrator CLI
└── requirements.txt     # Python Dependencies
```


