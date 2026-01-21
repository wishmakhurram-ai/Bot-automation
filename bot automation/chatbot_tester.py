"""
Dakota Joe Chatbot Testing Script
Uses direct clicking on chat textarea coordinates
"""

import csv
import os
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains

URL = "https://dakotanetworks.my.site.com/dakotaMarketplace/s/"
USERNAME = "usman.arshad.fa.prod@dakota.com"
PASSWORD = "Rolus889"
PROMPTS_FILE = "prompts.txt"
PASSED_CSV = "passed_prompts.csv"
FAILED_CSV = "failed_prompts.csv"
SCREENSHOTS_DIR = "screenshots"
RESPONSE_TIMEOUT = 90  # Max wait time

# Chat textarea position (bottom right of screen, approximately)
CHAT_INPUT_X_OFFSET = -250  # from right edge
CHAT_INPUT_Y_OFFSET = -70   # from bottom edge

def setup_driver():
    options = Options()
    options.add_argument("--start-maximized")
    driver = webdriver.Chrome(options=options)
    return driver

def load_prompts(filepath):
    prompts = []
    if not os.path.exists(filepath):
        return []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and not line.startswith('"'):
                prompts.append(line)
    return prompts

def init_csv_files():
    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
    with open(PASSED_CSV, 'w', newline='', encoding='utf-8') as f:
        csv.writer(f).writerow(['Timestamp', 'Prompt', 'Generated Link'])
    with open(FAILED_CSV, 'w', newline='', encoding='utf-8') as f:
        csv.writer(f).writerow(['Timestamp', 'Prompt', 'Error'])

def save_passed(prompt, link):
    with open(PASSED_CSV, 'a', newline='', encoding='utf-8') as f:
        csv.writer(f).writerow([datetime.now().strftime('%Y-%m-%d %H:%M:%S'), prompt, link])

def save_failed(prompt, error):
    with open(FAILED_CSV, 'a', newline='', encoding='utf-8') as f:
        csv.writer(f).writerow([datetime.now().strftime('%Y-%m-%d %H:%M:%S'), prompt, error])

def take_screenshot(driver, name):
    try:
        filename = f"{SCREENSHOTS_DIR}/{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        driver.save_screenshot(filename)
        print(f"  Screenshot: {filename}")
    except:
        pass

def login(driver):
    print("Navigating to site...")
    driver.get(URL)
    time.sleep(5)
    
    # Accept cookies
    try:
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        for iframe in iframes:
            try:
                driver.switch_to.frame(iframe)
                btn = driver.find_elements(By.XPATH, "//button[text()='Accept']")
                if btn:
                    btn[0].click()
                    print("  Accepted cookies")
                driver.switch_to.default_content()
            except:
                driver.switch_to.default_content()
    except:
        pass
    
    driver.switch_to.default_content()
    
    if "SigninUI" in driver.current_url:
        print("Logging in...")
        try:
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            wait = WebDriverWait(driver, 30)
            username = wait.until(EC.presence_of_element_located((By.XPATH, "//input[@placeholder='Username or Email']")))
            username.send_keys(USERNAME)
            password = driver.find_element(By.XPATH, "//input[@type='password']")
            password.send_keys(PASSWORD)
            password.send_keys(Keys.RETURN)
            time.sleep(10)
            print("Login successful!")
        except Exception as e:
            print(f"Login error: {e}")
    
    time.sleep(5)

def find_chat_input_bar(driver):
    """Find the chat input bar at bottom right (where you can type directly)."""
    driver.switch_to.default_content()
    
    # Try to find input/textarea in main page with placeholder about reports
    selectors = [
        "input[placeholder*='report' i]",
        "input[placeholder*='Ask me' i]",
        "textarea[placeholder*='report' i]",
        "textarea[placeholder*='Ask me' i]",
        "input[placeholder*='create a report' i]",
        "textarea[placeholder*='create a report' i]",
        "[placeholder*='report' i]",
        "[placeholder*='Ask me' i]"
    ]
    
    for selector in selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            for elem in elements:
                placeholder = elem.get_attribute("placeholder") or ""
                if "report" in placeholder.lower() or "ask me" in placeholder.lower():
                    return elem
        except:
            continue
    
    return None

