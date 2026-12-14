import os
import pandas as pd
from playwright.sync_api import sync_playwright
import time
import json
from datetime import datetime

# Configuration
INPUT_FILE = "input.csv"
LOG_FILE = "automation_log.csv"
BRAVE_PATH = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"

def get_timestamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def initialize_log():
    if not os.path.exists(LOG_FILE):
        df = pd.DataFrame(columns=[
            "Row", "URL", "Search Slug", "Result", "CMS Entry/ID", "Action", "Publish Status", "Timestamp", "Notes"
        ])
        df.to_csv(LOG_FILE, index=False)
        return []
    else:
        try:
            df = pd.read_csv(LOG_FILE)
            completed_rows = df[df["Publish Status"] == "PUBLISHED"]["Row"].tolist()
            # Also consider skipped/error as completed for resuming purposes, so it doesn't get stuck
            handled_rows = df[df["Publish Status"].isin(["PUBLISHED", "SKIPPED", "ERROR", "PUBLISH_FAILED", "NOT_FOUND"])]["Row"].tolist()
            return handled_rows
        except Exception:
            return []

def log_action(row, url, slug, result, entry_id, action, publish_status, notes):
    df = pd.DataFrame([[row, url, slug, result, entry_id, action, publish_status, get_timestamp(), notes]], 
                      columns=["Row", "URL", "Search Slug", "Result", "CMS Entry/ID", "Action", "Publish Status", "Timestamp", "Notes"])
    df.to_csv(LOG_FILE, mode='a', header=not os.path.exists(LOG_FILE), index=False)
    print(f"Logged: Row {row} | {slug} | {publish_status} | {notes}")

def extract_slug(url):
    try:
        url_str = str(url).strip()
        if not url_str or url_str == 'nan':
            return None
        # Remove trailing slash if present
        if url_str.endswith('/'):
            url_str = url_str[:-1]
        slug = url_str.split('/')[-1]
        return slug
    except:
        return None

