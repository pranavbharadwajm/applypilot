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
                apply_button = page.locator("button:has-text('Apply')").first
                apply_button_text = ""
                try:
                    if apply_button.count() > 0:
                        apply_button_text = apply_button.inner_text(timeout=5000)
                except Exception:
                    pass
                
                external_url = None
                if "Easy Apply" in apply_button_text:
                    ats_type = "Easy Apply"
                elif "Apply" in apply_button_text:
                    try:
                        print("  -> Clicking Apply to capture external redirect URL...")
                        original_url = page.url
                        new_page = None
                        try:
                            # Try to wait for a new page, but with a short timeout in case of in-page dialog or direct navigation
                            with page.context.expect_page(timeout=4000) as new_page_info:
                                apply_button.click()
                            new_page = new_page_info.value
                        except Exception:
                            pass

                        if new_page:
                            new_page.wait_for_load_state("domcontentloaded")
                            external_url = new_page.url
                            new_page.close()
                        else:
                            # Check if a safety redirect link or dialog appeared page-wide
                            time.sleep(2)
                            continue_link = page.locator('a[href*="safety/go"]').first
                            if continue_link.count() > 0:
                                print("  -> Captured safety redirect link page-wide...")
                                href = continue_link.get_attribute("href")
                                if href and "url=" in href:
                                    from urllib.parse import urlparse, parse_qs, unquote
                                    parsed = urlparse(href)
                                    queries = parse_qs(parsed.query)
                                    if "url" in queries:
                                        external_url = unquote(queries["url"][0])
                                        
                                # Try to close the dialog if visible so page remains clean
                                try:
                                    dialog = page.locator('[role="dialog"], .ip-modal').first
                                    if dialog.count() > 0:
                                        close_btn = dialog.locator('button[aria-label*="Dismiss"], button[aria-label*="Close"]').first
                                        if close_btn.count() > 0:
                                            close_btn.click()
                                            time.sleep(1)
                                except Exception:
                                    pass
                            elif page.url != original_url:
                                print("  -> Page navigated directly in the current tab...")
                                current_url = page.url
                                if "safety/go" in current_url or "url=" in current_url:
                                    from urllib.parse import urlparse, parse_qs, unquote
                                    parsed = urlparse(current_url)
                                    queries = parse_qs(parsed.query)
                                    if "url" in queries:
                                        external_url = unquote(queries["url"][0])
                                    else:
                                        external_url = current_url
                                else:
                                    external_url = current_url
                                
                                # Restore the original job details page
                                page.goto(original_url, wait_until="domcontentloaded")
                                time.sleep(2)

                        if external_url:
                            if "myworkdayjobs.com" in external_url or "workday" in external_url:
                                ats_type = "Workday"
                            elif "greenhouse.io" in external_url:
                                ats_type = "Greenhouse"
                            elif "lever.co" in external_url:
                                ats_type = "Lever"
                            else:
                                from urllib.parse import urlparse
                                ats_type = f"External ({urlparse(external_url).netloc})"
                        else:
                            ats_type = "External (Capture Failed)"

                    except Exception as redirect_error:
                        print(f"  -> Failed to capture external redirect: {redirect_error}")
                        ats_type = "External (Redirect Failed)"
                else:
                    ats_type = "Unknown"
                
                # Scrape job description using multiple fallback selectors
                description = None
                description_selectors = [
                    "[data-testid=\"expandable-text-box\"]",
                    ".jobs-description__content",
                    ".jobs-box__html-content",
                    "#job-details",
                    ".jobs-description",
                    ".show-more-less-html__markup",
                    "article"
                ]
                for selector in description_selectors:
                    try:
                        locator = page.locator(selector).first
                        if locator.count() > 0:
                            text = locator.inner_text().strip()
                            if text:
                                description = text
                                break
                    except Exception:
                        continue
                
                if description:
                    print(f"  -> Extracted: {title} at {company} [{ats_type}] (Description length: {len(description)})")
                else:
                    print(f"  -> Extracted: {title} at {company} [{ats_type}] (No description found)")
                
                db.update_job_details(job_id, company, title, ats_type, job_description=description, external_url=external_url)
                
            except Exception as e:
                print(f"  -> Complete failure on job {job_id}: {e}")
                
        print("\nExtraction complete! Closing browser...")
        context.close()

if __name__ == "__main__":
    run_scraper()