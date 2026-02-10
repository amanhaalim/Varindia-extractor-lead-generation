"""
Validator Module
Validates extracted data and calculates confidence scores
"""

import re
import logging
from typing import Dict, Optional
from difflib import SequenceMatcher
from urllib.parse import urlparse
from config import settings

logger = logging.getLogger(__name__)


class Validator:
    """Validates and scores extracted contact information"""
    
    def __init__(self):
        pass
    
    def calculate_confidence(self, extracted_data: Dict, 
                            original_fields: Dict[str, str]) -> int:
        """
        Calculate overall confidence score for extracted data
        
        Args:
            extracted_data: Dictionary with extracted email, phone, linkedin_url
            original_fields: Original input fields (name, company, position)
            
        Returns:
            Confidence score (0-100)
        """
        score = 0
        
        # Base score for having data
        if extracted_data.get('email'):
            score += 20
        if extracted_data.get('phone'):
            score += 15
        if extracted_data.get('linkedin_url'):
            score += 25
        
        # Name matching score
        name_score = self._calculate_name_match_score(
            extracted_data.get('linkedin_url', ''),
            original_fields.get('name', '')
        )
        score += name_score * (settings.NAME_MATCH_WEIGHT / 100)
        
        # Company matching score
        company_score = self._calculate_company_match_score(
            extracted_data.get('email', ''),
            extracted_data.get('linkedin_url', ''),
            original_fields.get('company', '')
        )
        score += company_score * (settings.COMPANY_MATCH_WEIGHT / 100)
        
        # Email domain validation
        if extracted_data.get('email'):
            email_score = self._validate_email_quality(
                extracted_data['email'],
                original_fields.get('company', '')
            )
            score += email_score * (settings.EMAIL_DOMAIN_MATCH_WEIGHT / 100)
        
        return min(int(score), 100)
    
    def _calculate_name_match_score(self, linkedin_url: str, name: str) -> int:
        """
        Calculate name matching score from LinkedIn URL
        
        Args:
            linkedin_url: LinkedIn profile URL
            name: Original name
            
        Returns:
            Score 0-100
        """
        if not linkedin_url or not name:
            return 0
        
        try:
            # Extract profile slug from URL
            parsed = urlparse(linkedin_url)
            path_parts = parsed.path.strip('/').split('/')
            
            if 'in' in path_parts:
                idx = path_parts.index('in')
                if idx + 1 < len(path_parts):
                    profile_slug = path_parts[idx + 1].lower()
                    
                    # Normalize name
                    name_normalized = re.sub(r'[^a-z0-9]', '', name.lower())
                    
                    # Check for exact match
                    if name_normalized == profile_slug:
                        return 100
                    
                    # Check for partial match
                    name_parts = name.lower().split()
                    matches = sum(1 for part in name_parts if part in profile_slug)
                    
                    if matches == len(name_parts):
                        return 90
                    elif matches >= len(name_parts) * 0.7:
                        return 70
                    elif matches > 0:
                        return 40
        
        except Exception as e:
            logger.debug(f"Error calculating name match: {str(e)}")
        
        return 0
    
    def _calculate_company_match_score(self, email: str, 
                                       linkedin_url: str, 
                                       company: str) -> int:
        """
        Calculate company matching score
        
        Args:
            email: Email address
            linkedin_url: LinkedIn profile URL
            company: Original company name
            
        Returns:
            Score 0-100
        """
        if not company:
            return 50  # Neutral score if no company to match
        
        score = 0
        company_normalized = re.sub(r'[^a-z0-9]', '', company.lower())
        
        # Check email domain
        if email:
            domain = email.split('@')[1] if '@' in email else ''
            domain_normalized = re.sub(r'[^a-z0-9]', '', domain.split('.')[0])
            
            if company_normalized in domain_normalized or domain_normalized in company_normalized:
                score += 100
            elif self._fuzzy_match(company_normalized, domain_normalized, threshold=0.7):
                score += 70
        
        # Check LinkedIn URL (less reliable but helpful)
        if linkedin_url and score < 100:
            if company_normalized in linkedin_url.lower():
                score = max(score, 50)
        
        return min(score, 100)
    
    def _validate_email_quality(self, email: str, company: str = '') -> int:
        """
        Validate email address quality
        
        Args:
            email: Email address
            company: Company name for domain matching
            
        Returns:
            Quality score 0-100
        """
        if not email:
            return 0
        
        score = 50  # Base score for having an email
        
        # Check if personal email domain (lower quality)
        personal_domains = [
            'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com',
            'aol.com', 'icloud.com', 'mail.com', 'protonmail.com'
        ]
        
        domain = email.split('@')[1] if '@' in email else ''
        
        if domain.lower() in personal_domains:
            score -= 20
        else:
            score += 20  # Business email bonus
        
        # Check if generic prefix
        generic_prefixes = ['info', 'support', 'contact', 'hello', 'admin']
        prefix = email.split('@')[0].lower()
        
        if prefix in generic_prefixes:
            score -= 30
        else:
            score += 20  # Personal email bonus
        
        # Check company domain match
        if company:
            company_slug = re.sub(r'[^a-z0-9]', '', company.lower())
            domain_slug = re.sub(r'[^a-z0-9]', '', domain.split('.')[0])
            
            if company_slug in domain_slug or domain_slug in company_slug:
                score += 30
        
        return max(0, min(score, 100))
    
    def _fuzzy_match(self, str1: str, str2: str, threshold: float = 0.7) -> bool:
        """
        Perform fuzzy string matching
        
        Args:
            str1: First string
            str2: Second string
            threshold: Similarity threshold (0-1)
            
        Returns:
            True if match above threshold
        """
        if not str1 or not str2:
            return False
        
        ratio = SequenceMatcher(None, str1.lower(), str2.lower()).ratio()
        return ratio >= threshold
    
    def validate_email_format(self, email: str) -> bool:
        """
        Validate email format
        
        Args:
            email: Email address
            
        Returns:
            True if valid format
        """
        if not email:
            return False
        
        pattern = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$')
        return bool(pattern.match(email))
    
    def validate_phone_format(self, phone: str) -> bool:
        """
        Validate phone number format
        
        Args:
            phone: Phone number
            
        Returns:
            True if valid format
        """
        if not phone:
            return False
        
        # Extract digits only
        digits = re.sub(r'\D', '', phone)
        
        # Valid if 10-15 digits
        return 10 <= len(digits) <= 15
    
    def validate_linkedin_url(self, url: str) -> bool:
        """
        Validate LinkedIn URL format
        
        Args:
            url: LinkedIn URL
            
        Returns:
            True if valid LinkedIn profile URL
        """
        if not url:
            return False
        
        try:
            parsed = urlparse(url)
            return (
                'linkedin.com' in parsed.netloc.lower() and
                '/in/' in parsed.path
            )
        except Exception:
            return False
    
    def meets_minimum_confidence(self, confidence_score: int) -> bool:
        """
        Check if confidence score meets minimum threshold
        
        Args:
            confidence_score: Calculated confidence score
            
        Returns:
            True if meets minimum threshold
        """
        return confidence_score >= settings.MIN_CONFIDENCE_SCORE