def click_joe_button(driver):
    """Click joe chat button/icon at bottom right."""
    print("Clicking Joe chat button...")
    width = driver.execute_script("return window.innerWidth")
    height = driver.execute_script("return window.innerHeight")
    
    # Joe button is at bottom right
    x = width - 50
    y = height - 50
    
    actions = ActionChains(driver)
    actions.move_by_offset(x, y).click().perform()
    print(f"  Clicked at ({x}, {y})")
    time.sleep(2)  # Minimal wait for chat window to open
    
    # Reset mouse to center
    ActionChains(driver).move_by_offset(-x, -y).perform()

CHAT_TEXTAREA_SELECTOR = (
    "textarea.embeddedMessagingInputFooterTextArea,"
    " textarea.chat-box,"
    " textarea[placeholder*='Type your message']"
)

def _is_interactable(el):
    try:
        if not el.is_displayed():
            return False
        if not el.is_enabled():
            return False
        aria_disabled = (el.get_attribute("aria-disabled") or "").strip().lower()
        if aria_disabled in ("true", "disabled"):
            return False
        return True
    except:
        return False

def find_chat_textarea(driver, quick_check=False):
    """Find the chat textarea either in the main document or inside iframes.

    Returns: WebElement | None
    Side-effect: driver may be left in an iframe context when returning an element.
    Caller should switch_to.default_content() after interacting.
    """
    driver.switch_to.default_content()

    # 1) Try main document first (your screenshot shows chat input is often NOT in an iframe)
    try:
        candidates = driver.find_elements(By.CSS_SELECTOR, CHAT_TEXTAREA_SELECTOR)
        for el in candidates:
            if _is_interactable(el):
                return el
    except:
        pass

    # 1b) Try Shadow DOM-aware lookup in main document (Salesforce Embedded Messaging often uses shadow roots)
    try:
        el = driver.execute_script(
            """
            const selector = arguments[0];
            function deepQuery(root) {
              if (!root) return null;
              try {
                const direct = root.querySelector(selector);
                if (direct) return direct;
              } catch(e) {}
              const treeWalker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null);
              let node = treeWalker.currentNode;
              while (node) {
                try {
                  if (node.shadowRoot) {
                    const found = deepQuery(node.shadowRoot);
                    if (found) return found;
                  }
                } catch(e) {}
                node = treeWalker.nextNode();
              }
              return null;
            }
            return deepQuery(document);
            """,
            CHAT_TEXTAREA_SELECTOR,
        )
        if el:
            return el
    except:
        pass

    # 2) Then try iframes (optionally with retries)
    max_attempts = 1 if quick_check else 5
    for attempt in range(max_attempts):
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        for iframe in iframes:
            try:
                driver.switch_to.frame(iframe)
                candidates = driver.find_elements(By.CSS_SELECTOR, CHAT_TEXTAREA_SELECTOR)
                for el in candidates:
                    if _is_interactable(el):
                        return el

                # Shadow DOM-aware lookup inside iframe document (if any open shadow roots exist)
                try:
                    el = driver.execute_script(
                        """
                        const selector = arguments[0];
                        function deepQuery(root) {
                          if (!root) return null;
                          try {
                            const direct = root.querySelector(selector);
                            if (direct) return direct;
                          } catch(e) {}
                          const treeWalker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT, null);
                          let node = treeWalker.currentNode;
                          while (node) {
                            try {
                              if (node.shadowRoot) {
                                const found = deepQuery(node.shadowRoot);
                                if (found) return found;
                              }
                            } catch(e) {}
                            node = treeWalker.nextNode();
                          }
                          return null;
                        }
                        return deepQuery(document);
                        """,
                        CHAT_TEXTAREA_SELECTOR,
                    )
                    if el:
                        return el
                except:
                    pass

                # nested iframes
                nested = driver.find_elements(By.TAG_NAME, "iframe")
                for n in nested:
                    try:
                        driver.switch_to.frame(n)
                        candidates = driver.find_elements(By.CSS_SELECTOR, CHAT_TEXTAREA_SELECTOR)
                        for el in candidates:
                            if _is_interactable(el):
                                return el
                        driver.switch_to.parent_frame()
                    except:
                        try:
                            driver.switch_to.parent_frame()
                        except:
                            pass

                driver.switch_to.default_content()
            except:
                driver.switch_to.default_content()

        if quick_check:
            break
        if attempt < max_attempts - 1:
            time.sleep(0.25)

    driver.switch_to.default_content()
    return None

