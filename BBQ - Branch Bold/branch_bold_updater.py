import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace', line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace', line_buffering=True)

import requests
from bs4 import BeautifulSoup
import csv
import time
import re

BASE_URL = "https://api-temp.barbequenation.com"
USERNAME = "marketing-team"
PASSWORD = 'f<X35"m2\\%s8'

OLD_STYLE = 'style="color:#000000;font-weight:600;text-decoration:none;"'
NEW_STYLE = 'style="color:#000000;font-weight:400;text-decoration:none;"'

LOG_FILE = "branch_update_log.csv"

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0"
})
session.verify = False

def login():
    print("Logging in...")
    login_url = f"{BASE_URL}/user/login"
    r = session.get(login_url, verify=False)
    soup = BeautifulSoup(r.text, "html.parser")
    form_build_id = soup.find("input", {"name": "form_build_id"})["value"]
    form_token = soup.find("input", {"name": "form_token"})
    form_token = form_token["value"] if form_token else ""
    data = {
        "name": USERNAME,
        "pass": PASSWORD,
        "form_build_id": form_build_id,
        "form_token": form_token,
        "form_id": "user_login_form",
        "op": "Log in"
    }
    r2 = session.post(login_url, data=data, allow_redirects=True)
    if "Log out" in r2.text or "admin" in r2.url:
        print("[OK] Login successful!")
        return True
    else:
        print("[ERR] Login failed! Check credentials.")
        return False

def get_all_branch_edit_links():
    all_links = []
    page = 0
    while True:
        url = f"{BASE_URL}/admin/bbq-master/entities/branch?name=&status=All&page={page}"
        print(f"  Fetching branch list page {page}...")
        r = session.get(url)
        soup = BeautifulSoup(r.text, "html.parser")
        # Find all edit links in the operations column
        links = soup.select("a[href*='/edit']")
        page_links = []
        for a in links:
            href = a["href"]
            if re.search(r"/admin/bbq-master/entities/branch/\d+/edit", href):
                # Get branch name from row
                row = a.find_parent("tr")
                name_cell = row.find("td") if row else None
                # Get all tds, branch name is usually in 2nd td
                tds = row.find_all("td") if row else []
                # Col 0=checkbox, 1=ID, 2=Branch Name, 3=Store Code, 4=City, 5=Published, 6=Operations
                branch_name = tds[2].get_text(strip=True) if len(tds) > 2 else "Unknown"
                full_url = BASE_URL + href if href.startswith("/") else href
                page_links.append((branch_name, full_url))

        if not page_links:
            print(f"  No more branches found at page {page}. Stopping.")
            break

        all_links.extend(page_links)

        # Check if there's a "next" page
        next_link = soup.select_one("a[title='Go to next page'], li.pager__item--next a")
        if not next_link:
            break
        page += 1

    print(f"\n[OK] Found {len(all_links)} total branches across all pages.\n")
    return all_links

def process_branch(branch_name, edit_url):
    try:
        r = session.get(edit_url)
        soup = BeautifulSoup(r.text, "html.parser")

        # Find the Branch Description textarea by name pattern
        desc_field = None
        for ta in soup.find_all("textarea"):
            name_attr = ta.get("name", "")
            if "branch_description" in name_attr.lower() or "field_branch_description" in name_attr.lower():
                desc_field = ta
                break

        if not desc_field:
            # Fallback: find any textarea with the target style string
            for ta in soup.find_all("textarea"):
                content = ta.string or ""
                if OLD_STYLE in content:
                    desc_field = ta
                    break

        if not desc_field:
            return "Not Updated", "Branch Description not found or empty"

        original_content = desc_field.string or ""
        if OLD_STYLE not in original_content:
            return "Not Updated", "Target style not found in description"

        # Replace the style
        new_content = original_content.replace(OLD_STYLE, NEW_STYLE)
        count = original_content.count(OLD_STYLE)

        # Build form data from the page
        form = soup.find("form", id=re.compile("bbq-branch|entity-form|branch-form", re.I))
        if not form:
            form = soup.find("form")  # fallback to first form

        if not form:
            return "Error", "Could not find form"

        form_data = {}
        for inp in form.find_all(["input", "textarea", "select"]):
            name = inp.get("name")
            if not name:
                continue
            tag = inp.name
            if tag == "input":
                itype = inp.get("type", "text").lower()
                if itype in ("submit", "button", "image"):
                    continue
                if itype == "checkbox":
                    if inp.get("checked"):
                        form_data[name] = inp.get("value", "1")
                elif itype == "radio":
                    if inp.get("checked"):
                        form_data[name] = inp.get("value", "")
                else:
                    form_data[name] = inp.get("value", "")
            elif tag == "textarea":
                form_data[name] = inp.string or ""
            elif tag == "select":
                selected = inp.find("option", selected=True)
                form_data[name] = selected["value"] if selected else ""

        # Inject the updated description
        form_data[desc_field["name"]] = new_content
        form_data["op"] = "Save"

        # Submit the form
        action = form.get("action", edit_url)
        if action.startswith("/"):
            action = BASE_URL + action

        r2 = session.post(action, data=form_data, allow_redirects=True)
        if r2.status_code == 200:
            return "Updated", f"Replaced {count} instance(s) of font-weight:600 -> 400"
        else:
            return "Error", f"Save returned status {r2.status_code}"

    except Exception as e:
        return "Error", str(e)

def main():
    if not login():
        return

    print("\nFetching all branch pages...")
    branches = get_all_branch_edit_links()

    if not branches:
        print("No branches found. Exiting.")
        return

    log = []
    total = len(branches)

    print(f"Processing {total} branches...\n")
    print(f"{'#':<5} {'Branch Name':<40} {'Status':<15} {'Notes'}")
    print("-" * 90)

    for i, (branch_name, edit_url) in enumerate(branches, 1):
        status, notes = process_branch(branch_name, edit_url)
        log.append({"Branch Name": branch_name, "Status": status, "Notes": notes, "Edit URL": edit_url})
        print(f"{i:<5} {branch_name:<40} {status:<15} {notes}")
        time.sleep(0.3)  # Small delay to be respectful to server

    # Save log to CSV
    with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Branch Name", "Status", "Notes", "Edit URL"])
        writer.writeheader()
        writer.writerows(log)

    updated = sum(1 for r in log if r["Status"] == "Updated")
    not_updated = sum(1 for r in log if r["Status"] == "Not Updated")
    errors = sum(1 for r in log if r["Status"] == "Error")

    print(f"\n{'='*90}")
    print(f"[OK] Done! Updated: {updated} | Skipped: {not_updated} | Errors: {errors}")
    print(f"Full log saved to: {LOG_FILE}")

if __name__ == "__main__":
    main()