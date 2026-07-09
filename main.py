import sys
import os
import argparse
from harvester.linkedin import run_scraper
from core.intelligence import IntelligenceAgent
from submission.workday import WorkdayFiller
from core.database import DatabaseManager

def main():
    parser = argparse.ArgumentParser(description="ApplyPilot: Automated Job Application Pipeline")
    parser.add_argument("--query", type=str, default=None, help="Job query keyword for search (overrides config)")
    parser.add_argument("--location", type=str, default=None, help="Location for job search (overrides config)")
    parser.add_argument("--mode", type=str, choices=["all", "scrape", "ai", "apply"], default="all", 
                        help="Operation mode: 'scrape' to search/extract, 'ai' to score/tailor, 'apply' to submit forms, 'all' to run everything")
    parser.add_argument("--submit", action="store_true", help="Disables dry-run mode and actually submits applications")
    parser.add_argument("--min-score", type=int, default=80, help="Minimum AI Match Score required to apply (0-100)")
    
    args = parser.parse_args()

    # Load defaults from config/profile.json if not specified
    import json
    profile_path = "config/profile.json"
    pref_job_titles = ["Software Engineer"]
    pref_location = "Dublin, Ireland"
    if os.path.exists(profile_path):
        try:
            with open(profile_path, "r") as f:
                profile_data = json.load(f)
                prefs = profile_data.get("preferences", {})
                if "job_titles" in prefs:
                    pref_job_titles = prefs["job_titles"]
                elif "job_title" in prefs:
                    pref_job_titles = [prefs["job_title"]]
                if "location" in prefs:
                    pref_location = prefs["location"]
        except Exception as e:
            print(f"Error loading profile preferences: {e}")

    print("=" * 60)
    print("               APPLYPILOT ENGINE INITIALIZED")
    print("=" * 60)
    
    if args.mode in ["all", "scrape"]:
        queries = [args.query] if args.query else pref_job_titles
        location = args.location if args.location else pref_location
        for q in queries:
            print(f"\n>>> Starting Loop 1: The Scout (Scraping LinkedIn for '{q}' in '{location}')")
            try:
                run_scraper(job_query=q, location=location)
            except Exception as e:
                print(f"Scraper error for query '{q}': {e}")
                if args.mode == "all":
                    print("Proceeding with existing database jobs...")

    if args.mode in ["all", "ai"]:
        print("\n>>> Starting Loop 2: The Brain (AI Scoring and Document Tailoring)")
        try:
            agent = IntelligenceAgent()
            agent.process_pending_jobs()
        except Exception as e:
            print(f"Intelligence Agent error: {e}")

    if args.mode in ["all", "apply"]:
        print(f"\n>>> Starting Loop 3: The Pilot (Applying to Scored Workday Jobs with Match Score >= {args.min_score})")
        try:
            dry_run = not args.submit
            filler = WorkdayFiller()
            filler.run_pilot(dry_run=dry_run, min_score=args.min_score)
        except Exception as e:
            print(f"Workday Automator error: {e}")

    # Auto-export database state to Excel-compatible CSV at the end of the cycle
    try:
        db = DatabaseManager()
        db.export_to_csv()
    except Exception as e:
        print(f"Failed to export Excel database: {e}")

    print("\n" + "=" * 60)
    print("               APPLYPILOT PIPELINE CYCLE COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()
