import sys
import argparse
from harvester.linkedin import run_scraper
from core.intelligence import IntelligenceAgent
from submission.workday import WorkdayFiller
from core.database import DatabaseManager

def main():
    parser = argparse.ArgumentParser(description="ApplyPilot: Automated Job Application Pipeline")
    parser.add_argument("--query", type=str, default="Software Engineer", help="Job query keyword for search")
    parser.add_argument("--location", type=str, default="Dublin, Ireland", help="Location for job search")
    parser.add_argument("--mode", type=str, choices=["all", "scrape", "ai", "apply"], default="all", 
                        help="Operation mode: 'scrape' to search/extract, 'ai' to score/tailor, 'apply' to submit forms, 'all' to run everything")
    parser.add_argument("--submit", action="store_true", help="Disables dry-run mode and actually submits applications")
    parser.add_argument("--min-score", type=int, default=80, help="Minimum AI Match Score required to apply (0-100)")
    
    args = parser.parse_args()

    print("=" * 60)
    print("               APPLYPILOT ENGINE INITIALIZED")
    print("=" * 60)
    
    if args.mode in ["all", "scrape"]:
        print(f"\n>>> Starting Loop 1: The Scout (Scraping LinkedIn for '{args.query}' in '{args.location}')")
        try:
            run_scraper(job_query=args.query, location=args.location)
        except Exception as e:
            print(f"Scraper error: {e}")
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