def type_prompt(driver, prompt, chat_already_open=False):
    """Type prompt - handles both input bar (opens chat) and chat window.
    
    Args:
        chat_already_open: If True, skip checking for input bar and icon button.
                          Just type directly in chat window.
    """
    driver.switch_to.default_content()
    
    # If chat is already open, skip input bar check and go straight to textarea
    if not chat_already_open:
        # FIRST: Try to find input bar (where you type directly - opens chat automatically)
        input_bar = find_chat_input_bar(driver)
        
        if input_bar:
            # Type directly into input bar - this opens chat window automatically
            try:
                # Use JavaScript for fastest typing
                driver.execute_script("""
                    arguments[0].focus();
                    arguments[0].value = arguments[1];
                    arguments[0].dispatchEvent(new Event('input', {bubbles: true}));
                    var event = new KeyboardEvent('keydown', {
                        key: 'Enter',
                        code: 'Enter',
                        keyCode: 13,
                        which: 13,
                        bubbles: true
                    });
                    arguments[0].dispatchEvent(event);
                """, input_bar, prompt)
                print(f"  Sent via input bar: {prompt[:40]}...")
                return
            except:
                # Fallback: use Selenium
                try:
                    input_bar.click()
                    input_bar.clear()
                    input_bar.send_keys(prompt + Keys.RETURN)
                    print(f"  Sent via input bar: {prompt[:40]}...")
                    return
                except:
                    pass
    
    # SECOND: Find chat textarea (main doc first, then iframes)
    textarea = find_chat_textarea(driver, quick_check=chat_already_open)
    
    if textarea:
        # Chat window is open, type in textarea (prefer real key events)
        try:
            textarea.click()
            # Don't clear: some implementations break on clear(); instead select-all then type
            textarea.send_keys(Keys.CONTROL, "a")
            textarea.send_keys(prompt)
            textarea.send_keys(Keys.ENTER)
            print(f"  Sent: {prompt[:40]}...")
            driver.switch_to.default_content()
            return
        except Exception as e:
            # JS fallback (for some Salesforce embedded chat implementations)
            try:
                driver.execute_script(
                    """
                    const el = arguments[0];
                    const value = arguments[1];
                    el.focus();
                    el.value = value;
                    el.dispatchEvent(new Event('input', {bubbles:true}));
                    el.dispatchEvent(new Event('change', {bubbles:true}));
                    el.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', code:'Enter', keyCode:13, which:13, bubbles:true}));
                    el.dispatchEvent(new KeyboardEvent('keyup', {key:'Enter', code:'Enter', keyCode:13, which:13, bubbles:true}));
                    """,
                    textarea,
                    prompt,
                )
                print(f"  Sent (js fallback): {prompt[:40]}...")
                driver.switch_to.default_content()
                return
            except:
                print(f"  Send failed: {e}")
                driver.switch_to.default_content()
    
    # THIRD: No input bar and no chat window - click icon button to open chat (only if not already open)
    if not chat_already_open:
        print("  Opening chat...")
        click_joe_button(driver)
        time.sleep(1)  # Minimal wait
        
        # Now try to find textarea again
        textarea = find_chat_textarea(driver, quick_check=False)
        if textarea:
            try:
                textarea.click()
                textarea.send_keys(Keys.CONTROL, "a")
                textarea.send_keys(prompt)
                textarea.send_keys(Keys.ENTER)
                print(f"  Sent: {prompt[:40]}...")
                driver.switch_to.default_content()
                return
            except:
                pass
    
    # FINAL FALLBACK: Use coordinate clicking
    driver.switch_to.default_content()
    width = driver.execute_script("return window.innerWidth")
    height = driver.execute_script("return window.innerHeight")
    x = width + CHAT_INPUT_X_OFFSET
    y = height + CHAT_INPUT_Y_OFFSET
    actions = ActionChains(driver)
    actions.move_by_offset(x, y).click().send_keys(prompt).send_keys(Keys.RETURN).perform()
    ActionChains(driver).move_by_offset(-x, -y).perform()
    print(f"  Sent via coordinates: {prompt[:40]}...")

