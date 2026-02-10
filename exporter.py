"""
Exporter Module
Exports enriched data to CSV/XLSX files
"""

import pandas as pd
import os
import logging
from datetime import datetime
from typing import List, Dict
from config import settings

logger = logging.getLogger(__name__)


class Exporter:
    """Exports enriched lead data to output files"""
    
    def __init__(self):
        self.output_format = settings.OUTPUT_FORMAT
        self.output_dir = settings.OUTPUT_DIR
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
    
    def export(self, data: List[Dict], input_filename: str = '') -> str:
        """
        Export enriched data to file
        
        Args:
            data: List of enriched record dictionaries
            input_filename: Original input filename (for naming)
            
        Returns:
            Path to exported file
        """
        if not data:
            logger.warning("No data to export")
            return ''
        
        # Create DataFrame
        df = pd.DataFrame(data)
        
        # Reorder columns for better readability
        df = self._reorder_columns(df)
        
        # Generate output filename
        output_path = self._generate_output_path(input_filename)
        
        # Export based on format
        if self.output_format.lower() == 'xlsx':
            self._export_xlsx(df, output_path)
        else:
            self._export_csv(df, output_path)
        
        logger.info(f"Exported {len(data)} records to: {output_path}")
        return output_path
    
    def _reorder_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Reorder columns for optimal readability
        
        Args:
            df: Input DataFrame
            
        Returns:
            DataFrame with reordered columns
        """
        # Define preferred column order
        priority_columns = [
            'row_id',
            'name',
            'company',
            'position',
            'email',
            'phone',
            'linkedin_url',
        ]
        
        if settings.INCLUDE_CONFIDENCE_SCORES:
            priority_columns.append('confidence_score')
        
        if settings.INCLUDE_SOURCE_URLS:
            priority_columns.append('source_urls')
        
        # Get existing columns in priority order
        ordered_columns = [col for col in priority_columns if col in df.columns]
        
        # Add any remaining columns
        remaining_columns = [col for col in df.columns if col not in ordered_columns]
        
        final_columns = ordered_columns + remaining_columns
        
        return df[final_columns]
    
    def _generate_output_path(self, input_filename: str) -> str:
        """
        Generate output file path with timestamp
        
        Args:
            input_filename: Original input filename
            
        Returns:
            Full output file path
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if input_filename:
            base_name = os.path.splitext(os.path.basename(input_filename))[0]
            filename = f"{base_name}_enriched_{timestamp}.{self.output_format}"
        else:
            filename = f"enriched_leads_{timestamp}.{self.output_format}"
        
        return os.path.join(self.output_dir, filename)
    
    def _export_csv(self, df: pd.DataFrame, output_path: str):
        """
        Export to CSV file
        
        Args:
            df: DataFrame to export
            output_path: Output file path
        """
        try:
            df.to_csv(output_path, index=False, encoding='utf-8')
            logger.debug(f"CSV export successful: {output_path}")
        except Exception as e:
            logger.error(f"Error exporting CSV: {str(e)}")
            raise
    
    def _export_xlsx(self, df: pd.DataFrame, output_path: str):
        """
        Export to Excel file with formatting
        
        Args:
            df: DataFrame to export
            output_path: Output file path
        """
        try:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='Enriched Leads')
                
                # Get worksheet for formatting
                worksheet = writer.sheets['Enriched Leads']
                
                # Auto-adjust column widths
                for idx, col in enumerate(df.columns):
                    max_length = max(
                        df[col].astype(str).apply(len).max(),
                        len(col)
                    )
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[chr(65 + idx)].width = adjusted_width
                
                # Freeze header row
                worksheet.freeze_panes = 'A2'
            
            logger.debug(f"Excel export successful: {output_path}")
            
        except Exception as e:
            logger.error(f"Error exporting Excel: {str(e)}")
            raise
    
    def export_summary_report(self, stats: Dict, output_path: str = None):
        """
        Export summary statistics report
        
        Args:
            stats: Dictionary with processing statistics
            output_path: Optional custom output path
        """
        if output_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = os.path.join(
                self.output_dir,
                f"enrichment_report_{timestamp}.txt"
            )
        
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write("=" * 60 + "\n")
                f.write("LEAD ENRICHMENT SUMMARY REPORT\n")
                f.write("=" * 60 + "\n\n")
                
                f.write(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                f.write("Processing Statistics:\n")
                f.write("-" * 40 + "\n")
                f.write(f"Total Records Processed: {stats.get('total_records', 0)}\n")
                f.write(f"Successful Enrichments: {stats.get('successful', 0)}\n")
                f.write(f"Failed Enrichments: {stats.get('failed', 0)}\n")
                f.write(f"Success Rate: {stats.get('success_rate', 0):.1f}%\n\n")
                
                f.write("Data Found:\n")
                f.write("-" * 40 + "\n")
                f.write(f"Emails Found: {stats.get('emails_found', 0)}\n")
                f.write(f"Phones Found: {stats.get('phones_found', 0)}\n")
                f.write(f"LinkedIn Profiles Found: {stats.get('linkedin_found', 0)}\n\n")
                
                f.write("Quality Metrics:\n")
                f.write("-" * 40 + "\n")
                f.write(f"Average Confidence Score: {stats.get('avg_confidence', 0):.1f}\n")
                f.write(f"High Confidence (80+): {stats.get('high_confidence', 0)}\n")
                f.write(f"Medium Confidence (50-79): {stats.get('medium_confidence', 0)}\n")
                f.write(f"Low Confidence (<50): {stats.get('low_confidence', 0)}\n\n")
                
                f.write("=" * 60 + "\n")
            
            logger.info(f"Summary report saved to: {output_path}")
            
        except Exception as e:
            logger.error(f"Error creating summary report: {str(e)}")
