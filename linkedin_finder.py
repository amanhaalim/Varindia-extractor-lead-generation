"""
LinkedIn Finder Module
Discovers and validates LinkedIn profile URLs
"""

import re
import logging
from typing import Optional, Dict
from urllib.parse import urlparse, urljoin
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


class LinkedInFinder:
    """Discovers and validates LinkedIn profiles"""
    
    LINKEDIN_PATTERN = re.compile(
        r'https?://(?:www\.)?linkedin\.com/in/[\w\-]+/?',
        re.IGNORECASE
    )
    
    def __init__(self):
        self.found_profiles = set()
    
    def find_linkedin_url(self, search_results: list, fields: Dict[str, str]) -> Optional[str]:
        """
        Find and validate LinkedIn profile URL from search results
        
        Args:
            search_results: List of search result dictionaries
            fields: Available fields for validation
            
        Returns:
            LinkedIn profile URL if found and validated, None otherwise
        """
        logger.debug("Searching for LinkedIn profile...")
        
        for result in search_results:
            url = result.get('url', '')
            title = result.get('title', '')
            
            # Check if URL is LinkedIn profile
            if self._is_linkedin_profile(url):
                if self._validate_profile(url, title, fields):
                    logger.info(f"Found LinkedIn profile: {url}")
                    return url
        
        logger.debug("No valid LinkedIn profile found")
        return None
    
    def extract_linkedin_from_page(self, page_source: str, 
                                   fields: Dict[str, str]) -> Optional[str]:
        """
        Extract LinkedIn profile URL from page HTML
        
        Args:
            page_source: HTML source of the page
            fields: Available fields for validation
            
        Returns:
            LinkedIn profile URL if found, None otherwise
        """
        matches = self.LINKEDIN_PATTERN.findall(page_source)
        
        if not matches:
            return None
        
        # Deduplicate and validate
        for url in set(matches):
            if self._validate_profile(url, '', fields):
                logger.debug(f"Extracted LinkedIn URL from page: {url}")
                return url
        
        return None
    
    def _is_linkedin_profile(self, url: str) -> bool:
        """
        Check if URL is a LinkedIn profile
        
        Args:
            url: URL to check
            
        Returns:
            True if LinkedIn profile URL
        """
        if not url:
            return False
        
        parsed = urlparse(url.lower())
        
        return (
            'linkedin.com' in parsed.netloc and
            '/in/' in parsed.path
        )
    
    def _validate_profile(self, url: str, title: str, 
                         fields: Dict[str, str]) -> bool:
        """
        Validate LinkedIn profile relevance
        
        Args:
            url: LinkedIn profile URL
            title: Page title
            fields: Available fields for matching
            
        Returns:
            True if profile appears relevant
        """
        if not url or url in self.found_profiles:
            return False
        
        # Basic validation - must be profile URL
        if not self._is_linkedin_profile(url):
            return False
        
        # If we have name, check for similarity
        if 'name' in fields:
            name = fields['name'].lower()
            
            # Check in URL
            profile_slug = self._extract_profile_slug(url)
            if profile_slug:
                # Simple name matching
                name_parts = name.split()
                matches = sum(1 for part in name_parts if part.lower() in profile_slug)
                
                if matches >= len(name_parts) * 0.5:  # At least 50% match
                    self.found_profiles.add(url)
                    return True
            
            # Check in title
            if title and self._fuzzy_match(name, title, threshold=0.5):
                self.found_profiles.add(url)
                return True
        
        # If we have company, check title
        if 'company' in fields and title:
            company = fields['company'].lower()
            if company in title.lower():
                self.found_profiles.add(url)
                return True
        
        # If no specific fields, accept LinkedIn profiles with caution
        if not fields.get('name') and not fields.get('company'):
            self.found_profiles.add(url)
            return True
        
        return False
    
    def _extract_profile_slug(self, url: str) -> Optional[str]:
        """
        Extract profile slug from LinkedIn URL
        
        Args:
            url: LinkedIn profile URL
            
        Returns:
            Profile slug or None
        """
        try:
            parsed = urlparse(url)
            path_parts = parsed.path.strip('/').split('/')
            
            if 'in' in path_parts:
                idx = path_parts.index('in')
                if idx + 1 < len(path_parts):
                    return path_parts[idx + 1].lower()
            
        except Exception as e:
            logger.debug(f"Error extracting profile slug: {str(e)}")
        
        return None
    
    def _fuzzy_match(self, str1: str, str2: str, threshold: float = 0.7) -> bool:
        """
        Perform fuzzy string matching
        
        Args:
            str1: First string
            str2: Second string
            threshold: Similarity threshold (0-1)
            
        Returns:
            True if strings match above threshold
        """
        ratio = SequenceMatcher(None, str1.lower(), str2.lower()).ratio()
        return ratio >= threshold
    
    def get_profile_quality_score(self, url: str, fields: Dict[str, str]) -> int:
        """
        Calculate quality score for LinkedIn profile
        
        Args:
            url: LinkedIn profile URL
            fields: Available fields
            
        Returns:
            Quality score (0-100)
        """
        if not self._is_linkedin_profile(url):
            return 0
        
        score = 40  # Base score for valid LinkedIn profile
        
        # Bonus for name match in URL
        if 'name' in fields:
            profile_slug = self._extract_profile_slug(url)
            if profile_slug:
                name_parts = fields['name'].lower().split()
                matches = sum(1 for part in name_parts if part in profile_slug)
                score += min(matches * 15, 30)
        
        # Bonus for not being a company page
        if '/company/' not in url.lower():
            score += 10
        
        return min(score, 100)
