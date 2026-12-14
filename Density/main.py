import time
import os
import math
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc
from selenium.common.exceptions import TimeoutException, WebDriverException

from excel_handler import ExcelHandler
from utils import human_delay, occasional_pause, human_type, random_scroll

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def setup_browser():
    options = uc.ChromeOptions()
    # options.add_argument('--headless') # Headless might trigger more bot detection, keep visible for now or use specific headless mode
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--window-size=1280,800")
    # You can specify a profile directory if you want persistent sessions:
    # options.add_argument(r"--user-data-dir=C:\\Path\\To\\Chrome\\Profile")
    
    driver = uc.Chrome(options=options, version_main=150)
    driver.set_page_load_timeout(30)
    return driver

def search_google(driver, keyword):
    logging.info(f"Navigating to Google for keyword: {keyword}")
    try:
        driver.get("https://www.google.com")
        human_delay(500, 1500)
        
        # Handle cookie popup if present
        try:
            accept_buttons = driver.find_elements(By.XPATH, "//button[contains(., 'Accept all') or contains(., 'I agree')]")
            if accept_buttons and accept_buttons[0].is_displayed():
                accept_buttons[0].click()
                human_delay(1000, 2000)
        except:
            pass

        search_box = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "q"))
        )
        
        search_box.clear()
        human_delay(200, 500)
        
        human_type(search_box, keyword)
        human_delay(200, 500)
        search_box.send_keys(Keys.RETURN)
        
        # Wait for results to load
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.ID, "search"))
        )
        human_delay(1000, 2000)
        random_scroll(driver)
        return True
    except Exception as e:
        logging.error(f"Failed to search Google for '{keyword}': {e}")
        return False

def extract_organic_competitors(driver):
    urls = []
    try:
        # Approach 1: Standard link containing h3 inside #search
        a_tags = driver.find_elements(By.XPATH, "//div[@id='search']//a[.//h3]")
        
        # Approach 2: Any link containing h3 (if #search is missing)
        if not a_tags:
            a_tags = driver.find_elements(By.XPATH, "//a[.//h3]")
            
        # Approach 3: Google A/B testing often uses div role="heading" instead of h3
        if not a_tags:
            a_tags = driver.find_elements(By.XPATH, "//a[.//div[@role='heading']]")
            
        # Approach 4: Classic div.g fallback
        if not a_tags:
            g_divs = driver.find_elements(By.CSS_SELECTOR, "div.g")
            a_tags = []
            for g in g_divs:
                try:
                    a_tags.append(g.find_element(By.CSS_SELECTOR, "a"))
                except:
                    pass

        for a_tag in a_tags:
            try:
                url = a_tag.get_attribute("href")
                
                # Exclude internal google links, youtube (videos), etc.
                if url and "youtube.com" not in url and "google.com" not in url and not url.startswith(("/", "javascript:")):
                    if url not in urls: # Avoid duplicates from site links
                        urls.append(url)
                        logging.info(f"Found organic competitor: {url}")
            except:
                continue
            
            if len(urls) == 3:
                break
                
    except Exception as e:
        logging.error(f"Error extracting competitors: {e}")
        
    return urls

