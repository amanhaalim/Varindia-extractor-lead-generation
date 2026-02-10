"""
Search Engine Module
Handles search execution on DuckDuckGo and Bing
"""

import logging
import time
import random
from typing import List, Dict
from urllib.parse import quote_plus
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from config import settings

logger = logging.getLogger(__name__)


class SearchEngine:
    """Executes searches and extracts result URLs"""
    
    def __init__(self, driver):
        """
        Initialize search engine
        
        Args:
            driver: SeleniumDriver instance
        """
        self.driver = driver
        self.engine = settings.SEARCH_ENGINE.lower()
        self.domain_request_count = {}
        self.last_domain_access = {}
    
    def search(self, query: str) -> List[Dict[str, str]]:
        """
        Execute search and extract results
        
        Args:
            query: Search query string
            
        Returns:
            List of result dictionaries with 'url' and 'title'
        """
        logger.info(f"Searching: {query}")
        
        if self.engine == 'duckduckgo':
            return self._search_duckduckgo(query)
        elif self.engine == 'bing':
            return self._search_bing(query)
        else:
            logger.error(f"Unsupported search engine: {self.engine}")
            return []
    
    def _search_duckduckgo(self, query: str) -> List[Dict[str, str]]:
        """
        Search using DuckDuckGo
        
        Args:
            query: Search query
            
        Returns:
            List of search results
        """
        encoded_query = quote_plus(query)
        search_url = f"https://duckduckgo.com/?q={encoded_query}"
        
        if not self.driver.get(search_url):
            return []
        
        # Wait for results to load
        time.sleep(random.uniform(2, 4))
        
        results = []
        
        try:
            # DuckDuckGo result selectors
            result_elements = self.driver.driver.find_elements(
                By.CSS_SELECTOR,
                'article[data-testid="result"], li[data-layout="organic"]'
            )
            
            for element in result_elements[:settings.MAX_RESULTS_PER_QUERY]:
                try:
                    # Extract link
                    link_element = element.find_element(By.CSS_SELECTOR, 'a[href]')
                    url = link_element.get_attribute('href')
                    
                    # Extract title
                    title_element = element.find_element(By.CSS_SELECTOR, 'h2, span[data-testid="result-title-a"]')
                    title = title_element.text.strip()
                    
                    if url and not url.startswith('javascript:'):
                        results.append({
                            'url': url,
                            'title': title or 'No title'
                        })
                        
                except NoSuchElementException:
                    continue
            
            logger.info(f"Found {len(results)} results on DuckDuckGo")
            
        except Exception as e:
            logger.error(f"Error parsing DuckDuckGo results: {str(e)}")
        
        return results
    
    def _search_bing(self, query: str) -> List[Dict[str, str]]:
        """
        Search using Bing
        
        Args:
            query: Search query
            
        Returns:
            List of search results
        """
        encoded_query = quote_plus(query)
        search_url = f"https://www.bing.com/search?q={encoded_query}"
        
        if not self.driver.get(search_url):
            return []
        
        # Wait for results
        time.sleep(random.uniform(2, 4))
        
        results = []
        
        try:
            # Bing result selectors
            result_elements = self.driver.driver.find_elements(
                By.CSS_SELECTOR,
                'li.b_algo'
            )
            
            for element in result_elements[:settings.MAX_RESULTS_PER_QUERY]:
                try:
                    # Extract link
                    link_element = element.find_element(By.CSS_SELECTOR, 'h2 a')
                    url = link_element.get_attribute('href')
                    title = link_element.text.strip()
                    
                    if url and not url.startswith('javascript:'):
                        results.append({
                            'url': url,
                            'title': title or 'No title'
                        })
                        
                except NoSuchElementException:
                    continue
            
            logger.info(f"Found {len(results)} results on Bing")
            
        except Exception as e:
            logger.error(f"Error parsing Bing results: {str(e)}")
        
        return results
    
    def filter_relevant_urls(self, results: List[Dict[str, str]], 
                            fields: Dict[str, str]) -> List[Dict[str, str]]:
        """
        Filter and prioritize search results based on relevance
        
        Args:
            results: Search result list
            fields: Available fields for matching
            
        Returns:
            Filtered and sorted results
        """
        if not results:
            return []
        
        scored_results = []
        
        for result in results:
            url = result['url'].lower()
            title = result.get('title', '').lower()
            score = 0
            
            # Prioritize LinkedIn profiles
            if 'linkedin.com/in/' in url:
                score += 100
            
            # Prioritize official domains
            if 'company' in fields:
                company_name = fields['company'].lower().replace(' ', '')
                if company_name in url or company_name in title:
                    score += 50
            
            # Check for contact-related pages
            contact_keywords = ['contact', 'about', 'team', 'leadership', 'people']
            for keyword in contact_keywords:
                if keyword in url or keyword in title:
                    score += 20
            
            # Avoid social media except LinkedIn
            avoid_domains = ['facebook.com', 'twitter.com', 'instagram.com', 'tiktok.com']
            if any(domain in url for domain in avoid_domains):
                score -= 30
            
            scored_results.append({
                **result,
                'relevance_score': score
            })
        
        # Sort by relevance
        scored_results.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        return scored_results[:settings.MAX_PAGES_TO_VISIT]
    
    def can_access_domain(self, url: str) -> bool:
        """
        Check if domain can be accessed based on rate limits
        
        Args:
            url: Target URL
            
        Returns:
            True if domain can be accessed
        """
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            
            # Check request count
            current_count = self.domain_request_count.get(domain, 0)
            if current_count >= settings.REQUESTS_PER_DOMAIN:
                # Check if cooldown period has passed
                last_access = self.last_domain_access.get(domain, 0)
                if time.time() - last_access < settings.DOMAIN_COOLDOWN:
                    logger.debug(f"Rate limit active for {domain}")
                    return False
                else:
                    # Reset counter
                    self.domain_request_count[domain] = 0
            
            return True
            
        except Exception as e:
            logger.debug(f"Error checking domain access: {str(e)}")
            return True
    
    def record_domain_access(self, url: str):
        """
        Record domain access for rate limiting
        
        Args:
            url: Accessed URL
        """
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            
            self.domain_request_count[domain] = \
                self.domain_request_count.get(domain, 0) + 1
            self.last_domain_access[domain] = time.time()
            
        except Exception as e:
            logger.debug(f"Error recording domain access: {str(e)}")
