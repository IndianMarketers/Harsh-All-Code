import time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto('https://validator.schema.org/')
    page.click('text=Code snippet')
    page.wait_for_selector('.CodeMirror')
    code = '{"@context": "https://schema.org/", "@type": "Organization", "name": "Test Org"}'
    js_code = '''
    (codeText) => {
        const cmElements = document.querySelectorAll('.CodeMirror');
        for (let i = 0; i < cmElements.length; i++) {
            if (cmElements[i].CodeMirror) {
                cmElements[i].CodeMirror.setValue(codeText);
            }
        }
    }
    '''
    page.evaluate(js_code, code)
    page.click('button:has-text("Run test")')
    time.sleep(5)
    
    html = page.content()
    with open('validator_dom.html', 'w', encoding='utf-8') as f:
        f.write(html)
        
    browser.close()