def count_keyword_on_page(driver, url, keyword):
    retry_count = 0
    max_retries = 2
    
    while retry_count <= max_retries:
        try:
            logging.info(f"Visiting competitor: {url} (Attempt {retry_count + 1})")
            
            try:
                driver.set_page_load_timeout(15) # Shorter timeout for specific slow sites
                driver.get(url)
                # Wait for document to be ready
                WebDriverWait(driver, 10).until(
                    lambda d: d.execute_script('return document.readyState') == 'complete'
                )
            except TimeoutException:
                logging.warning(f"Timeout waiting for full load on {url}. Attempting to extract text anyway...")
                
            human_delay(1000, 2000)
            random_scroll(driver)
            
            final_url = driver.current_url
            
            # Check for CAPTCHA
            if "captcha" in final_url.lower() or "challenge" in final_url.lower():
                logging.warning(f"CAPTCHA DETECTED on {final_url}!")
                logging.warning("Please solve the CAPTCHA manually in the browser window. The script is paused and will automatically resume once solved.")
                
                # Wait indefinitely until the user solves the captcha and the URL changes
                while "captcha" in driver.current_url.lower() or "challenge" in driver.current_url.lower():
                    time.sleep(2)
                    
                logging.info("CAPTCHA solved! Proceeding with extraction...")
                # Wait for the actual page to load after captcha
                WebDriverWait(driver, 10).until(
                    lambda d: d.execute_script('return document.readyState') == 'complete'
                )
                human_delay(1000, 2000)
                final_url = driver.current_url
            
            js_script = """
            function countOccurrences(keyword) {
                if (!keyword) return 0;
                var escapedKeyword = keyword.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&');
                var regex = new RegExp(escapedKeyword, 'gi');
                var text = document.body ? document.body.textContent : '';
                var matches = text.match(regex);
                return matches ? matches.length : 0;
            }
            return countOccurrences(arguments[0]);
            """
            
            count = driver.execute_script(js_script, keyword)
            logging.info(f"Found keyword '{keyword}' {count} times on {final_url}")
            return final_url, count
            
        except WebDriverException as e:
            logging.warning(f"WebDriver exception visiting {url}: {e}")
            if "timeout" in str(e).lower() or "renderer" in str(e).lower():
                logging.warning("Renderer crashed or timed out severely. Skipping this competitor to avoid getting stuck.")
                return "ERROR", 0
            retry_count += 1
        except Exception as e:
            logging.warning(f"Unexpected error on {url}: {e}")
            retry_count += 1
            
        human_delay(1000, 2000) # Wait before retry
        
    return "ERROR", 0

def main():
    excel_file = "KW dencity - harsh.xlsx"
    if not os.path.exists(excel_file):
        logging.error(f"Excel file '{excel_file}' not found in the current directory.")
        return

    excel = ExcelHandler(excel_file)
    driver = None

    try:
        driver = setup_browser()
        
        start_keyword = "house of abhinandan lodha bicholim" # Set this to None to rely entirely on auto-resume
        found_start = False if start_keyword else True

        for row_idx, keyword in excel.get_keywords():
            if start_keyword:
                if not found_start:
                    if keyword.lower() == start_keyword.lower():
                        found_start = True
                    else:
                        continue
            else:
                # Standard auto-resume logic: skip if average density is already filled
                if excel.sheet.cell(row=row_idx, column=8).value is not None:
                    continue

            logging.info(f"\n{'='*50}\nProcessing Keyword: {keyword}\n{'='*50}")
            
            # Self-healing: Check if the browser session is still alive (user closed it or it crashed)
            try:
                _ = driver.title
            except Exception:
                logging.error("Browser session is dead (invalid session id). Restarting Chrome automatically...")
                try:
                    driver.quit()
                except:
                    pass
                driver = setup_browser()
            
            # Robust Search Retry Mechanism
            success = False
            for search_attempt in range(3):
                success = search_google(driver, keyword)
                if success:
                    break
                else:
                    logging.warning(f"Search failed for '{keyword}'. Restarting browser and retrying ({search_attempt+1}/3)...")
                    try:
                        driver.quit()
                    except:
                        pass
                    driver = setup_browser()
                    human_delay(1000, 2000)

            if not success:
                logging.error(f"Completely failed to search '{keyword}' after 3 attempts. Skipping.")
                continue
                
            competitor_urls = extract_organic_competitors(driver)
            
            if not competitor_urls:
                logging.warning("No organic competitors found.")
                continue
                
            densities = []
            
            for i in range(3):
                comp_index = i + 1
                if i < len(competitor_urls):
                    url = competitor_urls[i]
                    final_url, count = count_keyword_on_page(driver, url, keyword)
                    excel.update_competitor_data(row_idx, comp_index, final_url, count)
                    if count > 0 or final_url != "ERROR":
                        densities.append(count)
                else:
                    # Clear out or leave blank if less than 3 competitors
                    logging.info(f"Competitor {comp_index} missing.")
            
            # Calculate Average
            if densities:
                average = round(sum(densities) / len(densities))
                excel.update_average_density(row_idx, average)
                logging.info(f"Average Density calculated: {average}")
            else:
                excel.update_average_density(row_idx, 0)
                logging.info("Average Density calculated: 0 (No valid data)")
                
            # Save after every keyword to prevent data loss
            excel.save()
            
            occasional_pause()
            
    except Exception as e:
        logging.error(f"Critical error in main loop: {e}")
    finally:
        if driver:
            driver.quit()
        # Final save just in case
        excel.save()
        logging.info("Automation completed.")

if __name__ == "__main__":
    main()
