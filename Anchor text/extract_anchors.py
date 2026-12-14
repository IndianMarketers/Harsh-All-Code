import asyncio
from playwright.async_api import async_playwright
import pandas as pd
import re
from urllib.parse import urljoin, unquote, urlsplit, urlunsplit
import argparse
import sys
import os

def normalize_url(url, base_url=None):
    if not isinstance(url, str) or not url.strip():
        return ""
    # Resolve relative URL using base_url if provided
    if base_url:
        url = urljoin(base_url, url)
        
    # Decode URL encoding (e.g. %20 -> space)
    url = unquote(url)
    
    # Parse URL components
    parsed = urlsplit(url)
    
    # Normalize path (remove trailing slash for consistent comparison, unless it's root '/')
    path = parsed.path
    if path.endswith('/') and len(path) > 1:
        path = path[:-1]
        
    # Reconstruct URL (omitting fragment/hash as it's not relevant for page fetching)
    normalized = urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(), path, parsed.query, ''))
    return normalized

def clean_anchor_text(text):
    if not text:
        return ""
    # Remove HTML tags (innerText usually handles this, but just in case)
    text = re.sub(r'<[^>]+>', '', text)
    # Remove extra spaces, line breaks, and whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text

async def process_page(page, page_url, broken_urls_for_page):
    results = {b_url: "NOT FOUND" for b_url in broken_urls_for_page}
    try:
        # Navigate to the page
        response = await page.goto(page_url, wait_until="domcontentloaded", timeout=30000)
        
        # If response is completely missing or a major error occurred
        if not response:
            return {b_url: "PAGE ERROR" for b_url in broken_urls_for_page}
            
        # Give JS-rendered links a bit more time
        try:
            await page.wait_for_load_state("networkidle", timeout=5000)
        except:
            pass # Timeout on networkidle is okay, continue processing
            
        # Extract all anchor tags using JS evaluate to get both href and innerText
        anchors = await page.evaluate('''() => {
            return Array.from(document.querySelectorAll('a')).map(a => {
                return {
                    href: a.getAttribute('href'),
                    text: a.innerText || a.textContent
                };
            });
        }''')
        
        # Determine base URI for resolving relative links properly
        base_uri = await page.evaluate('document.baseURI')
        
        extracted_links = []
        for a in anchors:
            href = a.get('href')
            text = a.get('text', '')
            if href:
                norm_href = normalize_url(href, base_uri)
                clean_text = clean_anchor_text(text)
                extracted_links.append((norm_href, clean_text))
                
        # Compare extracted links with the broken URLs
        for b_url in broken_urls_for_page:
            norm_b_url = normalize_url(b_url, base_uri)
            matches = []
            
            for href, text in extracted_links:
                if href == norm_b_url:
                    if text:
                        matches.append(text)
                    else:
                        matches.append("EMPTY ANCHOR TEXT")
            
            if matches:
                # Remove duplicates while preserving insertion order
                unique_matches = []
                for m in matches:
                    if m not in unique_matches:
                        unique_matches.append(m)
                
                # Format output as required
                if all(m == "EMPTY ANCHOR TEXT" for m in unique_matches):
                    results[b_url] = "EMPTY ANCHOR TEXT"
                else:
                    # If there's a mix of empty and non-empty, prioritize the valid texts
                    valid_texts = [m for m in unique_matches if m != "EMPTY ANCHOR TEXT"]
                    results[b_url] = " | ".join(valid_texts)
                    
        return results

    except Exception as e:
        print(f"  [-] Error processing {page_url}: {str(e)}")
        return {b_url: "PAGE ERROR" for b_url in broken_urls_for_page}

async def main(input_file):
    if not os.path.exists(input_file):
        print(f"Error: File '{input_file}' not found.")
        sys.exit(1)
        
    try:
        df = pd.read_excel(input_file)
    except Exception as e:
        print(f"Error reading Excel file '{input_file}': {e}")
        sys.exit(1)
        
    if "Page URL" not in df.columns or "Broken Link URL" not in df.columns:
        print("Error: Input Excel must contain 'Page URL' and 'Broken Link URL' columns.")
        sys.exit(1)
        
    # Initialize Saved Anchor Text column if it doesn't exist
    if "Saved Anchor Text" not in df.columns:
        df["Saved Anchor Text"] = ""
        
    # Identify unique Page URLs to visit each page exactly once
    page_groups = df.groupby("Page URL")
    
    total_processed_rows = 0
    found_count = 0
    not_found_count = 0
    error_count = 0
    empty_count = 0
    
    print("Starting Playwright automation...")
    async with async_playwright() as p:
        # Launch Chromium headless
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        
        for page_url, group in page_groups:
            # Skip invalid URLs
            if pd.isna(page_url) or not str(page_url).strip():
                continue
                
            # Find unique broken URLs for this specific page
            broken_urls = group["Broken Link URL"].dropna().unique().tolist()
            if not broken_urls:
                continue
                
            print(f"[*] Loading Page: {page_url} (Found {len(broken_urls)} unique broken links to check)")
            
            page = await context.new_page()
            results = await process_page(page, page_url, broken_urls)
            await page.close()
            
            # Write results back to dataframe for the current group
            for idx in group.index:
                b_url = df.at[idx, "Broken Link URL"]
                if pd.isna(b_url):
                    continue
                
                result = results.get(b_url, "NOT FOUND")
                df.at[idx, "Saved Anchor Text"] = result
                
                # Update statistics
                total_processed_rows += 1
                if result == "NOT FOUND":
                    not_found_count += 1
                elif result == "PAGE ERROR":
                    error_count += 1
                elif result == "EMPTY ANCHOR TEXT":
                    empty_count += 1
                else:
                    found_count += 1
                    
        await browser.close()
        
    # Save Output
    base_name = os.path.splitext(os.path.basename(input_file))[0]
    dir_name = os.path.dirname(input_file)
    output_file = os.path.join(dir_name, f"{base_name}_with_saved_anchor_text.xlsx")
    
    try:
        # Ensure row order and other columns are preserved
        df.to_excel(output_file, index=False)
        print("\n--- Final Validation & Statistics ---")
        print(f"Total number of rows processed: {total_processed_rows}")
        print(f"Number of successfully found anchor texts: {found_count}")
        print(f"Number of NOT FOUND: {not_found_count}")
        print(f"Number of PAGE ERROR: {error_count}")
        print(f"Number of EMPTY ANCHOR TEXT: {empty_count}")
        print(f"Location/name of the generated output Excel file: {output_file}")
    except Exception as e:
        print(f"Error saving output Excel file: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract anchor text for broken links from an Excel file.")
    parser.add_argument("input_file", help="Path to the input Excel file")
    args = parser.parse_args()
    
    # Use asyncio to run the async main function
    asyncio.run(main(args.input_file))
