"""
Query Builder Module
Constructs adaptive search queries based on available fields
"""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


class QueryBuilder:
    """Builds optimized search queries based on available lead information"""
    
    def __init__(self):
        self.search_terms = {
            'linkedin': ['linkedin', 'linkedin.com/in'],
            'email': ['email', 'contact email', 'e-mail'],
            'phone': ['phone', 'contact', 'telephone', 'mobile'],
            'contact_page': ['contact', 'about', 'team', 'leadership']
        }
    
    def build_queries(self, fields: Dict[str, str]) -> List[str]:
        """
        Build multiple search queries from available fields
        
        Args:
            fields: Dictionary with available fields (name, company, position)
            
        Returns:
            List of optimized search query strings
        """
        if not fields:
            logger.warning("No fields provided for query building")
            return []
        
        queries = []
        
        # Strategy 1: LinkedIn-focused query
        linkedin_query = self._build_linkedin_query(fields)
        if linkedin_query:
            queries.append(linkedin_query)
        
        # Strategy 2: Contact information query
        contact_query = self._build_contact_query(fields)
        if contact_query:
            queries.append(contact_query)
        
        # Strategy 3: Company website query (if company available)
        if 'company' in fields:
            website_query = self._build_website_query(fields)
            if website_query:
                queries.append(website_query)
        
        logger.debug(f"Generated {len(queries)} queries: {queries}")
        return queries
    
    def _build_linkedin_query(self, fields: Dict[str, str]) -> str:
        """Build LinkedIn-focused search query"""
        parts = []
        
        if 'name' in fields:
            parts.append(f'"{fields["name"]}"')
        
        if 'position' in fields:
            parts.append(fields['position'])
        
        if 'company' in fields:
            parts.append(f'"{fields["company"]}"')
        
        parts.append('linkedin')
        
        return ' '.join(parts)
    
    def _build_contact_query(self, fields: Dict[str, str]) -> str:
        """Build contact information search query"""
        parts = []
        
        if 'name' in fields:
            parts.append(f'"{fields["name"]}"')
        
        if 'company' in fields:
            parts.append(f'"{fields["company"]}"')
        
        if 'position' in fields:
            parts.append(fields['position'])
        
        parts.extend(['email', 'phone', 'contact'])
        
        return ' '.join(parts)
    
    def _build_website_query(self, fields: Dict[str, str]) -> str:
        """Build company website/team page query"""
        parts = []
        
        company = fields.get('company', '')
        if company:
            parts.append(f'"{company}"')
        
        if 'position' in fields:
            parts.append(fields['position'])
        
        parts.extend(['about', 'team', 'leadership'])
        
        return ' '.join(parts)
    
    def build_linkedin_profile_query(self, fields: Dict[str, str]) -> str:
        """
        Build specific query to find LinkedIn profile
        
        Args:
            fields: Available fields
            
        Returns:
            LinkedIn-optimized search query
        """
        parts = ['site:linkedin.com/in']
        
        if 'name' in fields:
            parts.append(f'"{fields["name"]}"')
        
        if 'company' in fields:
            parts.append(f'"{fields["company"]}"')
        
        return ' '.join(parts)
    
    def build_email_query(self, fields: Dict[str, str]) -> str:
        """
        Build specific query to find email address
        
        Args:
            fields: Available fields
            
        Returns:
            Email-optimized search query
        """
        parts = []
        
        if 'name' in fields:
            parts.append(f'"{fields["name"]}"')
        
        if 'company' in fields:
            parts.append(f'"{fields["company"]}"')
        
        parts.append('email contact')
        
        return ' '.join(parts)
