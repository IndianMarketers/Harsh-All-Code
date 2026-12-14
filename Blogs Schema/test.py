from playwright.sync_api import sync_playwright
import time
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto("https://validator.schema.org/")
    page.click("button:has-text('Run new test')")
    page.click("text='Code snippet'")
    
    code = '{"@context":"https://schema.org","@type":"Person","name":"John"}'
    page.click(".CodeMirror")
    page.evaluate("navigator.clipboard.writeText(arguments[0])", code)
    page.keyboard.press("Control+A")
    page.keyboard.press("Control+V")
    page.click("button:has-text('Run test')")
    time.sleep(3)
    html = page.content()
    with open("val.html", "w", encoding="utf-8") as f:
        f.write(html)