def process_row(page, index, url, schema_code, blogs_listing_url):
    row_num = index + 2  # +2 because index is 0-based and excel has a header
    
    slug = extract_slug(url)
    if not slug:
        log_action(row_num, url, slug, "Invalid URL", "-", "-", "ERROR", "Could not extract slug from URL")
        print(f"Row {row_num}: Invalid URL. Skipping.")
        return
        
    print(f"\n--- Processing Row {row_num} ---")
    print(f"URL: {url}")
    print(f"Slug: {slug}")
    
    # 4. Search CMS
    print(f"Searching for slug: {slug}")
    
    try:
        # We must avoid the left sidebar search (which searches collection types).
        # Target the main content area (which usually has the Filters button and the table).
        main_area = page.locator('main')
        if not main_area.is_visible():
             # Fallback if there's no <main> tag: look for the container holding the "Filters" button
             main_area = page.locator('div').filter(has=page.locator('button:has-text("Filters")')).last
             
        # Look for the search input in the main area
        search_input = main_area.locator('input[placeholder="Search"]').first
        
        # If the input isn't visible, it means we need to click the search icon button first
        if not search_input.is_visible():
            # Find the search button (usually a button with aria-label="Search" or an SVG, next to Filters)
            search_btn = main_area.locator('button[aria-label="Search"], button:left-of(button:has-text("Filters"))').first
            if search_btn.is_visible():
                search_btn.click()
                time.sleep(0.5)
                
        if not search_input.is_visible():
            # Fallback: any text input in the main area that is visible
            search_input = main_area.locator('input[type="text"]').locator('visible=true').first

        # Clear previous search and fill new
        search_input.fill("")
        time.sleep(0.5)
        search_input.fill(slug)
        search_input.press("Enter")
    except Exception as e:
        print(f"Could not automatically find the search bar: {e}")
        action = input("Please manually search for the slug and press Enter when results are loaded. (Type 'skip' to skip): ")
        if action.lower() == 'skip':
             log_action(row_num, url, slug, "Search failed", "-", "Skipped", "SKIPPED", "User skipped at search step")
             return
             
    print("Waiting for search results to load...")
    time.sleep(3) # Wait for network requests

    # 5. Handle Results Automatically
    try:
        table_rows = main_area.locator('table tbody tr')
        row_count = table_rows.count()
    except Exception:
        row_count = -1

    if row_count == 1:
        print("Exactly one entry found! Opening it automatically...")
        try:
            # Click the second column (usually Title) which is a safe place to click to open an entry
            table_rows.first.locator('td').nth(1).click()
            time.sleep(3) # Wait for entry to load
        except Exception as e:
            print(f"Failed to click the entry automatically: {e}")
            user_decision = input("Please manually click the entry to open it, type 'y', and press Enter: ")
            if user_decision.lower() != 'y': return
    elif row_count > 1:
        print(f"Found {row_count} entries. Pausing for human approval.")
        user_decision = input(f"Multiple entries found for Row {row_num}. Please MANUALLY click the correct entry to open it, then press Enter here (or type 'skip' to abort): ")
        if user_decision.lower() == 'skip':
            log_action(row_num, url, slug, "Multiple matches", "-", "Skipped", "SKIPPED", "User skipped due to multiple matches")
            return
    elif row_count == 0:
        print("No entries found.")
        user_decision = input("No entries found. Type 'skip' to continue to next row, or manually open an entry and press Enter: ")
        if user_decision.lower() == 'skip':
            log_action(row_num, url, slug, "No match", "-", "Skipped", "NOT_FOUND", "No search results")
            return
    else:
        user_decision = input("Could not determine number of entries. Please manually open the correct entry and press Enter (or type 'skip'): ")
        if user_decision.lower() == 'skip': return
        
    print("Proceeding to find page_schema...")
    
    # 7. Locate page_schema
    try:
        # Find the label and scroll to it
        schema_label = page.locator('text="page_schema"').last
        schema_label.scroll_into_view_if_needed()
        time.sleep(1)
        
        # Click 50 pixels below the label to focus the code editor
        box = schema_label.bounding_box()
        if box:
            page.mouse.click(box['x'] + 50, box['y'] + 50)
            schema_focused = True
        else:
            schema_focused = False
    except Exception:
        schema_focused = False
        
    if not schema_focused:
        action = input("Could not automatically focus the page_schema field. Please manually click INSIDE the code editor for page_schema and type 'ready' here (or 'skip'): ")
        if action.lower() != 'ready':
             log_action(row_num, url, slug, "Field not found", "-", "Skipped", "SKIPPED", "User skipped at page_schema location")
             return

    # 8. Replace Existing Schema Automatically
    print("Replacing schema...")
    try:
        # Select all and delete
        page.keyboard.press("Control+A")
        page.keyboard.press("Backspace")
        time.sleep(0.5)
        
        # Code editors often auto-indent on newlines if you use type() or insert_text(),
        # compounding the indentation and corrupting the code format.
        # The safest way is to use a true clipboard paste.
        if pd.isna(schema_code):
            schema_str = ""
        else:
            schema_str = str(schema_code)
            
        page.evaluate("text => navigator.clipboard.writeText(text)", schema_str)
        page.keyboard.press("Control+V")
        
        # Trigger React state update by typing a space and deleting it, then clicking outside
        page.keyboard.press("Space")
        page.keyboard.press("Backspace")
        page.mouse.click(10, 10) # Blur the editor
        time.sleep(1)
        
        print("Schema pasted successfully.")
    except Exception as e:
        print(f"Error pasting schema: {e}")
        log_action(row_num, url, slug, "Error pasting", "-", "-", "ERROR", str(e))
        return

    # 9. Publish Automatically
    print("Attempting to publish...")
    try:
        # Scroll up to the publish button
        page.evaluate("window.scrollTo(0, 0)")
        time.sleep(1)
        
        clicked_something = False
        
        # We MUST use exact match, otherwise it clicks the 'PUBLISHED' tab instead of the 'Publish' button!
        publish_btn = page.get_by_role("button", name="Publish", exact=True).first
        
        if not publish_btn.is_visible():
            # Fallback locator just in case
            publish_btn = page.locator("button:text-is('Publish')").first

        if publish_btn.is_visible() and publish_btn.is_enabled():
            publish_btn.click()
            print("Publish button clicked. Waiting for publish to complete...")
            time.sleep(3)
            clicked_something = True
            
        if clicked_something:
            log_action(row_num, url, slug, "Single match", "-", "Schema replaced", "PUBLISHED", "Completed successfully")
            print("Successfully published and logged.")
        else:
            action = input("Could not find an active Publish or Save button. Please click it manually, wait for success, then press Enter to continue (or type 'skip'): ")
            if action.lower() != 'skip':
                log_action(row_num, url, slug, "Single match", "-", "Schema replaced (Manual Publish)", "PUBLISHED", "Completed successfully")
    except Exception as e:
         print(f"Error clicking publish: {e}")
         action = input("Error occurred during publish. Please manually publish and press Enter (or type 'skip'): ")
         if action.lower() != 'skip':
             log_action(row_num, url, slug, "Single match", "-", "Schema replaced (Manual Publish)", "PUBLISHED", "Completed after error")
         else:
             log_action(row_num, url, slug, "Error publishing", "-", "-", "PUBLISH_FAILED", str(e))

    # Navigate back to the listing page for the next row
    print("Navigating back to the listing page...")
    try:
        # Look for the 'Back' link/button often found in CMS interfaces
        back_btn = page.locator("a:has-text('Back'), button:has-text('Back')").first
        if back_btn.is_visible():
            back_btn.click()
        else:
            page.go_back()
        time.sleep(2)
    except:
        print("Could not automatically go back. Please ensure you are on the listing page for the next row.")

