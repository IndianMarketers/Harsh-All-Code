import csv
import json
import time
import traceback
import sys
import re
from playwright.sync_api import sync_playwright

def main():
    input_file = "input.csv"
    output_file = "output.csv"
    
    with open(input_file, 'r', encoding='utf-8', errors='replace') as f:
        reader = list(csv.DictReader(f))
        
    rows = [r for r in reader if any(str(v).strip() for v in r.values() if v)]
    fieldnames = list(reader[0].keys())

    out_fieldnames = fieldnames + ["Detected Schema Types", "Errors", "Warnings", "Total Items", "Status"]
    
    # Check what's already been processed to resume
    processed_urls = set()
    existing_successful_rows = []
    import os
    if os.path.exists(output_file):
        with open(output_file, 'r', encoding='utf-8', errors='replace') as f:
            out_reader = csv.DictReader(f)
            if out_reader.fieldnames:
                url_c = next((c for c in out_reader.fieldnames if "url" in c.lower() or "link" in c.lower()), out_reader.fieldnames[0])
                for row in out_reader:
                    if row.get("Status") == "Success":
                        processed_urls.add(row.get(url_c, ''))
                        existing_successful_rows.append(row)
                        
    def get_url(r):
        return next((r[c] for c in fieldnames if "url" in c.lower() or "link" in c.lower()), r[fieldnames[0]])
        
    rows = [r for r in rows if get_url(r) not in processed_urls]
    print(f"Total remaining rows to process (including retries): {len(rows)}")
    
    # Always open in write mode to override previous error rows
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=out_fieldnames)
        writer.writeheader()
        
        # Write back existing successful rows
        for row in existing_successful_rows:
            clean_row = {k: v for k, v in row.items() if k in out_fieldnames}
            writer.writerow(clean_row)
        f.flush()
        
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=False,
                executable_path=r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
                args=["--start-maximized"]
            )
            # Create a persistent context or just a regular context
            context = browser.new_context(no_viewport=True, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
            page = context.new_page()
            
            print("Navigating to Validator...")
            page.goto("https://validator.schema.org/", timeout=60000)
            
            for i, row in enumerate(rows):
                print(f"Processing row {i+1}...")
                
                url_col = None
                for col in fieldnames:
                    if "url" in col.lower() or "link" in col.lower():
                        url_col = col
                        break
                if not url_col:
                    url_col = fieldnames[0]
                
                url = row[url_col]
                out_row = row.copy()
                
                try:
                    print("Checking if modal is already open or clicking Run new test...")
                    try:
                        # Check if the input field is already visible (e.g. if the previous test failed to fetch)
                        if not page.locator("#new-test-url-input").is_visible():
                            page.click('button:has-text("Run new test")', timeout=3000)
                    except:
                        print("Run new test button not found. Reloading page...")
                        page.goto("https://validator.schema.org/", timeout=60000)
                            
                    print(f"Entering URL: {url}")
                    url_input = page.locator("#new-test-url-input")
                    url_input.wait_for(state="visible", timeout=15000)
                    url_input.fill('')
                    url_input.fill(url)
                    
                    print("Clicking Run test...")
                    try:
                        with page.expect_response(lambda response: "validate" in response.url, timeout=30000):
                            btn1 = page.locator('button:has-text("Run test")')
                            if btn1.count() > 0 and btn1.first.is_visible():
                                btn1.first.click(timeout=5000)
                            else:
                                page.click("#new-test-submit-button", timeout=5000)
                    except Exception as e:
                        print(f"Warning: Could not wait for validation response or click: {e}")
                    
                    print("Waiting for validation results UI to render...")
                    try:
                        page.wait_for_selector("text=/ERRORS/i", timeout=10000)
                    except:
                        pass
                    time.sleep(0.5) # Let the tree render fully
                    
                    # Extract the full body text and parse it
                    body_text = page.inner_text("body")
                    
                    errors, warnings, items = "0", "0", "0"
                    
                    summary_match = re.search(r'(?:Detected|All \(\d+\)).*?(\d+)\s*ERRORS?\s*(\d+)\s*WARNINGS?(?:\s*(\d+)\s*ITEMS?)?', body_text, re.IGNORECASE)
                    if not summary_match:
                        # Fallback
                        summary_match = re.search(r'(\d+)\s*ERRORS?\s*(\d+)\s*WARNINGS?(?:\s*(\d+)\s*ITEMS?)?', body_text, re.IGNORECASE)

                    if summary_match:
                        errors = summary_match.group(1)
                        warnings = summary_match.group(2)
                        if len(summary_match.groups()) >= 3 and summary_match.group(3):
                            items = summary_match.group(3)
                        else:
                            # if items is missing, maybe it's 1
                            m_all = re.search(r'All \((\d+)\)', body_text, re.IGNORECASE)
                            if m_all:
                                items = m_all.group(1)
                            else:
                                items = "1"
                        
                    out_row["Errors"] = errors
                    out_row["Warnings"] = warnings
                    out_row["Total Items"] = items
                    
                    # Extract detected types directly from text
                    clean_types = []
                    matches = re.findall(r'([A-Za-z0-9\s/]+?)\s+\d+\s+ERRORS?', body_text, re.IGNORECASE)
                    for m in matches:
                        m = m.strip().split('\n')[-1].strip()
                        # Avoid matching random UI elements
                        if m.lower() not in ['detected', 'entities with errors (0) entities with warnings (0)', '', 'items']:
                            if 'warnings' not in m.lower() and 'errors' not in m.lower():
                                if m not in clean_types:
                                    clean_types.append(m)
                                    
                    expected_items = int(items) if items.isdigit() else len(clean_types)
                    if expected_items > 0:
                        clean_types = clean_types[:expected_items]
                    
                    out_row["Detected Schema Types"] = ", ".join(clean_types).replace('\n', ' ').replace('\r', '')
                    out_row["Status"] = "Success"
                    
                    print(f"Row {i+1} Result: {items} Items, Detected: {clean_types}")
                    
                except Exception as e:
                    print(f"Error on row {i+1}: {e}")
                    traceback.print_exc()
                    out_row["Status"] = "Error"
                    out_row["Detected Schema Types"] = ""
                    out_row["Errors"] = ""
                    out_row["Warnings"] = ""
                    out_row["Total Items"] = ""
                
                try:
                    out_row[url_col] = str(out_row[url_col]).replace('\n', ' ').replace('\r', '')
                except:
                    pass
                
                writer.writerow(out_row)
                f.flush()

if __name__ == '__main__':
    main()
