import pandas as pd
from playwright.sync_api import sync_playwright, expect, TimeoutError as PlaywrightTimeoutError
import argparse
import sys
import os
import time

# --- SELECTOR CONFIGURATION ---
# Adjust these selectors if the actual page structure differs.
USERNAME_SELECTOR = 'input[type="text"], input[name="email"], input[name="username"]'
PASSWORD_SELECTOR = 'input[type="password"], input[name="password"]'
LOGIN_BUTTON_SELECTOR = 'button[type="submit"], button:has-text("Login"), button:has-text("Sign in")'

    # Nav & Search
PROJECTS_MENU_SELECTOR = 'text="Projects"'
SEARCH_INPUT_SELECTOR = 'input[placeholder="Search"], input:not([placeholder*="content type"]):not([placeholder=""])'

# Results Evaluation
# Assuming standard table rows for search results. 
# You might need to adjust this if the table has a specific class or structure.
TABLE_ROW_SELECTOR = 'table tbody tr' 

# Action Buttons
# Adjust this selector to target the actual three-dot menu button on the row.
THREE_DOT_MENU_SELECTOR = 'button:has-text("⋮"), .dropdown-toggle, [aria-label="Actions"], [data-toggle="dropdown"], svg' 
# ------------------------------

def process_file(input_file):
    # Determine extension and load
    _, ext = os.path.splitext(input_file)
    ext = ext.lower()
    
    try:
        if ext == '.csv':
            df = pd.read_csv(input_file)
        elif ext in ['.xlsx', '.xls']:
            df = pd.read_excel(input_file)
        else:
            print(f"Error: Unsupported format '{ext}'.")
            sys.exit(1)
    except Exception as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
        
    # Add status columns if they don't exist
    if 'Automation Status' not in df.columns:
        df['Automation Status'] = ''
    if 'Remarks' not in df.columns:
        df['Remarks'] = ''

    # Extract credentials from anywhere in the dataframe (looking for a cell with URL:, ID:, Pwd:)
    login_url, username, password = None, None, None
    for col in df.columns:
        for val in df[col].dropna().astype(str):
            if 'URL:' in val and 'ID:' in val and 'Pwd:' in val:
                lines = val.split('\n')
                login_url = next((line.split('URL:')[1].strip() for line in lines if 'URL:' in line), None)
                username = next((line.split('ID:')[1].strip() for line in lines if 'ID:' in line), None)
                password = next((line.split('Pwd:')[1].strip() for line in lines if 'Pwd:' in line), None)
                break
        if login_url:
            break

    if not login_url:
        login_url = "https://stagenewadmin.hoabl.com/" # Fallback based on prompt

    with sync_playwright() as p:
        # Launch browser (set headless=False to see the action)
        browser = p.chromium.launch(headless=False, slow_mo=500) 
        context = browser.new_context(viewport={'width': 1280, 'height': 720})
        page = context.new_page()
        
        print(f"Opening browser to {login_url}...")
        page.goto(login_url)
        
        print("\n==========================================================================")
        print("PAUSED FOR MANUAL NAVIGATION:")
        print("1. Please log in using your credentials in the browser window.")
        print("2. Navigate to the 'Projects' section.")
        print("3. Once the Projects page is fully loaded, return to this terminal.")
        print("==========================================================================\n")
        
        input("PRESS ENTER HERE when you are on the Projects page to start the automation... ")
        print("Starting automation...\n")

        # Process each row
        for index, row in df.iterrows():
            slug = row.get('Slug')
            
            # Ignore empty slugs
            if pd.isna(slug) or str(slug).strip() == '':
                continue
                
            slug = str(slug).strip()
            print(f"[{index + 1}/{len(df)}] Processing Slug: {slug}")
            
            # Safety wrapper for individual row processing
            try:
                # 1. Search
                search_input = page.locator(SEARCH_INPUT_SELECTOR).first
                search_input.click()
                search_input.fill("") # Clear existing text
                search_input.fill(slug)
                search_input.press("Enter")
                
                # Wait for search results to load
                page.wait_for_load_state('networkidle')
                # Optional: give it an explicit tiny wait for DOM to update
                page.wait_for_timeout(1500) 
                
                # 2. Evaluate Search Results
                # Check for "0 entries found" indicator OR count table rows
                zero_entries_indicator = page.locator('text="0 entries found"').count() > 0
                no_data_indicator = page.locator('text="No data available in table"').count() > 0
                
                # Count actual data rows in the table
                row_locators = page.locator(TABLE_ROW_SELECTOR)
                row_count = row_locators.count()
                
                # Many tables have a single row that says "No data", adjust count if so
                if zero_entries_indicator or no_data_indicator or row_count == 0:
                    print("  Result: Case 1 - No Result Found")
                    df.at[index, 'Automation Status'] = 'Not Found'
                    df.at[index, 'Remarks'] = 'No matching project found.'
                    continue
                    
                if row_count > 1:
                    print(f"  Result: Case 3 - Multiple Results Found ({row_count} rows)")
                    df.at[index, 'Automation Status'] = 'Multiple Entries Found'
                    df.at[index, 'Remarks'] = f'{row_count} matching projects found.'
                    continue
                    
                if row_count == 1:
                    print("  Result: Case 2 - Exactly One Result Found. Deleting...")
                    target_row = row_locators.first
                    
                    # 3. Delete Workflow
                    # Click three-dot menu inside this specific row
                    try:
                        target_row.locator(THREE_DOT_MENU_SELECTOR).first.click()
                    except:
                        # Fallback: try clicking the last button in the row
                        target_row.locator("button").last.click()
                    
                    # Click Delete Entry (case insensitive partial match)
                    page.locator('text=Delete').first.click()
                    
                    # Wait for confirmation dialog and click Confirm button
                    confirm_btn = page.locator('button:has-text("Confirm")').first
                    confirm_btn.wait_for(state='visible', timeout=5000)
                    confirm_btn.click()
                    
                    # Wait until the popup disappears (indicating deletion started/completed)
                    confirm_btn.wait_for(state='hidden', timeout=10000)
                    page.wait_for_timeout(2000) # Safety buffer as requested
                    
                    # Wait until Projects listing page is visible again
                    page.wait_for_selector(SEARCH_INPUT_SELECTOR, state='visible')
                    
                    print("  Deleted successfully.")
                    df.at[index, 'Automation Status'] = 'Deleted Successfully'
                    df.at[index, 'Remarks'] = 'Deleted successfully.'
                    
                    # Wait an additional 2 seconds before starting next slug
                    page.wait_for_timeout(2000)
                    
            except PlaywrightTimeoutError:
                print("  Result: Timed out waiting for elements.")
                df.at[index, 'Automation Status'] = 'Unexpected Error'
                df.at[index, 'Remarks'] = 'Timed out waiting for results or dialog.'
                
                # Attempt recovery: refresh page and go back to projects
                try:
                    page.reload()
                    navigate_to_projects(page)
                except:
                    pass # Will likely fail on next loop if session is dead
                    
            except Exception as e:
                print(f"  Result: Unexpected error: {e}")
                df.at[index, 'Automation Status'] = 'Unexpected Error'
                df.at[index, 'Remarks'] = str(e)[:100] # Truncate long errors
        
        # Save output
        save_output(df, input_file, ext)
        browser.close()

def save_output(df, input_file, ext):
    base_name, _ = os.path.splitext(input_file)
    output_file = f"{base_name}_processed{ext}"
    
    try:
        if ext == '.csv':
            df.to_csv(output_file, index=False)
        elif ext in ['.xlsx', '.xls']:
            df.to_excel(output_file, index=False)
        print(f"\nFinished processing. Updated file saved to: {output_file}")
    except Exception as e:
        print(f"Error saving output file: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="HOABL Admin Project Deletion Automation")
    parser.add_argument("input_file", help="Path to the input Excel/CSV file containing Slugs and Credentials")
    args = parser.parse_args()
    
    if not os.path.exists(args.input_file):
        print(f"Error: File '{args.input_file}' not found.")
        sys.exit(1)
        
    process_file(args.input_file)
