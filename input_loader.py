"""
Input Loader Module
Handles loading and validation of CSV/XLSX input files
"""

import pandas as pd
import os
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class InputLoader:
    """Loads and validates input files containing lead data"""
    
    SUPPORTED_FORMATS = ['.csv', '.xlsx', '.xls']
    VALID_COLUMNS = ['name', 'company', 'position', 'role']
    
    def __init__(self):
        self.data = None
        self.file_path = None
    
    def load(self, file_path: str) -> pd.DataFrame:
        """
        Load input file and validate structure
        
        Args:
            file_path: Path to CSV or XLSX file
            
        Returns:
            DataFrame with validated input data
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is unsupported or invalid
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Input file not found: {file_path}")
        
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext not in self.SUPPORTED_FORMATS:
            raise ValueError(
                f"Unsupported file format: {file_ext}. "
                f"Supported formats: {', '.join(self.SUPPORTED_FORMATS)}"
            )
        
        logger.info(f"Loading input file: {file_path}")
        
        try:
            if file_ext == '.csv':
                self.data = pd.read_csv(file_path)
            else:
                self.data = pd.read_excel(file_path)
        except Exception as e:
            raise ValueError(f"Error reading file: {str(e)}")
        
        self.file_path = file_path
        self._validate_and_normalize()
        
        logger.info(f"Successfully loaded {len(self.data)} records")
        return self.data
    
    def _validate_and_normalize(self):
        """Validate and normalize column names"""
        if self.data is None or self.data.empty:
            raise ValueError("Input file is empty")
        
        # Normalize column names (lowercase, strip whitespace)
        self.data.columns = self.data.columns.str.lower().str.strip()
        
        # Check if at least one valid column exists
        has_valid_column = any(
            col in self.data.columns for col in self.VALID_COLUMNS
        )
        
        if not has_valid_column:
            raise ValueError(
                f"Input file must contain at least one of: {', '.join(self.VALID_COLUMNS)}"
            )
        
        # Standardize 'position' and 'role' to 'position'
        if 'role' in self.data.columns and 'position' not in self.data.columns:
            self.data.rename(columns={'role': 'position'}, inplace=True)
        
        # Fill NaN values with empty strings for text processing
        text_columns = ['name', 'company', 'position']
        for col in text_columns:
            if col in self.data.columns:
                self.data[col] = self.data[col].fillna('').astype(str).str.strip()
        
        # Add row index for tracking
        self.data.insert(0, 'row_id', range(1, len(self.data) + 1))
        
        logger.debug(f"Columns found: {list(self.data.columns)}")
    
    def get_records(self) -> List[Dict]:
        """
        Convert DataFrame to list of dictionaries
        
        Returns:
            List of record dictionaries
        """
        if self.data is None:
            raise ValueError("No data loaded. Call load() first.")
        
        return self.data.to_dict('records')
    
    def get_available_fields(self, record: Dict) -> Dict[str, str]:
        """
        Extract non-empty fields from a record
        
        Args:
            record: Dictionary containing record data
            
        Returns:
            Dictionary with only non-empty fields
        """
        available = {}
        
        for field in ['name', 'company', 'position']:
            value = record.get(field, '').strip()
            if value and value.lower() not in ['nan', 'none', 'null']:
                available[field] = value
        
        return available
