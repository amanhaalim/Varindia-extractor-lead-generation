import random
import time
import logging
import subprocess
import re
from typing import Optional

import undetected_chromedriver as uc
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, WebDriverException

from config import settings

logger = logging.getLogger(__name__)


def get_chrome_major_version() -> int:
    """
    Detect installed Chrome major version on Windows
    """
    try:
        output = subprocess.check_output(
            ["chrome", "--version"],
            stderr=subprocess.STDOUT,
            shell=True,
            text=True
        )
        match = re.search(r"(\d+)\.", output)
        if match:
            return int(match.group(1))
    except Exception:
        pass

    # Fallback (your current confirmed version)
    return 144


class SeleniumDriver:
    """Manages Selenium WebDriver with anti-detection features"""

    def __init__(self):
        self.driver: Optional[uc.Chrome] = None
        self.wait: Optional[WebDriverWait] = None

    def initialize(self) -> uc.Chrome:
        logger.info("Initializing Selenium WebDriver (undetected-chromedriver)...")

        chrome_major = get_chrome_major_version()
        logger.info(f"Detected Chrome major version: {chrome_major}")

        chrome_options = uc.ChromeOptions()

        if settings.HEADLESS_MODE:
            chrome_options.add_argument("--headless=new")

        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--disable-notifications")
        chrome_options.add_argument("--lang=en-US,en;q=0.9")

        user_agent = random.choice(settings.USER_AGENTS)
        chrome_options.add_argument(f"--user-agent={user_agent}")

        width = random.randint(*settings.WINDOW_WIDTH_RANGE)
        height = random.randint(*settings.WINDOW_HEIGHT_RANGE)
        chrome_options.add_argument(f"--window-size={width},{height}")

        try:
            self.driver = uc.Chrome(
                options=chrome_options,
                version_main=chrome_major,
                use_subprocess=True
            )

            self.driver.set_page_load_timeout(settings.PAGE_LOAD_TIMEOUT)
            self.driver.implicitly_wait(settings.IMPLICIT_WAIT)
            self.wait = WebDriverWait(self.driver, settings.IMPLICIT_WAIT)

            logger.info("WebDriver initialized successfully")
            return self.driver

        except Exception as e:
            logger.error(f"Failed to initialize WebDriver: {e}")
            raise

    def get(self, url: str) -> bool:
        if not self.driver:
            raise RuntimeError("WebDriver not initialized")

        try:
            self.driver.get(url)
            self._random_delay("page")
            return True
        except TimeoutException:
            logger.warning(f"Timeout loading: {url}")
            return False
        except WebDriverException as e:
            logger.error(f"Error loading {url}: {e}")
            return False

    def scroll_page(self, num_scrolls: int = 3):
        if not self.driver:
            return

        for _ in range(num_scrolls):
            scroll_amount = random.randint(300, 800)
            self.driver.execute_script(
                f"window.scrollBy(0, {scroll_amount});"
            )
            time.sleep(random.uniform(
                settings.MIN_SCROLL_DELAY,
                settings.MAX_SCROLL_DELAY
            ))

    def wait_for_element(self, by: By, value: str, timeout: int = 10) -> bool:
        if not self.driver:
            return False
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return True
        except TimeoutException:
            return False

    def get_page_source(self) -> str:
        return self.driver.page_source if self.driver else ""

    def get_current_url(self) -> str:
        return self.driver.current_url if self.driver else ""

    def _random_delay(self, delay_type: str = "page"):
        if delay_type == "search":
            delay = random.uniform(
                settings.MIN_DELAY_BETWEEN_SEARCHES,
                settings.MAX_DELAY_BETWEEN_SEARCHES
            )
        elif delay_type == "scroll":
            delay = random.uniform(
                settings.MIN_SCROLL_DELAY,
                settings.MAX_SCROLL_DELAY
            )
        else:
            delay = random.uniform(
                settings.MIN_PAGE_DELAY,
                settings.MAX_PAGE_DELAY
            )
        time.sleep(delay)

    def close(self):
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            finally:
                self.driver = None
                self.wait = None

    def __enter__(self):
        self.initialize()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
