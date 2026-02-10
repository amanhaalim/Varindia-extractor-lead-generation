"""
Selenium Driver Module
Manages WebDriver lifecycle with stealth and human-like behavior
"""

import random
import time
import logging
from typing import Optional
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
from config import settings

logger = logging.getLogger(__name__)


class SeleniumDriver:
    """Manages Selenium WebDriver with anti-detection features"""
    
    def __init__(self):
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None
    
    def initialize(self) -> webdriver.Chrome:
        """
        Initialize Chrome WebDriver with stealth configuration
        
        Returns:
            Configured WebDriver instance
        """
        logger.info("Initializing Selenium WebDriver...")
        
        chrome_options = Options()
        
        # Stealth configurations
        if settings.HEADLESS_MODE:
            chrome_options.add_argument('--headless=new')
        
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Random user agent
        user_agent = random.choice(settings.USER_AGENTS)
        chrome_options.add_argument(f'user-agent={user_agent}')
        
        # Random window size
        width = random.randint(*settings.WINDOW_WIDTH_RANGE)
        height = random.randint(*settings.WINDOW_HEIGHT_RANGE)
        chrome_options.add_argument(f'--window-size={width},{height}')
        
        # Additional stealth
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--lang=en-US,en;q=0.9')
        chrome_options.add_argument('--disable-notifications')
        
        try:
            import platform
            import os as os_module
            
            # Check for manual ChromeDriver path first
            manual_driver_path = os_module.environ.get('CHROMEDRIVER_PATH')
            
            if manual_driver_path and os_module.path.exists(manual_driver_path):
                logger.info(f"Using manual ChromeDriver path: {manual_driver_path}")
                service = Service(manual_driver_path)
            else:
                # Use webdriver-manager with better architecture handling
                try:
                    from webdriver_manager.core.os_manager import ChromeType
                    service = Service(ChromeDriverManager(chrome_type=ChromeType.CHROMIUM if platform.system() != 'Windows' else ChromeType.GOOGLE).install())
                except Exception as e:
                    logger.debug(f"ChromeType failed, using default: {e}")
                    service = Service(ChromeDriverManager().install())
            
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            
            # Override navigator.webdriver flag
            self.driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                'source': '''
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined
                    });
                '''
            })
            
            # Set timeouts
            self.driver.set_page_load_timeout(settings.PAGE_LOAD_TIMEOUT)
            self.driver.implicitly_wait(settings.IMPLICIT_WAIT)
            
            self.wait = WebDriverWait(self.driver, settings.IMPLICIT_WAIT)
            
            logger.info("WebDriver initialized successfully")
            return self.driver
            
        except Exception as e:
            logger.error(f"Failed to initialize WebDriver: {str(e)}")
            raise
    
    def get(self, url: str) -> bool:
        """
        Navigate to URL with error handling
        
        Args:
            url: Target URL
            
        Returns:
            True if successful, False otherwise
        """
        if not self.driver:
            raise RuntimeError("WebDriver not initialized. Call initialize() first.")
        
        try:
            logger.debug(f"Navigating to: {url}")
            self.driver.get(url)
            self._random_delay()
            return True
            
        except TimeoutException:
            logger.warning(f"Timeout loading: {url}")
            return False
        except WebDriverException as e:
            logger.error(f"Error loading {url}: {str(e)}")
            return False
    
    def scroll_page(self, num_scrolls: int = 3):
        """
        Simulate human-like scrolling behavior
        
        Args:
            num_scrolls: Number of scroll actions to perform
        """
        if not self.driver:
            return
        
        try:
            for i in range(num_scrolls):
                # Random scroll amount
                scroll_amount = random.randint(300, 800)
                self.driver.execute_script(f"window.scrollBy(0, {scroll_amount});")
                
                # Random delay between scrolls
                delay = random.uniform(
                    settings.MIN_SCROLL_DELAY,
                    settings.MAX_SCROLL_DELAY
                )
                time.sleep(delay)
                
        except Exception as e:
            logger.debug(f"Scroll error: {str(e)}")
    
    def wait_for_element(self, by: By, value: str, timeout: int = 10) -> bool:
        """
        Wait for element to be present
        
        Args:
            by: Selenium By locator type
            value: Locator value
            timeout: Maximum wait time in seconds
            
        Returns:
            True if element found, False otherwise
        """
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return True
        except TimeoutException:
            return False
    
    def get_page_source(self) -> str:
        """
        Get current page HTML source
        
        Returns:
            Page source HTML
        """
        if not self.driver:
            return ""
        
        return self.driver.page_source
    
    def get_current_url(self) -> str:
        """
        Get current page URL
        
        Returns:
            Current URL
        """
        if not self.driver:
            return ""
        
        return self.driver.current_url
    
    def _random_delay(self, delay_type: str = 'page'):
        """
        Add random human-like delay
        
        Args:
            delay_type: Type of delay ('page', 'search', 'scroll')
        """
        if delay_type == 'search':
            delay = random.uniform(
                settings.MIN_DELAY_BETWEEN_SEARCHES,
                settings.MAX_DELAY_BETWEEN_SEARCHES
            )
        elif delay_type == 'scroll':
            delay = random.uniform(
                settings.MIN_SCROLL_DELAY,
                settings.MAX_SCROLL_DELAY
            )
        else:  # page
            delay = random.uniform(
                settings.MIN_PAGE_DELAY,
                settings.MAX_PAGE_DELAY
            )
        
        time.sleep(delay)
    
    def close(self):
        """Gracefully close WebDriver"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("WebDriver closed successfully")
            except Exception as e:
                logger.error(f"Error closing WebDriver: {str(e)}")
            finally:
                self.driver = None
                self.wait = None
    
    def __enter__(self):
        """Context manager entry"""
        self.initialize()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()