def main():
    print("--- HOABL Page Schema Update Automation ---")
    
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found in the current directory.")
        return
        
    try:
        if INPUT_FILE.lower().endswith(".csv"):
            df = pd.read_csv(INPUT_FILE)
        else:
            df = pd.read_excel(INPUT_FILE)
    except Exception as e:
        print(f"Error reading {INPUT_FILE}: {e}")
        return

    handled_rows = initialize_log()
    resume_choice = input(f"Found {len(handled_rows)} previously processed rows. Do you want to resume? (Type 'n' to restart from the beginning, 'y' to resume): ")
    if resume_choice.lower() == 'n':
        handled_rows = []
        print("Restarting from the beginning (Row 2).")
    
    # We expect columns roughly like 'URL' and 'Schema code'
    # Let's find the column names dynamically just in case
    url_col = next((col for col in df.columns if 'url' in str(col).lower()), None)
    schema_col = next((col for col in df.columns if 'schema' in str(col).lower()), None)
    
    if not url_col:
        # Fallback to column 0
        url_col = df.columns[0]
    if not schema_col:
        # Fallback to column 1
        schema_col = df.columns[1]
        
    print(f"Using column '{url_col}' for URLs and '{schema_col}' for Schema Code.")
    
    with sync_playwright() as p:
        print(f"Launching Brave Browser at: {BRAVE_PATH}")
        # Launch non-headless so user can see and interact
        browser = p.chromium.launch(executable_path=BRAVE_PATH, headless=False)
        context = browser.new_context(permissions=['clipboard-read', 'clipboard-write'])
        page = context.new_page()
        
        page.goto("https://stagenewadmin.hoabl.com/admin")
        
        print("\n*** ACTION REQUIRED ***")
        print("1. The browser has opened.")
        print("2. Please log in to the CMS using your credentials.")
        print("3. Navigate to the Blogs listing page if you are not automatically redirected.")
        print("4. Make sure the Blogs listing page is fully loaded and visible.")
        input("Press Enter here when you have completed these steps...")
        
        blogs_listing_url = page.url
        print(f"Recorded Blogs Listing URL as: {blogs_listing_url}")
        
        for index, row in df.iterrows():
            row_num = index + 2
            if row_num in handled_rows:
                print(f"Skipping Row {row_num} - already processed.")
                continue
                
            url = row[url_col]
            schema_code = row[schema_col]
            
            process_row(page, index, url, schema_code, blogs_listing_url)
            
        print("\n--- Processing Complete ---")
        browser.close()
        
        # Summary
        try:
            final_log = pd.read_csv(LOG_FILE)
            print("\nFinal Summary:")
            print(f"Total rows processed (including skipped): {len(final_log)}")
            print(f"Successfully published: {len(final_log[final_log['Publish Status'] == 'PUBLISHED'])}")
            print(f"Skipped/Errors: {len(final_log[final_log['Publish Status'] != 'PUBLISHED'])}")
        except:
            pass

if __name__ == "__main__":
    main()
