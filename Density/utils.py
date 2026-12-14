import time
import random

def human_delay(min_ms=500, max_ms=1500):
    """Sleeps for a random duration between min_ms and max_ms."""
    delay = random.randint(min_ms, max_ms) / 1000.0
    time.sleep(delay)

def occasional_pause():
    """Occasionally pauses for 1-2 seconds to simulate human reading/resting."""
    if random.random() < 0.2:  # 20% chance to pause
        delay = random.randint(1000, 2000) / 1000.0
        time.sleep(delay)

def human_type(element, text, min_delay_ms=30, max_delay_ms=80):
    """Types text into a selenium element with random delays between keystrokes."""
    for char in text:
        element.send_keys(char)
        delay = random.randint(min_delay_ms, max_delay_ms) / 1000.0
        time.sleep(delay)

def random_scroll(driver):
    """Performs small random scrolls."""
    scroll_amount = random.randint(100, 400)
    direction = random.choice([1, -1]) if random.random() < 0.2 else 1 # mostly down, sometimes up
    driver.execute_script(f"window.scrollBy(0, {scroll_amount * direction});")
    human_delay(200, 800)
