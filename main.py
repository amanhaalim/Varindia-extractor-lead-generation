"""
Main Orchestration Module
Coordinates the lead enrichment pipeline
"""

import logging
import sys
import os
from typing import Dict, List
from tqdm import tqdm

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.input_loader import InputLoader
from src.query_builder import QueryBuilder
from src.selenium_driver import SeleniumDriver
from src.search_engine import SearchEngine
from src.linkedin_finder import LinkedInFinder
from src.contact_extractor import ContactExtractor
from src.validator import Validator
from src.exporter import Exporter
from config import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

if settings.LOG_TO_FILE:
    os.makedirs(settings.LOG_DIR, exist_ok=True)
    log_file = os.path.join(settings.LOG_DIR, 'enrichment.log')
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(
        logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    )
    logging.getLogger().addHandler(file_handler)

logger = logging.getLogger(__name__)


class LeadEnricher:
    """Main orchestrator for lead enrichment pipeline"""
    
    def __init__(self):
        self.loader = InputLoader()
        self.query_builder = QueryBuilder()
        self.validator = Validator()
        self.exporter = Exporter()
        self.driver = None
        self.search_engine = None
        self.linkedin_finder = LinkedInFinder()
        self.contact_extractor = ContactExtractor()
        
        self.stats = {
            'total_records': 0,
            'successful': 0,
            'failed': 0,
            'emails_found': 0,
            'phones_found': 0,
            'linkedin_found': 0,
            'confidence_scores': []
        }
    
    def enrich_from_file(self, input_file_path: str) -> str:
        """
        Main entry point: enrich leads from input file
        
        Args:
            input_file_path: Path to input CSV/XLSX file
            
        Returns:
            Path to output file
        """
        logger.info("=" * 60)
        logger.info("STARTING LEAD ENRICHMENT PIPELINE")
        logger.info("=" * 60)
        
        try:
            # Load input data
            logger.info(f"Loading input file: {input_file_path}")
            self.loader.load(input_file_path)
            records = self.loader.get_records()
            self.stats['total_records'] = len(records)
            
            logger.info(f"Loaded {len(records)} records for processing")
            
            # Initialize Selenium driver
            logger.info("Initializing browser automation...")
            self.driver = SeleniumDriver()
            self.driver.initialize()
            self.search_engine = SearchEngine(self.driver)
            
            # Process each record
            enriched_records = []
            
            logger.info("Processing records...")
            for record in tqdm(records, desc="Enriching leads", unit="lead"):
                enriched = self._process_record(record)
                enriched_records.append(enriched)
            
            # Calculate statistics
            self._calculate_stats(enriched_records)
            
            # Export results
            output_path = self.exporter.export(enriched_records, input_file_path)
            
            # Export summary report
            self.exporter.export_summary_report(self.stats)
            
            # Print summary
            self._print_summary()
            
            logger.info("=" * 60)
            logger.info("ENRICHMENT COMPLETED SUCCESSFULLY")
            logger.info("=" * 60)
            
            return output_path
            
        except Exception as e:
            logger.error(f"Enrichment failed: {str(e)}", exc_info=True)
            raise
        
        finally:
            # Cleanup
            if self.driver:
                self.driver.close()
    
    def _process_record(self, record: Dict) -> Dict:
        """
        Process a single record
        
        Args:
            record: Input record dictionary
            
        Returns:
            Enriched record dictionary
        """
        row_id = record.get('row_id', 'Unknown')
        logger.info(f"\nProcessing Row {row_id}...")
        
        # Get available fields
        fields = self.loader.get_available_fields(record)
        
        if not fields:
            logger.warning(f"Row {row_id}: No valid fields found, skipping")
            return self._create_empty_result(record)
        
        logger.debug(f"Available fields: {fields}")
        
        # Build search queries
        queries = self.query_builder.build_queries(fields)
        
        if not queries:
            logger.warning(f"Row {row_id}: Could not generate queries")
            return self._create_empty_result(record)
        
        # Initialize result tracking
        all_emails = set()
        all_phones = set()
        linkedin_url = None
        source_urls = []
        
        # Execute searches and extract data
        for query in queries[:2]:  # Limit to first 2 queries for efficiency
            logger.debug(f"Executing query: {query}")
            
            # Search
            results = self.search_engine.search(query)
            
            if not results:
                continue
            
            # Filter and prioritize results
            filtered_results = self.search_engine.filter_relevant_urls(results, fields)
            
            # Find LinkedIn profile first
            if not linkedin_url:
                linkedin_url = self.linkedin_finder.find_linkedin_url(filtered_results, fields)
            
            # Visit top pages to extract contacts
            for result in filtered_results[:settings.MAX_PAGES_TO_VISIT]:
                url = result['url']
                
                # Rate limiting check
                if not self.search_engine.can_access_domain(url):
                    logger.debug(f"Skipping {url} due to rate limit")
                    continue
                
                # Visit page
                if self.driver.get(url):
                    self.search_engine.record_domain_access(url)
                    source_urls.append(url)
                    
                    # Scroll to load dynamic content
                    self.driver.scroll_page(num_scrolls=2)
                    
                    # Extract contacts
                    page_source = self.driver.get_page_source()
                    contacts = self.contact_extractor.extract_from_page(page_source, url)
                    
                    all_emails.update(contacts['emails'])
                    all_phones.update(contacts['phones'])
                    
                    # Try to find LinkedIn if not found yet
                    if not linkedin_url:
                        linkedin_url = self.linkedin_finder.extract_linkedin_from_page(
                            page_source, fields
                        )
        
        # Select best candidates
        best_email = self.contact_extractor.get_best_email(all_emails, fields)
        best_phone = self.contact_extractor.get_best_phone(all_phones)
        
        # Build result
        extracted_data = {
            'email': best_email or '',
            'phone': best_phone or '',
            'linkedin_url': linkedin_url or ''
        }
        
        # Calculate confidence
        confidence = self.validator.calculate_confidence(extracted_data, fields)
        
        # Update statistics
        if best_email:
            self.stats['emails_found'] += 1
        if best_phone:
            self.stats['phones_found'] += 1
        if linkedin_url:
            self.stats['linkedin_found'] += 1
        
        if any(extracted_data.values()):
            self.stats['successful'] += 1
        else:
            self.stats['failed'] += 1
        
        self.stats['confidence_scores'].append(confidence)
        
        # Log result
        logger.info(
            f"Row {row_id} completed - "
            f"Email: {'✓' if best_email else '✗'} | "
            f"Phone: {'✓' if best_phone else '✗'} | "
            f"LinkedIn: {'✓' if linkedin_url else '✗'} | "
            f"Confidence: {confidence}"
        )
        
        # Create enriched record
        enriched = {
            **record,
            'email': best_email or 'Not Found',
            'phone': best_phone or 'Not Found',
            'linkedin_url': linkedin_url or 'Not Found',
            'confidence_score': confidence,
            'source_urls': ', '.join(source_urls[:5]) if source_urls else 'None'
        }
        
        return enriched
    
    def _create_empty_result(self, record: Dict) -> Dict:
        """Create empty result for failed records"""
        self.stats['failed'] += 1
        
        return {
            **record,
            'email': 'Not Found',
            'phone': 'Not Found',
            'linkedin_url': 'Not Found',
            'confidence_score': 0,
            'source_urls': 'None'
        }
    
    def _calculate_stats(self, records: List[Dict]):
        """Calculate final statistics"""
        if self.stats['total_records'] > 0:
            self.stats['success_rate'] = \
                (self.stats['successful'] / self.stats['total_records']) * 100
        else:
            self.stats['success_rate'] = 0
        
        if self.stats['confidence_scores']:
            self.stats['avg_confidence'] = \
                sum(self.stats['confidence_scores']) / len(self.stats['confidence_scores'])
            
            self.stats['high_confidence'] = \
                sum(1 for s in self.stats['confidence_scores'] if s >= 80)
            self.stats['medium_confidence'] = \
                sum(1 for s in self.stats['confidence_scores'] if 50 <= s < 80)
            self.stats['low_confidence'] = \
                sum(1 for s in self.stats['confidence_scores'] if s < 50)
        else:
            self.stats['avg_confidence'] = 0
            self.stats['high_confidence'] = 0
            self.stats['medium_confidence'] = 0
            self.stats['low_confidence'] = 0
    
    def _print_summary(self):
        """Print processing summary"""
        print("\n" + "=" * 60)
        print("ENRICHMENT SUMMARY")
        print("=" * 60)
        print(f"Total Records: {self.stats['total_records']}")
        print(f"Successful: {self.stats['successful']} ({self.stats['success_rate']:.1f}%)")
        print(f"Failed: {self.stats['failed']}")
        print(f"\nData Found:")
        print(f"  - Emails: {self.stats['emails_found']}")
        print(f"  - Phones: {self.stats['phones_found']}")
        print(f"  - LinkedIn: {self.stats['linkedin_found']}")
        print(f"\nAverage Confidence: {self.stats['avg_confidence']:.1f}")
        print("=" * 60 + "\n")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Lead Enrichment System - Selenium-based web scraping'
    )
    parser.add_argument(
        'input_file',
        help='Path to input CSV or XLSX file'
    )
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input_file):
        print(f"Error: Input file not found: {args.input_file}")
        sys.exit(1)
    
    enricher = LeadEnricher()
    
    try:
        output_file = enricher.enrich_from_file(args.input_file)
        print(f"\n✓ Results saved to: {output_file}")
    except KeyboardInterrupt:
        print("\n\nProcess interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    main()
