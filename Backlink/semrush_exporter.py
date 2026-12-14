import os
import time
import sys
import argparse
from pathlib import Path
import pandas as pd
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import re
import csv

def main():
    parser = argparse.ArgumentParser(description="SEMrush Backlink Exporter")
    parser.add_argument("-i", "--input", help="Path to input Excel file", default="domains.xlsx")
    args = parser.parse_args()

    input_file = args.input
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' not found.")
        print("Please provide the Excel file. You can specify the path using: python semrush_exporter.py -i <path_to_excel>")
        return

    # Read domains
    try:
        df = pd.read_excel(input_file)
        if df.empty or len(df.columns) == 0:
            print("Error: Excel file is empty or invalid.")
            return
        # Assume first column has domains
        domains = df.iloc[:, 0].dropna().astype(str).tolist()
    except Exception as e:
        print(f"Error reading Excel file: {e}")
        return

    print(f"Loaded {len(domains)} domains from {input_file}")

    # Output directory
    output_dir = Path(r"C:\Users\hjhar\OneDrive\Desktop\Indian Marleters\Backlink\csv")
    output_dir.mkdir(parents=True, exist_ok=True)

    log_file = output_dir / "export_log.csv"
    
    # Read already processed domains to resume
    processed_domains = set()
    if log_file.exists():
        with open(log_file, "r", encoding="utf-8") as f:
            try:
                reader = csv.reader(f)
                header = next(reader, None)
                for row in reader:
                    if row:
                        processed_domains.add(row[0])
            except Exception:
                pass

    if not log_file.exists():
        with open(log_file, "w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(["Domain", "Status", "Reason"])

    success_count = 0
    failed_domains = []

    # Initialize Playwright
    with sync_playwright() as p:
        # Use a persistent context so login is saved
        user_data_dir = os.path.join(os.getcwd(), "chrome_profile")
        browser = p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False, # Must be visible
            viewport={"width": 1280, "height": 800},
            args=["--start-maximized"],
            accept_downloads=True,
            downloads_path=str(output_dir)
        )
        
        page = browser.pages[0] if browser.pages else browser.new_page()
        
        # Block unnecessary resources to speed up loading significantly
        page.route("**/*", lambda route: route.abort() if route.request.resource_type in ["image", "media", "font", "other"] else route.continue_())

        print("Navigating to SEMrush...")
        page.goto("https://www.semrush.com/", timeout=60000, wait_until="domcontentloaded")
        
        # Check login
        print("Waiting for login verification...")
        print("IMPORTANT: Please log in to SEMrush in the opened browser window.")
        input("Once you are fully logged in and see the dashboard, press ENTER in this terminal to continue...")
        print("Login confirmed by user! Proceeding...")

        # Process each domain
        for i, domain in enumerate(domains, 1):
            domain = domain.strip()
            if not domain:
                continue
            
            if domain in processed_domains:
                print(f"\n[{i}/{len(domains)}] Skipping domain: {domain} (Already processed)")
                continue
                
            print(f"\n[{i}/{len(domains)}] Processing domain: {domain}")
            
            # Sanitize domain for Windows file name
            safe_name = "".join([c for c in domain if c.isalpha() or c.isdigit() or c in ('.', '-', '_')])
            
            # Truncate to avoid Windows MAX_PATH (260 characters) limit
            if len(safe_name) > 150:
                safe_name = safe_name[:150]
                
            if not safe_name:
                safe_name = f"domain_{i}"
            
            target_file = output_dir / f"{safe_name}.csv"
            
            retries = 3
            success = False
            error_reason = ""
            
            for attempt in range(retries):
                try:
                    # Navigate directly to backlinks report for the domain
                    url = f"https://www.semrush.com/analytics/backlinks/backlinks/?q={domain}&searchType=domain"
                    page.goto(url, timeout=90000, wait_until="domcontentloaded")
                    
                    # Wait for table or "No backlinks" message
                    try:
                        # Wait until either the table is visible, or the empty state is visible
                        page.wait_for_selector("table, [data-test='empty-state'], :text('No backlinks'), :text('No matching results')", timeout=30000)
                    except PlaywrightTimeoutError:
                        pass # Continue and check what's on the page
                    
                    if page.locator("text=No backlinks").is_visible() or page.locator("text=We didn't find anything").is_visible() or page.locator("text=No matching results").is_visible():
                        print(f"  -> No backlinks found for {domain}")
                        # Still try to export if button exists, else skip
                        if not page.locator("button:has-text('Export')").is_visible():
                            error_reason = "No backlinks found"
                            failed_domains.append((domain, error_reason))
                            success = False
                            break # No need to retry

                    # Apply Filter: Links per referring domain = 1
                    # Check if filter is already visible (if chip is there, the text will be on screen)
                    filter_applied = page.locator("text=Links per ref. domain").is_visible()
                    
                    if not filter_applied:
                        print("  -> Applying filter: Links per ref. domain = 1")
                        try:
                            # 1. Click 'Add filter' (Optimized locators for speed)
                            add_filter = page.locator("text=Add filter").first
                            if not add_filter.is_visible():
                                add_filter = page.locator("text=Filters").first
                            add_filter.click(timeout=3000)
                            
                            # 2. Click the dropdown option 'Links per ref. domain'
                            links_opt = page.locator("text=Links per ref. domain").last
                            links_opt.click(timeout=3000)
                            
                            # 3. Click '1'
                            one_opt = page.locator("text=1").filter(has_text=re.compile(r"^\s*1\s*$")).last
                            one_opt.click(timeout=3000)
                            
                            # Close the dropdown immediately
                            page.keyboard.press("Escape")
                        except Exception as e:
                            print(f"  -> Warning: Exception during filter click: {e}")
                            
                        # Check again to ensure the filter was actually applied
                        if not page.locator("text=Links per ref. domain").is_visible():
                            print("  -> Filter 'Links per ref. domain: 1' failed to apply automatically.")
                            print("  -> IMPORTANT: Please apply the filter manually in the browser.")
                            input("  -> Once the filter is applied, press ENTER here to continue...")
                    
                    print("  -> Filter confirmed.")

                    # Wait for table to update after filter application
                    page.wait_for_timeout(1000)
                    
                    # Verify if table has rows after filtering
                    if page.locator("text=No backlinks").is_visible() or page.locator("text=No matching results").is_visible():
                         print("  -> No backlinks after applying filter.")
                         error_reason = "No backlinks found after filter"
                         failed_domains.append((domain, error_reason))
                         success = False
                         break

                    # Export
                    export_btn = page.get_by_role("button", name="Export", exact=True).first
                    if not export_btn.is_visible():
                        # Try fallback locator if get_by_role doesn't find it
                        export_btn = page.locator("button").filter(has_text=re.compile(r"^\s*Export\s*$")).first
                        
                    if not export_btn.is_visible():
                        try:
                            export_btn.wait_for(state="visible", timeout=3000)
                        except Exception:
                            pass
                    if export_btn.is_visible():
                        # Start waiting for download before clicking
                        with page.expect_download(timeout=60000) as download_info:
                            export_btn.click()
                            # Sometimes a menu appears: choose Excel
                            # Sometimes a menu appears: choose CSV
                            try:
                                # Use a broad locator that finds the CSV option and wait up to 5s for the menu animation
                                csv_option = page.locator("text=CSV").last
                                csv_option.click(timeout=5000)
                            except Exception as e:
                                print(f"  -> Could not click CSV option: {e}")
                                
                        download = download_info.value
                        download.save_as(target_file)
                        print(f"  -> Successfully exported to {target_file}")
                        success = True
                        success_count += 1
                        break # Break retry loop
                    else:
                        print("  -> Export button still not visible.")
                        raise Exception("Export button unavailable")

                except Exception as e:
                    print(f"  -> Attempt {attempt + 1} failed: {e}")
                    if attempt == retries - 1:
                        error_reason = str(e)
                        failed_domains.append((domain, error_reason))
                    else:
                        print("  -> Retrying in 5 seconds...")
                        page.wait_for_timeout(5000)
            
            # Log the result for this domain
            status = "Success" if success else "Error"
            with open(log_file, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([domain, status, error_reason])
        
        browser.close()

    # Completion Report
    print("\n" + "="*40)
    print("Export Complete")
    print(f"Total Domains Processed: {len(domains)}")
    print(f"Successful Exports: {success_count}")
    print(f"Failed Exports: {len(failed_domains)}")
    
    if failed_domains:
        print("\nFailed Domains Details:")
        for domain, reason in failed_domains:
            print(f"- {domain}: {reason}")
    print("="*40)

if __name__ == "__main__":
    main()
