from playwright.sync_api import sync_playwright
import time

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto("https://api-temp.barbequenation.com/user/login", timeout=0)
        
        print("Browser opened. Please log in and navigate to the Edit page of any Indian city.", flush=True)
        print("Waiting for signal to inspect...", flush=True)
        
        # We will wait until we receive input (which I will send when you tell me you're ready)
        try:
            input()
        except EOFError:
            pass
        
        print("Inspecting page...", flush=True)
        
        html = page.content()
        with open("page_dump.html", "w", encoding="utf-8") as f:
            f.write(html)
        
        # Try to find iframes and dump their contents because HTML editors (CKEditor etc) often use iframes
        iframes = page.frames
        for i, frame in enumerate(iframes):
            try:
                frame_html = frame.content()
                with open(f"iframe_{i}_dump.html", "w", encoding="utf-8") as f:
                    f.write(frame_html)
            except Exception as e:
                pass
                
        print("Dump complete. Closing browser.", flush=True)
        browser.close()

if __name__ == "__main__":
    main()
