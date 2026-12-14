from playwright.sync_api import sync_playwright

print("Starting playwright test...")
try:
    with sync_playwright() as p:
        print("Playwright context initialized.")
        browser = p.chromium.launch(headless=False)
        print("Browser launched successfully.")
        browser.close()
        print("Browser closed.")
except Exception as e:
    print(f"Error launching browser: {e}")
