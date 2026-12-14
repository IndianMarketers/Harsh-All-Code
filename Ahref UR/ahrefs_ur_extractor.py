import csv
import json
import os
import time
from playwright.sync_api import sync_playwright

try:
    import pyautogui
    import pyperclip
except ImportError:
    print("Error: pyautogui or pyperclip is not installed. Please run 'pip install pyautogui pyperclip' and try again.")
    exit(1)

INPUT_CSV = "input.csv"
OUTPUT_CSV = "ahrefs_page_ur_output.csv"
ERROR_CSV = "ahrefs_error_log.csv"
CHECKPOINT_FILE = "ahrefs_checkpoint.json"

MAX_RETRIES = 3
INITIAL_TEST_LIMIT = 9999999

def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        try:
            with open(CHECKPOINT_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            return {}
    return {}

def save_checkpoint(checkpoint_data):
    with open(CHECKPOINT_FILE, 'w') as f:
        json.dump(checkpoint_data, f, indent=4)

def log_error(url, status, error_type, error_message, retry_count):
    file_exists = os.path.isfile(ERROR_CSV)
    with open(ERROR_CSV, 'a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['Timestamp', 'Page Url', 'Status', 'Error Type', 'Error Message', 'Retry Count'])
        timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
        writer.writerow([timestamp, url, status, error_type, error_message, retry_count])

def main():
    print("========================================")
    print("AHREFS PAGE UR AUTOMATION")
    print("========================================\n")
    
    print("Select Mode:")
    print("1 - Website (Ahrefs Site Explorer)")
    print("2 - Extension (Ahrefs On-Page SEO Toolbar)")
    mode_choice = input("Enter 1 or 2: ").strip()
    if mode_choice == '2':
        mode = 2
    else:
        if mode_choice != '1':
            print("Invalid choice. Defaulting to Website mode (1).")
        mode = 1
    
    if not os.path.exists(INPUT_CSV):
        print(f"Error: {INPUT_CSV} not found.")
        print(f"Please ensure {INPUT_CSV} is in the current directory.")
        return

    # Load URLs
    urls_to_process = []
    try:
        with open(INPUT_CSV, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            if 'Page Url' not in reader.fieldnames or 'Page UR' not in reader.fieldnames:
                print("Error: Input CSV must contain 'Page Url' and 'Page UR' columns.")
                return
            for row in reader:
                if row['Page Url']:
                    urls_to_process.append(row)
    except Exception as e:
         print(f"Error reading input CSV: {e}")
         return

    total_urls = len(urls_to_process)
    print(f"Input CSV: {INPUT_CSV}")
    print(f"Total URLs: {total_urls}\n")
    print(f"NOTE: The script is currently hardcoded to only process the first {INITIAL_TEST_LIMIT} URLs for verification.\n")
    
    # Hardcoded coordinates as requested
    extension_x, extension_y = 1782, 71

    checkpoint_data = load_checkpoint()
    
    urls_to_run = []
    for i, row in enumerate(urls_to_process):
        url = row['Page Url']
        if url in checkpoint_data and checkpoint_data[url]['status'] == 'SUCCESS':
            # Optionally update the row if we want to write it out later
            row['Page UR'] = checkpoint_data[url]['ur']
            continue
        urls_to_run.append((i, row))
        
        # Enforce initial limit on the URLs we *actually* intend to run
        if len(urls_to_run) >= INITIAL_TEST_LIMIT:
             break
             
    if not urls_to_run:
         print("All URLs up to the limit have already been successfully processed.")
         return

    print("Connecting to your main Chrome profile...")
    
    with sync_playwright() as p:
        try:
            # Connect to an already running Chrome instance that has remote debugging enabled
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else context.new_page()
        except Exception as e:
            print("\n=======================================================")
            print("[ERROR] Could not connect to your browser.")
            print("=======================================================\n")
            print("Since you are using your main profile, you MUST launch your browser (Chrome or Brave) manually with debugging enabled.")
            print("Please follow these steps exactly:")
            print("1. Close ALL Chrome/Brave windows.")
            print("2. Press the Windows Key + R on your keyboard to open the 'Run' dialog.")
            print('3. Paste the following command based on your browser and press Enter:')
            print('   Chrome: chrome.exe --remote-debugging-port=9222')
            print('   Brave:  brave.exe --remote-debugging-port=9222')
            print('   (If Brave fails to open, use: "C:\\Program Files\\BraveSoftware\\Brave-Browser\\Application\\brave.exe" --remote-debugging-port=9222)')
            print("\n4. Once your browser opens, come back here and run this script again.")
            print("=======================================================\n")
            return
        
        if mode == 1:
            page.goto("https://app.ahrefs.com/site-explorer")
            print("\n[Website Mode] Please log in to Ahrefs manually in the browser.")
            print("After you have successfully logged in and Ahrefs Site Explorer is ready,")
            input("press ENTER in this terminal to start processing...\n")
        else:
            page.goto("https://google.com")
            print("\n[Extension Mode] Initial Setup (if not done yet):")
            print("1. Install 'Ahrefs SEO Toolbar' from the Chrome Web Store.")
            print("2. Log in to your Ahrefs account via the extension.")
            print("3. In the extension settings, make sure 'On-Page SEO Toolbar' is enabled.")
            print("\nOnce ready,")
            input("press ENTER in this terminal to start processing...\n")
        
        successful_count = 0
        error_count = 0
        
        for index_in_csv, row in urls_to_run:
            url = row['Page Url']
            display_index = index_in_csv + 1
            print(f"[{display_index}/{total_urls}] Processing:\n{url}")
            
            success = False
            for retry in range(MAX_RETRIES):
                try:
                    if mode == 1:
                        # --- WEBSITE MODE ---
                        page.goto("https://app.ahrefs.com/site-explorer")
                        page.wait_for_load_state('domcontentloaded')
                        
                        search_input = page.locator('input[placeholder*="domain" i], input[placeholder*="URL" i], input[type="text"]').first
                        search_input.wait_for(state="visible", timeout=15000)
                        search_input.fill(url)
                        search_input.press("Enter")
                        
                        page.wait_for_load_state('domcontentloaded')
                        page.wait_for_timeout(3000) 
                        
                        if page.locator("text=Verify you are human").is_visible() or page.locator("text=One more step").is_visible():
                             print("\n[!] Security challenge detected (CAPTCHA/Cloudflare).")
                             input("Please resolve it manually in the browser, then press ENTER to continue...")
                        
                        try:
                            widget = page.locator('text="Backlink profile"').locator('xpath=./ancestor::div[contains(@class, "MuiBox-root") or contains(@class, "Card") or contains(@class, "Widget") or .//text()="UR"]').last
                            page.wait_for_timeout(2000)
                            
                            all_text = page.locator('body').inner_text()
                            import re
                            match = re.search(r'\bUR\b\s*(?:i\s*)?\n+\s*(\d+)', all_text)
                            if not match:
                                match = re.search(r'UR\s*[:\-]?\s*(\d+)', all_text)

                            if match:
                                ur_value = match.group(1)
                            else:
                                raise Exception("UR value not found using text extraction.")
                        except Exception as inner_e:
                            raise inner_e
                    
                    else:
                        # --- EXTENSION MODE ---
                        print(f"Loading page ({url})...")
                        try:
                            # Don't wait forever for the page to load, Ahrefs just needs the URL
                            page.goto(url, timeout=15000)
                        except:
                            pass # If it times out, we still try to click the extension!
                            
                        page.bring_to_front() # Ensure browser is active and focused
                        page.wait_for_timeout(500) # Short pause before clicking

                        # Click the extension icon
                        pyautogui.click(extension_x, extension_y)
                        
                        # Wait for the extension popup to open and fetch data from API
                        page.wait_for_timeout(2000)
                        
                        try:
                            # When the popup opens, it is automatically focused. 
                            # Do NOT click inside it, as clicking might miss and close the popup, selecting the page text instead.
                            pyautogui.hotkey('ctrl', 'a')
                            page.wait_for_timeout(200)
                            pyautogui.hotkey('ctrl', 'c')
                            page.wait_for_timeout(200)
                            
                            # Press Escape to close the popup for the next URL
                            pyautogui.press('esc')
                            
                            all_text = pyperclip.paste()
                            
                            import re
                            # The popup shows "URL Rating i \n 0" or something similar
                            match = re.search(r'URL Rating[^\d]*(\d+)', all_text, re.IGNORECASE)
                            if match:
                                ur_value = match.group(1)
                            else:
                                raise Exception(f"URL Rating value not found in clipboard text. Clipboard: {all_text[:100]}...")
                        except Exception as inner_e:
                            raise inner_e

                    # --- SHARED SUCCESS LOGIC ---
                    print(f"UR found: {ur_value}")
                    print("Status: SUCCESS\n")
                    
                    row['Page UR'] = ur_value
                    checkpoint_data[url] = {
                        'ur': ur_value,
                        'status': 'SUCCESS',
                        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                    }
                    save_checkpoint(checkpoint_data)
                    success = True
                    successful_count += 1
                    break

                except Exception as e:
                    if retry < MAX_RETRIES - 1:
                        print(f"Attempt {retry + 1} failed: {e}. Retrying in 3 seconds...")
                        time.sleep(3)
                    else:
                        error_type = 'UR_NOT_VISIBLE' if 'UR value not found' in str(e) else 'PAGE_LOAD_ERROR'
                        print(f"Status: {error_type}")
                        print("Logged error.\nContinuing...\n")
                        log_error(url, error_type, type(e).__name__, str(e), retry + 1)
                        error_count += 1
                        break
            
            # Save the current state to the output CSV after every URL
            # We overwrite the entire output CSV with the latest data from `urls_to_process`
            with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictReader(open(INPUT_CSV, 'r', encoding='utf-8'))
                fieldnames = writer.fieldnames
                csv_writer = csv.DictWriter(f, fieldnames=fieldnames)
                csv_writer.writeheader()
                csv_writer.writerows(urls_to_process)
                
            time.sleep(2) # Reasonable delay between requests
            
        print("========================================")
        print("PROCESSING COMPLETE (Test Limit Reached)")
        print("========================================")
        print(f"Total URLs Processed in this run: {len(urls_to_run)}")
        print(f"Successful: {successful_count}")
        print(f"Errors: {error_count}\n")
        print(f"Output: {OUTPUT_CSV}")
        print(f"Error log: {ERROR_CSV}")
        print(f"Checkpoint: {CHECKPOINT_FILE}")

        browser.close()

if __name__ == "__main__":
    main()
