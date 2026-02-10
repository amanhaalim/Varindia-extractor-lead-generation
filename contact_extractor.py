"""
Contact Extractor Module
Extracts email addresses and phone numbers from web pages
"""

import re
import logging
from typing import List, Set, Optional, Dict
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class ContactExtractor:
    """Extracts contact information from HTML content"""
    
    # Comprehensive email regex
    EMAIL_PATTERN = re.compile(
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    )
    
    # International phone number patterns
    PHONE_PATTERNS = [
        # US/Canada: (123) 456-7890, 123-456-7890, 123.456.7890
        re.compile(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'),
        # International: +1-234-567-8900, +44 20 1234 5678
        re.compile(r'\+\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}'),
        # Generic: 1234567890 (10+ digits)
        re.compile(r'\b\d{10,15}\b'),
    ]
    
    # Common non-email patterns to exclude
    EXCLUDE_EMAIL_PATTERNS = [
        r'\.png$', r'\.jpg$', r'\.jpeg$', r'\.gif$', r'\.svg$',
        r'\.css$', r'\.js$', r'example\.com', r'test\.com',
        r'sample\.com', r'placeholder', r'@domain\.com'
    ]
    
    # Common phone number false positives
    EXCLUDE_PHONE_PATTERNS = [
        r'^\d{5}$',  # ZIP codes
        r'^\d{4}$',  # Years
        r'1234567890',  # Example numbers
    ]
    
    def __init__(self):
        self.found_emails = set()
        self.found_phones = set()
    
    def extract_from_page(self, page_source: str, page_url: str) -> Dict[str, Set[str]]:
        """
        Extract all contact information from page
        
        Args:
            page_source: HTML source of the page
            page_url: URL of the page
            
        Returns:
            Dictionary with 'emails' and 'phones' sets
        """
        emails = self.extract_emails(page_source, page_url)
        phones = self.extract_phones(page_source)
        
        return {
            'emails': emails,
            'phones': phones
        }
    
    def extract_emails(self, text: str, page_url: str = '') -> Set[str]:
        """
        Extract and validate email addresses
        
        Args:
            text: Text content to search
            page_url: URL of the source page (for domain matching)
            
        Returns:
            Set of valid email addresses
        """
        if not text:
            return set()
        
        # Find all email matches
        matches = self.EMAIL_PATTERN.findall(text)
        
        valid_emails = set()
        
        for email in matches:
            email = email.lower().strip()
            
            # Skip if matches exclusion patterns
            if any(re.search(pattern, email) for pattern in self.EXCLUDE_EMAIL_PATTERNS):
                continue
            
            # Skip common fake emails
            if self._is_fake_email(email):
                continue
            
            # Add to valid set
            valid_emails.add(email)
            logger.debug(f"Found email: {email}")
        
        return valid_emails
    
    def extract_phones(self, text: str) -> Set[str]:
        """
        Extract and normalize phone numbers
        
        Args:
            text: Text content to search
            
        Returns:
            Set of normalized phone numbers
        """
        if not text:
            return set()
        
        valid_phones = set()
        
        for pattern in self.PHONE_PATTERNS:
            matches = pattern.findall(text)
            
            for phone in matches:
                phone = self._normalize_phone(phone)
                
                # Skip if matches exclusion patterns
                if any(re.search(pattern, phone) for pattern in self.EXCLUDE_PHONE_PATTERNS):
                    continue
                
                # Skip if too short or too long
                digits = re.sub(r'\D', '', phone)
                if len(digits) < 10 or len(digits) > 15:
                    continue
                
                valid_phones.add(phone)
                logger.debug(f"Found phone: {phone}")
        
        return valid_phones
    
    def _is_fake_email(self, email: str) -> bool:
        """
        Check if email appears to be fake or placeholder
        
        Args:
            email: Email address to check
            
        Returns:
            True if email appears fake
        """
        fake_keywords = [
            'example', 'test', 'sample', 'placeholder',
            'noreply', 'no-reply', 'donotreply',
            'support@', 'info@', 'hello@', 'contact@',
            'admin@', 'webmaster@', 'postmaster@'
        ]
        
        email_lower = email.lower()
        
        # Check for fake keywords
        if any(keyword in email_lower for keyword in fake_keywords):
            return True
        
        # Check for obviously fake TLDs
        fake_tlds = ['.example', '.test', '.invalid', '.localhost']
        if any(email_lower.endswith(tld) for tld in fake_tlds):
            return True
        
        return False
    
    def _normalize_phone(self, phone: str) -> str:
        """
        Normalize phone number format
        
        Args:
            phone: Raw phone number
            
        Returns:
            Normalized phone number
        """
        # Remove extra spaces and standardize separators
        phone = re.sub(r'\s+', ' ', phone.strip())
        phone = re.sub(r'[().]', '-', phone)
        phone = re.sub(r'-+', '-', phone)
        
        return phone
    
    def filter_emails_by_domain(self, emails: Set[str], 
                                company_name: str = '') -> List[str]:
        """
        Filter emails to prioritize company domain matches
        
        Args:
            emails: Set of email addresses
            company_name: Company name for domain matching
            
        Returns:
            Sorted list of emails (company emails first)
        """
        if not emails:
            return []
        
        company_emails = []
        other_emails = []
        
        # Simplify company name for matching
        if company_name:
            company_slug = re.sub(r'[^a-z0-9]', '', company_name.lower())
        else:
            company_slug = ''
        
        for email in emails:
            domain = email.split('@')[1] if '@' in email else ''
            domain_slug = re.sub(r'[^a-z0-9]', '', domain.split('.')[0])
            
            # Check if domain matches company name
            if company_slug and company_slug in domain_slug:
                company_emails.append(email)
            else:
                other_emails.append(email)
        
        return company_emails + other_emails
    
    def get_best_email(self, emails: Set[str], fields: Dict[str, str]) -> Optional[str]:
        """
        Select the most likely correct email from candidates
        
        Args:
            emails: Set of email candidates
            fields: Available fields for matching
            
        Returns:
            Best email match or None
        """
        if not emails:
            return None
        
        # Filter by company domain if available
        company = fields.get('company', '')
        filtered = self.filter_emails_by_domain(emails, company)
        
        if filtered:
            return filtered[0]
        
        # If no company match, return first non-generic email
        sorted_emails = sorted(emails)
        for email in sorted_emails:
            if not self._is_generic_email(email):
                return email
        
        # Fallback to first email
        return sorted_emails[0] if sorted_emails else None
    
    def get_best_phone(self, phones: Set[str]) -> Optional[str]:
        """
        Select the most likely correct phone from candidates
        
        Args:
            phones: Set of phone candidates
            
        Returns:
            Best phone match or None
        """
        if not phones:
            return None
        
        # Prefer numbers with country codes
        with_country_code = [p for p in phones if p.startswith('+')]
        if with_country_code:
            return with_country_code[0]
        
        # Prefer US/Canada format
        us_format = [p for p in phones if re.match(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', p)]
        if us_format:
            return us_format[0]
        
        # Return first available
        return sorted(phones)[0]
    
    def _is_generic_email(self, email: str) -> bool:
        """
        Check if email is generic (info@, support@, etc.)
        
        Args:
            email: Email to check
            
        Returns:
            True if generic
        """
        generic_prefixes = [
            'info@', 'support@', 'contact@', 'hello@',
            'admin@', 'sales@', 'help@', 'service@'
        ]
        
        return any(email.lower().startswith(prefix) for prefix in generic_prefixes)
