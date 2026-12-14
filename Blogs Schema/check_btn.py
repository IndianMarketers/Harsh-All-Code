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
    page.click('#new-test-submit-button')
    
    # wait for results to load
    page.wait_for_selector('text=/ERRORS/i')
    time.sleep(2)
    
    print('Before change, validate button disabled?', page.locator('#validate-button').get_attribute('disabled'))
    
    # Change code
    code2 = '{"@context": "https://schema.org/", "@type": "Person", "name": "Test Person"}'
    page.evaluate(js_code, code2)
    
    print('After change, validate button disabled?', page.locator('#validate-button').get_attribute('disabled'))
    
    # try to enable and click
    page.evaluate("document.querySelector('#validate-button').disabled = false")
    page.click('#validate-button')
    
    time.sleep(2)
    print('Did we get Person?', 'Person' in page.inner_text('body'))
    
    browser.close()