def count_report_links(driver):
    """Count report links by searching all iframes - optimized for speed.
    Ignores general reports page links, only counts actual generated report links.
    """
    count = 0
    last_link = None
    
    # Links to ignore (general reports pages, not actual generated reports)
    IGNORE_PATTERNS = [
        "/dakota-joe-reports",  # General reports page
        "dakota-joe-reports",   # General reports page (anywhere in URL)
    ]
    
    def is_valid_report_link(href, text):
        """Check if link is a valid generated report link (not general reports page).
        
        Valid report links have pattern: /report/00OWF000002xVWT2A2 (with report ID)
        Invalid links: /dakota-joe-reports (general reports page, no ID)
        """
        if not href:
            return False
        
        # Must have "Report" or "View" in text
        if not ("Report" in text or "View" in text):
            return False
        
        # Ignore the general reports page (ends with /dakota-joe-reports, no report ID)
        if href.endswith("/dakota-joe-reports") or href.endswith("/dakota-joe-reports/"):
            return False
        
        # Valid generated report links must contain /report/ followed by an ID
        # Pattern: /report/00OWF000002xVWT2A2
        if "/report/" in href:
            # Extract the part after /report/
            parts = href.split("/report/")
            if len(parts) > 1:
                report_id = parts[1].split("/")[0].split("?")[0]  # Get ID, remove query params
                # Report ID should be alphanumeric and at least 10 chars (like 00OWF000002xVWT2A2)
                if len(report_id) >= 10 and report_id.replace("_", "").replace("-", "").isalnum():
                    return True
        
        # If it doesn't match the /report/ID pattern, ignore it
        return False
    
    try:
        driver.switch_to.default_content()
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        
        for iframe in iframes:
            try:
                driver.switch_to.frame(iframe)
                
                # Find links with "Report" or "View" text (faster XPath)
                links = driver.find_elements(By.XPATH, "//a[contains(text(), 'Report') or contains(text(), 'View')]")
                for link in links:
                    try:
                        href = link.get_attribute("href")
                        text = link.text or ""
                        if is_valid_report_link(href, text):
                            count += 1
                            last_link = href
                    except:
                        continue
                
                # Only check nested if no links found in main iframe
                if count == 0:
                    nested = driver.find_elements(By.TAG_NAME, "iframe")
                    for n in nested:
                        try:
                            driver.switch_to.frame(n)
                            links = driver.find_elements(By.XPATH, "//a[contains(text(), 'Report') or contains(text(), 'View')]")
                            for link in links:
                                try:
                                    href = link.get_attribute("href")
                                    text = link.text or ""
                                    if is_valid_report_link(href, text):
                                        count += 1
                                        last_link = href
                                except:
                                    continue
                            driver.switch_to.parent_frame()
                        except:
                            try:
                                driver.switch_to.parent_frame()
                            except:
                                pass
                
                driver.switch_to.default_content()
            except:
                driver.switch_to.default_content()
    except:
        driver.switch_to.default_content()
    
    return count, last_link

