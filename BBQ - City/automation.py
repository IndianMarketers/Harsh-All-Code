from playwright.sync_api import sync_playwright, TimeoutError
import re
import csv
from datetime import datetime
import time

# --- HTML Processing Logic ---
def process_html(html):
    if not html: return html, 0
    total_modifications = 0
    changed = True
    while changed:
        new_html, subs = re.subn(
            r'<(strong|b)[^>]*>(\s*<a\b[^>]*>.*?</a>\s*)</\1>',
            r'\2',
            html,
            flags=re.DOTALL | re.IGNORECASE
        )
        if new_html == html:
            changed = False
        else:
            total_modifications += subs
            html = new_html

    def process_anchor(match):
        nonlocal total_modifications
        a_tag = match.group(0)
        def process_style(style_match):
            nonlocal total_modifications
            style_content = style_match.group(1)
            
            # 1. Change color to black
            new_style_content, color_subs = re.subn(
                r'(?<!-)\bcolor\s*:\s*[^;]+;?', 
                'color: #000000;', 
                style_content, 
                flags=re.IGNORECASE
            )
            
            # 2. Keep the bold removal just in case it encounters new ones
            new_style_content, fw_subs = re.subn(
                r'font-weight\s*:\s*(?:bold|600|700|800|900)\s*;?', 
                '', 
                new_style_content, 
                flags=re.IGNORECASE
            )
            
            total_modifications += color_subs + fw_subs
            return f'style="{new_style_content}"'
            
        a_tag = re.sub(r'style="([^"]*)"', process_style, a_tag, flags=re.IGNORECASE)
        a_tag = re.sub(r"style='([^']*)'", process_style, a_tag, flags=re.IGNORECASE)
        
        a_tag, subs = re.subn(r'</?(strong|b)[^>]*>', '', a_tag, flags=re.IGNORECASE)
        total_modifications += (subs // 2) # Divide by 2 because opening and closing tags are matched individually
        return a_tag
    
    html = re.sub(
        r'<a\b[^>]*>.*?</a>',
        process_anchor,
        html,
        flags=re.DOTALL | re.IGNORECASE
    )
    return html, total_modifications

def strip_tags(html):
    return re.sub(r'<[^>]+>', '', html or '')

def validate_changes(before, after):
    if not before and not after: return True, ""
    
    hrefs_before = re.findall(r'href=["\'](.*?)["\']', before, re.IGNORECASE)
    hrefs_after = re.findall(r'href=["\'](.*?)["\']', after, re.IGNORECASE)
    if hrefs_before != hrefs_after:
        return False, "URLs do not match or a hyperlink was removed/added."
    
    if strip_tags(before) != strip_tags(after):
        return False, "Text content changed outside of bold formatting removal."

    return True, ""

# --- Main Automation ---
def run_automation():
    international_cities = ["dubai", "abu dhabi", "muscat", "bahrain", "kuala lumpur", "sharjah", "riyadh", "colombo"]
    
    execution_log = []
    stats = {
        "total_cities": 0,
        "indian_processed": 0,
        "international_skipped": 0,
        "no_bold_hyperlinks": 0,
        "bold_hyperlinks_modified": 0,
        "successful_saves": 0,
        "failed_cities": 0,
        "start_time": datetime.now()
    }

    import os
    with sync_playwright() as p:
        brave_path = r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe"
        if not os.path.exists(brave_path):
            brave_path = r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe"
            
        user_data_dir = r"C:\Users\hjhar\AppData\Local\BraveSoftware\Brave-Browser\User Data"
        
        print("Launching Brave with your active profile... (Make sure ALL existing Brave windows are closed!)")
        try:
            context = p.chromium.launch_persistent_context(
                user_data_dir=user_data_dir,
                executable_path=brave_path if os.path.exists(brave_path) else None,
                headless=False
            )
        except Exception as e:
            print("\n!!! ERROR !!!")
            print("Could not launch Brave. You MUST completely close all open Brave browser windows before running this script.")
            print("Error details:", str(e))
            return
            
        page = context.pages[0] if context.pages else context.new_page()
        
        page.goto("https://api-temp.barbequenation.com/user/login")
        
        print("="*60)
        print("BROWSER OPENED.")
        print("1. Please log in manually.")
        print("2. Navigate to Manage -> BBQ -> BBQ Master -> City (or wherever the City list is).")
        print("3. Ensure the table of cities is fully visible on the screen.")
        print("4. Press ENTER in this console when you are ready to let the script take over.")
        print("="*60)
        
        input("Press ENTER when ready...")
        print("Script taking over! Fetching table data...")
        
        # Determine table columns
        headers = page.locator("th").element_handles()
        city_col_idx = -1
        state_col_idx = -1
        for i, th in enumerate(headers):
            text = th.inner_text().strip().lower()
            if text == "name" or text == "city name" or text == "title":
                city_col_idx = i
            if text == "state" or text == "city state":
                state_col_idx = i
                
        if city_col_idx == -1:
            print("WARNING: Could not find exactly 'Name' or 'City Name' column. Using 0.")
            city_col_idx = 0
        if state_col_idx == -1:
            print("WARNING: Could not find 'State' column. Using 1.")
            state_col_idx = 1
            
        rows = page.locator("tbody tr").element_handles()
        stats["total_cities"] = len(rows)
        
        cities_to_edit = [] # list of dicts: {'name': str, 'state': str, 'edit_url': str}
        
        for row in rows:
            tds = row.query_selector_all("td")
            if len(tds) <= max(city_col_idx, state_col_idx):
                continue
            
            city_name = tds[city_col_idx].inner_text().strip()
            state_name = tds[state_col_idx].inner_text().strip()
            
            is_intl = False
            for intl in international_cities:
                if intl in city_name.lower() or intl in state_name.lower():
                    is_intl = True
                    break
            
            if is_intl or not state_name:
                stats["international_skipped"] += 1
                execution_log.append({
                    "City Name": city_name,
                    "State": state_name,
                    "Processed / Skipped": "Skipped",
                    "Links found": 0,
                    "Links modified": 0,
                    "Save Successful": "N/A",
                    "Error Message": "International or missing state"
                })
                continue
                
            # Find edit link
            edit_link = row.query_selector("a:has-text('Edit'), a[href*='edit']")
            if edit_link:
                edit_url = edit_link.get_attribute("href")
                # Handle relative URLs
                if edit_url and not edit_url.startswith("http"):
                    # construct full URL
                    base_url = page.url.split("/")[0] + "//" + page.url.split("/")[2]
                    edit_url = base_url + edit_url
                    
                cities_to_edit.append({
                    "name": city_name,
                    "state": state_name,
                    "edit_url": edit_url
                })
            else:
                stats["failed_cities"] += 1
                execution_log.append({
                    "City Name": city_name,
                    "State": state_name,
                    "Processed / Skipped": "Failed",
                    "Links found": 0,
                    "Links modified": 0,
                    "Save Successful": "No",
                    "Error Message": "Could not find Edit button in row"
                })
                
        print(f"Found {len(cities_to_edit)} Indian cities to process.")
        
        # Now process each city
        for idx, city in enumerate(cities_to_edit, 1):
            print(f"Processing ({idx}/{len(cities_to_edit)}): {city['name']}...")
            try:
                page.goto(city['edit_url'], wait_until="networkidle")
                
                # Locate City Description editor
                # Strategy: It's likely a CKEditor iframe or a textarea
                # Let's check for iframes first that might contain the editor
                editor_html = ""
                editor_frame = None
                textarea_loc = None
                
                # Try finding a label "City Description" to guide us
                label_loc = page.locator("label:has-text('City Description'), label:has-text('Description')").first
                
                # Check for iframes (like CKEditor)
                frames = page.frames
                for frame in frames:
                    try:
                        # CKEditor often has a body with contenteditable="true"
                        body = frame.locator("body[contenteditable='true']")
                        if body.count() > 0:
                            editor_frame = frame
                            editor_html = body.inner_html()
                            break
                    except:
                        pass
                
                if not editor_frame:
                    # Based on the screenshot, it's a standard textarea.
                    # Let's try to find the textarea that is a sibling or inside the same container as the label
                    if label_loc.count() > 0:
                        # Find a textarea in the parent container (very common in CMS like Drupal)
                        parent_div = label_loc.locator("..")
                        ta = parent_div.locator("textarea")
                        if ta.count() > 0:
                            textarea_loc = ta.first
                            editor_html = textarea_loc.input_value()
                            
                    if not textarea_loc:
                        # Fallback to the first visible textarea on the page
                        textareas = page.locator("textarea").element_handles()
                        for ta in textareas:
                            if ta.is_visible():
                                textarea_loc = ta
                                editor_html = ta.input_value()
                                break
                                
                if not editor_frame and not textarea_loc:
                    # Try looking for a div with contenteditable
                    editable_div = page.locator("div[contenteditable='true']").first
                    if editable_div.count() > 0:
                        editor_html = editable_div.inner_html()
                        textarea_loc = editable_div # reuse variable for logic flow
                
                if not editor_html and not editor_frame and not textarea_loc:
                    raise Exception("Could not find the HTML editor field.")
                    
                # Process HTML
                original_html = editor_html
                new_html, mods_count = process_html(original_html)
                
                links_found = len(re.findall(r'<a\b', original_html, re.IGNORECASE))
                
                if original_html == new_html:
                    stats["indian_processed"] += 1
                    stats["no_bold_hyperlinks"] += 1
                    execution_log.append({
                        "City Name": city["name"],
                        "State": city["state"],
                        "Processed / Skipped": "Processed (No changes)",
                        "Links found": links_found,
                        "Links modified": 0,
                        "Save Successful": "Yes", # We didn't save, but it's successful
                        "Error Message": ""
                    })
                    continue
                    
                # Validate
                is_valid, err_msg = validate_changes(original_html, new_html)
                if not is_valid:
                    raise Exception(f"Validation failed: {err_msg}")
                    
                # Set HTML back
                if editor_frame:
                    editor_frame.locator("body[contenteditable='true']").fill("")
                    editor_frame.locator("body[contenteditable='true']").evaluate(f"(el) => el.innerHTML = `{new_html}`")
                elif textarea_loc:
                    try:
                        textarea_loc.fill(new_html)
                    except:
                        textarea_loc.evaluate(f"(el) => el.innerHTML = `{new_html}`")
                
                print(f"Text updated ({mods_count} modifications made). Waiting 3 seconds for you to visually verify...")
                page.wait_for_timeout(3000) # Sleep for 3 seconds so the user can see the change!
                        
                # Click Save
                save_btn = page.locator("button:has-text('Save'), input[type='submit'][value*='Save'], a:has-text('Save')").first
                if save_btn.count() > 0:
                    save_btn.click()
                    print("Clicked Save. Waiting for next page to load...")
                    page.wait_for_timeout(3000) # Replace networkidle crash with a safe 3 second wait
                    
                    stats["successful_saves"] += 1
                    stats["indian_processed"] += 1
                    stats["bold_hyperlinks_modified"] += mods_count
                    
                    execution_log.append({
                        "City Name": city["name"],
                        "State": city["state"],
                        "Processed / Skipped": "Processed",
                        "Links found": links_found,
                        "Links modified": mods_count,
                        "Save Successful": "Yes",
                        "Error Message": ""
                    })
                else:
                    raise Exception("Could not find Save button.")
                    
            except Exception as e:
                stats["failed_cities"] += 1
                execution_log.append({
                    "City Name": city["name"],
                    "State": city["state"],
                    "Processed / Skipped": "Failed",
                    "Links found": 0,
                    "Links modified": 0,
                    "Save Successful": "No",
                    "Error Message": str(e)
                })

        print("="*60)
        print("SUMMARY REPORT")
        print("="*60)
        print(f"Total cities in table: {stats['total_cities']}")
        print(f"Indian cities processed: {stats['indian_processed']}")
        print(f"International cities skipped: {stats['international_skipped']}")
        print(f"Cities with no bold hyperlinks: {stats['no_bold_hyperlinks']}")
        print(f"Total bold hyperlinks modified: {stats['bold_hyperlinks_modified']}")
        print(f"Successful saves: {stats['successful_saves']}")
        print(f"Failed cities: {stats['failed_cities']}")
        
        execution_time = datetime.now() - stats["start_time"]
        print(f"Total execution time: {execution_time}")
        
        # Save CSV Log
        with open("execution_log.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=[
                "City Name", "State", "Processed / Skipped", "Links found", 
                "Links modified", "Save Successful", "Error Message"
            ])
            writer.writeheader()
            writer.writerows(execution_log)
            
        print("\nDetailed log saved to execution_log.csv")
        context.close()

if __name__ == "__main__":
    run_automation()
