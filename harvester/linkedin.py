import sys
import os
import time
from playwright.sync_api import sync_playwright
from urllib.parse import urljoin

# Add the root directory to the system path so we can import our database
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.database import DatabaseManager

def run_scraper(job_query="Management", location="Dublin, Ireland"):
    db = DatabaseManager()
    
    with sync_playwright() as p:
        print("Launching browser...")
        context = p.chromium.launch_persistent_context(
            user_data_dir="data/browser_profile",
            headless=False,
            viewport={"width": 1280, "height": 720},
            args=["--disable-blink-features=AutomationControlled"],
            ignore_default_args=["--enable-automation"]
        )
        
        page = context.new_page()
        page.goto("https://www.linkedin.com/")
        
        # --- FULLY AUTOMATED SMART LOGIN CHECK ---
        print("Checking login session...")
        try:
            page.wait_for_selector(".global-nav__me", timeout=5000)
            print("Session found! Bypassing manual login.")
        except:
            print("\n--- ACTION REQUIRED ---")
            print("Session not found. Please log in manually in the browser window.")
            # Wait up to 60 seconds for the URL to change to the feed
            page.wait_for_url("https://www.linkedin.com/feed/", timeout=60000)
            print("Login successful! Continuing...")
        
        print(f"\nSearching for {job_query} roles in {location}...")
        search_url = f"https://www.linkedin.com/jobs/search/?keywords={job_query}&location={location}"
        page.goto(search_url)
        time.sleep(3) 
        
        job_links = []
        cards = page.locator(".job-card-container__link").all()
        
        for card in cards[:10]:
            href = card.get_attribute("href")
            if href:
                clean_url = href.split('?')[0] 
                absolute_url = urljoin("https://www.linkedin.com", clean_url)
                job_links.append(absolute_url)
                
        print(f"Found {len(job_links)} jobs. Saving links...")
        for link in job_links:
            db.add_job(
                company_name="Pending Extraction", 
                job_title="Pending Extraction", 
                job_url=link, 
                ats_type="Unknown"
            )
            
        # --- FIX 2: BULLETPROOF EXTRACTION ---
        print("\nStarting extraction phase...")
        pending_jobs = db.get_pending_extraction_jobs()
        
        for job in pending_jobs:
            job_id = job['id']
            url = job['job_url']
            
            print(f"Scraping job ID {job_id}...")
            # wait_until="domcontentloaded" tells Playwright to wait for the HTML framework
            page.goto(url, wait_until="domcontentloaded") 
            
            try:
                # Wait for the page title to fully populate
                page.wait_for_function("document.title.includes('LinkedIn')", timeout=10000)
                page_title = page.title()
                
                # Parse the highly structured SEO title
                parts = page_title.split('|')
                title = parts[0].strip()
                # The company is almost always the second-to-last item before "LinkedIn"
                company = parts[-2].strip() if len(parts) > 2 else "Unknown Company"
                
                # Look for the Apply buttons using raw text rather than fragile CSS classes
                apply_button_text = page.locator("button:has-text('Apply')").first.inner_text(timeout=5000)
                
                if "Easy Apply" in apply_button_text:
                    ats_type = "Easy Apply"
                else:
                    ats_type = "External (Pending ATS Detect)"
                    
                print(f"  -> Extracted: {title} at {company} [{ats_type}]")
                db.update_job_details(job_id, company, title, ats_type)
                
            except Exception as e:
                print(f"  -> Complete failure on job {job_id}: {e}")
                
        print("\nExtraction complete! Closing browser...")
        context.close()

if __name__ == "__main__":
    run_scraper()