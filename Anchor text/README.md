# Anchor Text Extractor Automation

This tool reads an Excel file containing `Page URL` and `Broken Link URL`, visits the `Page URL`, and extracts the anchor text corresponding to the `Broken Link URL`. 

## Prerequisites

1. Ensure you have Python installed (Python 3.8 or newer recommended).
2. Open a terminal (PowerShell or Command Prompt) in this folder.
3. Install the required Python packages by running:
   ```powershell
   pip install -r requirements.txt
   ```
4. Install the Playwright browser binaries by running:
   ```powershell
   playwright install chromium
   ```

## Usage

1. Place your input Excel file in this folder (e.g., `input_links.xlsx`).
2. Run the script from the terminal by providing the file path:
   ```powershell
   python extract_anchors.py input_links.xlsx
   ```
3. Wait for the automation to finish processing. The script groups by `Page URL` and will only visit each page once to optimize performance.
4. The output will be saved in the same folder with the name appended by `_with_saved_anchor_text.xlsx` (e.g., `input_links_with_saved_anchor_text.xlsx`).

## Features
- **Performance**: Groups by `Page URL` so each page is loaded exactly once.
- **Robust matching**: Normalizes URLs, handles query params, URL encoding, absolute vs relative resolution.
- **Multiple Matches**: Joins multiple matches with ` | `.
- **Error Handling**: Handles timeouts, 404s (`PAGE ERROR`), missing elements (`NOT FOUND`), and empty anchor texts (`EMPTY ANCHOR TEXT`).
- **Data Integrity**: Preserves original row order, leaves other columns untouched.
