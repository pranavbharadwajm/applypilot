import os
import time
from playwright.sync_api import sync_playwright

def diagnose():
    url = "https://www.linkedin.com/jobs/view/4437147471/"
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir="data/browser_profile",
            headless=False,
            viewport={"width": 1280, "height": 720},
            args=["--disable-blink-features=AutomationControlled"]
        )
        page = context.new_page()
        print(f"Navigating to {url}...")
        page.goto(url, wait_until="domcontentloaded")
        time.sleep(5)
        
        # Take a screenshot to inspect visually
        page.screenshot(path="data/screenshots/diagnose_job.png")
        print("Screenshot saved to data/screenshots/diagnose_job.png")
        
        # Print document title
        print(f"Document Title: {page.title()}")
        
        # Search for selectors
        selectors = [
            ".jobs-description__content",
            ".jobs-box__html-content",
            "#job-details",
            ".jobs-description",
            ".show-more-less-html__markup",
            "article",
            ".jobs-description-details"
        ]
        for sel in selectors:
            loc = page.locator(sel)
            print(f"Selector '{sel}': count={loc.count()}")
            if loc.count() > 0:
                print(f"  -> Content preview: {loc.first.inner_text()[:100]}...")

        # Let's inspect the Apply button
        apply_btn = page.locator("button:has-text('Apply')")
        print(f"Apply button count: {apply_btn.count()}")
        if apply_btn.count() > 0:
            for i in range(apply_btn.count()):
                btn = apply_btn.nth(i)
                print(f"  [{i}]: text='{btn.inner_text()}' visible={btn.is_visible()}")

        # Let's also check for any parent elements or links with text 'Apply'
        apply_link = page.locator("a:has-text('Apply')")
        print(f"Apply link count: {apply_link.count()}")
        if apply_link.count() > 0:
            for i in range(apply_link.count()):
                lnk = apply_link.nth(i)
                print(f"  [{i}]: text='{lnk.inner_text()}' href='{lnk.get_attribute('href')}' visible={lnk.is_visible()}")

        context.close()

if __name__ == "__main__":
    diagnose()