def check_for_text_response(driver):
    """Check if bot replied with text (no link) - means it's done."""
    driver.switch_to.default_content()
    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    for iframe in iframes:
        try:
            driver.switch_to.frame(iframe)
            # Check for common "no results" or text responses
            texts = driver.find_elements(By.XPATH, "//*[contains(text(), 'sorry') or contains(text(), 'Sorry') or contains(text(), 'cannot') or contains(text(), 'unable') or contains(text(), 'no results')]")
            if texts:
                driver.switch_to.default_content()
                return True
            driver.switch_to.default_content()
        except:
            driver.switch_to.default_content()
    return False

def wait_for_new_link(driver, initial_count, timeout=RESPONSE_TIMEOUT):
    """Wait for a new report link to appear - ultra-fast detection."""
    start = time.time()
    stable_count = 0
    last_count = initial_count
    last_print = 0
    
    # Check every 0.2 seconds for ultra-fast detection
    while time.time() - start < timeout:
        time.sleep(0.2)  # Faster checking
        current_count, last_link = count_report_links(driver)
        
        # If new link found, return IMMEDIATELY (no delays)
        if current_count > initial_count and last_link:
            elapsed = int(time.time() - start)
            print(f"  ✓ Link found! ({current_count} total, {elapsed}s)")
            return last_link
        
        # Print status every 5 seconds to avoid spam
        elapsed = int(time.time() - start)
        if elapsed - last_print >= 5:
            print(f"  Links: {current_count} ({elapsed}s elapsed)")
            last_print = elapsed
        
        # If count hasn't changed for 15 seconds, check for text response
        if current_count == last_count:
            stable_count += 1
            if stable_count >= 75:  # 15 seconds with no change (75 * 0.2s)
                if check_for_text_response(driver):
                    print("  Bot replied with text only (no link)")
                    return None
                # If no text response and no link after 60s, give up
                if time.time() - start > 60:
                    print("  Timeout - no link after 60s")
                    return None
        else:
            stable_count = 0
            last_count = current_count
    
    return None

def main():
    print("=" * 60)
    print("Dakota Joe Chatbot Testing Script")
    print("=" * 60)
    
    init_csv_files()
    prompts = load_prompts(PROMPTS_FILE)
    
    if not prompts:
        print("No prompts found")
        return
    
    print(f"Loaded {len(prompts)} prompts")
    
    driver = setup_driver()
    passed = 0
    failed = 0
    
    try:
        login(driver)
        print("Waiting for page...")
        time.sleep(10)
        
        # Track if chat window is already open (after first prompt)
        chat_is_open = False
        
        for i, prompt in enumerate(prompts, 1):
            print(f"\n[{i}/{len(prompts)}] {prompt[:60]}...")
            
            try:
                # Get initial link count
                initial_count, _ = count_report_links(driver)
                print(f"  Initial links: {initial_count}")
                
                # Type and send the prompt (fast - no delays)
                # After first prompt, chat is open, so skip button clicking
                type_prompt(driver, prompt, chat_already_open=chat_is_open)
                chat_is_open = True  # After first prompt, chat is definitely open
                
                # Wait for new link (ultra-fast detection - checks every 0.2s)
                new_link = wait_for_new_link(driver, initial_count)
                
                if new_link:
                    # Save in background (non-blocking) and immediately continue
                    print(f"  ✓ PASSED - {new_link[:60]}...")
                    save_passed(prompt, new_link)  # Quick save
                    passed += 1
                    # IMMEDIATELY continue to next prompt - no delays
                else:
                    print(f"  ✗ FAILED - No link found")
                    save_failed(prompt, "No link found")
                    take_screenshot(driver, f"failed_{i}")
                    failed += 1
                    
            except Exception as e:
                print(f"  ✗ ERROR - {e}")
                save_failed(prompt, str(e))
                take_screenshot(driver, f"failed_{i}")
                failed += 1
                
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            driver.quit()
        except:
            pass
    
    print(f"\n{'='*60}")
    print(f"RESULTS: Passed={passed}, Failed={failed}")
    print("=" * 60)

if __name__ == "__main__":
    main()
