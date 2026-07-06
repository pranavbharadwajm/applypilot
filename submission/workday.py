import os
import sys
import yaml
import time
import traceback
from playwright.sync_api import sync_playwright
from core.database import DatabaseManager

# Add workspace root to python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class WorkdayFiller:
    def __init__(self, db_path="data/applypilot.db", profile_path="config/profile.yaml"):
        self.db = DatabaseManager(db_path)
        self.profile_path = profile_path
        self.profile = self._load_profile()
        os.makedirs("data/screenshots", exist_ok=True)
        os.makedirs("data/logs", exist_ok=True)

    def _load_profile(self):
        if not os.path.exists(self.profile_path):
            raise FileNotFoundError(f"Profile config not found at {self.profile_path}")
        with open(self.profile_path, "r") as f:
            return yaml.safe_load(f)

    def apply_to_job(self, job_id, external_url, dry_run=True):
        print(f"\n[Workday] Starting application automation for Job ID {job_id}...")
        print(f"Target URL: {external_url}")

        with sync_playwright() as p:
            # Launch persistent or standard browser to simulate human interaction
            browser = p.chromium.launch(
                headless=True,  # Running in background
                args=["--disable-blink-features=AutomationControlled"]
            )
            context = browser.new_context(
                viewport={"width": 1280, "height": 800},
                user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = context.new_page()

            try:
                # Step 1: Navigate to Job posting URL
                page.goto(external_url, wait_until="domcontentloaded")
                time.sleep(3)
                self._take_screenshot(page, job_id, "01_job_page")

                # Step 2: Click Apply button
                apply_button = page.locator('a:has-text("Apply"), button:has-text("Apply")').first
                if apply_button.count() == 0:
                    raise Exception("Could not find 'Apply' button on the landing page.")
                apply_button.click()
                time.sleep(3)
                self._take_screenshot(page, job_id, "02_apply_options")

                # Step 3: Select Apply Manually to allow full automated input control
                apply_manually = page.locator('a:has-text("Apply Manually"), button:has-text("Apply Manually")').first
                if apply_manually.count() > 0:
                    apply_manually.click()
                    time.sleep(3)
                
                self._take_screenshot(page, job_id, "03_auth_page")

                # Step 4: Handle Authentication or Registration
                self._handle_auth(page, job_id)
                time.sleep(4)
                self._take_screenshot(page, job_id, "04_dashboard")

                # Step 5: Process Form Steps (looping until Review/Submit page)
                step_num = 5
                while True:
                    # Check if we are on the Review/Submit page
                    submit_button = page.locator('button:has-text("Submit"), [data-automation-id="bottom-navigation-next-button"]:has-text("Submit")').first
                    next_button = page.locator('[data-automation-id="bottom-navigation-next-button"]').first

                    if next_button.count() == 0 and submit_button.count() == 0:
                        print("  -> Reached end of form flow or stuck on page.")
                        break

                    # Fill whatever page we are on
                    self._fill_current_step(page, job_id)
                    time.sleep(2)
                    self._take_screenshot(page, job_id, f"{step_num:02d}_filled")

                    if submit_button.count() > 0 and next_button.inner_text().strip().lower() == "submit":
                        print("  -> Reached the final Submission Page.")
                        if dry_run:
                            print("  -> [DRY RUN] Bypassing final submit button.")
                        else:
                            print("  -> [AUTO APPLY] Submitting application...")
                            submit_button.click()
                            time.sleep(5)
                            self._take_screenshot(page, job_id, "final_submitted")
                        break
                    
                    # Go to next page
                    next_button.click()
                    time.sleep(4)
                    step_num += 1

                # If successful, update database status
                print(f"[Workday] Job ID {job_id} successfully processed!")
                with self.db.get_connection() as conn:
                    conn.execute(
                        "UPDATE jobs SET status = ?, error_log = NULL WHERE id = ?",
                        ("APPLIED" if not dry_run else "DRY_RUN_COMPLETE", job_id)
                    )
                    conn.commit()

            except Exception as e:
                err_msg = f"Error during Workday filling: {e}\n{traceback.format_exc()}"
                print(f"[Workday] Failed to apply for Job ID {job_id}:\n{err_msg}")
                self._take_screenshot(page, job_id, "error_failure")
                
                with self.db.get_connection() as conn:
                    conn.execute(
                        "UPDATE jobs SET status = 'FAILED_APPLY', error_log = ? WHERE id = ?",
                        (err_msg, job_id)
                    )
                    conn.commit()
            finally:
                context.close()
                browser.close()

    def _take_screenshot(self, page, job_id, step_name):
        path = f"data/screenshots/job_{job_id}_{step_name}.png"
        try:
            page.screenshot(path=path)
        except Exception as e:
            print(f"Failed to capture screenshot {step_name}: {e}")

    def _handle_auth(self, page, job_id):
        # Look for Sign-in fields
        email_input = page.locator('input[data-automation-id="email"]').first
        password_input = page.locator('input[data-automation-id="password"]').first
        
        if email_input.count() == 0:
            print("  -> No sign-in elements detected. Assuming already authenticated.")
            return

        username = self.profile['personal_info']['workday_username']
        password = self.profile['personal_info']['workday_password']

        # Check if we should register or sign in
        # We will try to sign in. If it fails or we want to be safe, we can try to find a Create Account button.
        # However, for testing, we can check if there's a "Create Account" link first.
        create_account_btn = page.locator('button:has-text("Create Account"), a:has-text("Create Account")').first
        
        # If we have a Create Account button, let's use it to register since we use dummy/temp profiles
        if create_account_btn.count() > 0:
            print("  -> Creating new account on Workday portal...")
            create_account_btn.click()
            time.sleep(2)
            
            # Registration fields
            reg_email = page.locator('input[data-automation-id="email"]').first
            reg_pass = page.locator('input[data-automation-id="password"]').first
            reg_confirm = page.locator('input[data-automation-id="confirmPassword"]').first
            consent_check = page.locator('input[type="checkbox"]').first
            
            reg_email.fill(username)
            reg_pass.fill(password)
            if reg_confirm.count() > 0:
                reg_confirm.fill(password)
            if consent_check.count() > 0:
                consent_check.check()
                
            self._take_screenshot(page, job_id, "03_create_account_form")
            
            submit_reg = page.locator('button:has-text("Create Account"), [data-automation-id="register-button"]').first
            submit_reg.click()
        else:
            print("  -> Logging in with existing Workday credentials...")
            email_input.fill(username)
            password_input.fill(password)
            sign_in_btn = page.locator('button:has-text("Sign In"), [data-automation-id="signInButton"]').first
            sign_in_btn.click()

    def _fill_current_step(self, page, job_id):
        print("  -> Scanning page inputs and filling matching profile fields...")
        
        # 1. Contact / Name Fields
        first_name = page.locator('input[data-automation-id="legalNameSection_firstName"]').first
        if first_name.count() > 0 and first_name.is_editable():
            first_name.fill(self.profile['personal_info']['first_name'])
            
        last_name = page.locator('input[data-automation-id="legalNameSection_lastName"]').first
        if last_name.count() > 0 and last_name.is_editable():
            last_name.fill(self.profile['personal_info']['last_name'])
            
        phone = page.locator('input[data-automation-id="phone-number"]').first
        if phone.count() > 0 and phone.is_editable():
            phone.fill(self.profile['personal_info']['phone'])

        address = page.locator('input[data-automation-id="addressSection_addressLine1"]').first
        if address.count() > 0 and address.is_editable():
            address.fill(self.profile['personal_info']['address_line_1'])

        city = page.locator('input[data-automation-id="addressSection_city"]').first
        if city.count() > 0 and city.is_editable():
            city.fill(self.profile['personal_info']['city'])

        postal = page.locator('input[data-automation-id="addressSection_postalCode"]').first
        if postal.count() > 0 and postal.is_editable():
            postal.fill(self.profile['personal_info']['postal_code'])

        # 2. File Upload (Resume and Cover Letter)
        file_input = page.locator('input[type="file"]').first
        if file_input.count() > 0:
            # We look in the database for the tailored cover letter path or standard resume
            # If a tailored cover letter was generated in Loop 2, use it
            with self.db.get_connection() as conn:
                job = conn.execute("SELECT cover_letter_path, resume_path FROM jobs WHERE id = ?", (job_id,)).fetchone()
                cl_path = job['cover_letter_path'] if job else None
                db_resume_path = job['resume_path'] if job else None

            # Determine the correct resume file to upload (prioritize dynamically compiled PDF)
            resume_file = "data/resumes/resume.txt"
            if db_resume_path and os.path.exists(db_resume_path):
                resume_file = db_resume_path
            
            # Collect all files to upload (resume + cover letter if present)
            upload_files = [resume_file]
            if cl_path and os.path.exists(cl_path):
                upload_files.append(cl_path)

            print(f"  -> Uploading application files: {upload_files}")
            file_input.set_input_files(upload_files)
            time.sleep(3)

        # 3. Disclosures / Voluntary Info Questions
        # Find checkboxes and select yes/no based on disclosures config
        sponsorship = page.locator('label:has-text("sponsorship"), label:has-text("sponsor")').first
        if sponsorship.count() > 0:
            # Look for radio buttons or checkboxes next to it
            # To keep it generic, we fill in inputs with text matches or common workday yes/no buttons
            pass

    def run_pilot(self, dry_run=True, min_score=80):
        print(f"[Workday Pilot] Scanning database for scored Workday jobs (Score >= {min_score})...")
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, external_url FROM jobs 
                WHERE status = 'PROCESSED' AND ats_type = 'Workday' AND ai_score >= ? AND external_url IS NOT NULL
            ''', (min_score,))
            jobs = [dict(row) for row in cursor.fetchall()]

        if not jobs:
            print("[Workday Pilot] No jobs ready to apply.")
            return

        print(f"[Workday Pilot] Found {len(jobs)} eligible jobs. Starting autonomous applying loop...")
        for job in jobs:
            self.apply_to_job(job['id'], job['external_url'], dry_run=dry_run)

if __name__ == "__main__":
    filler = WorkdayFiller()
    filler.run_pilot(dry_run=True)
