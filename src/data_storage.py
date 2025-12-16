"""
Data storage module for agricultural price pipeline.
Handles saving processed data to various storage systems.
"""

import pandas as pd
import sqlite3
from pathlib import Path
from config.settings import config


class DataStorage:
    def __init__(self, pipeline_config=None):
        self.config = pipeline_config or config
        self.processed_data_dir = Path(self.config.data.processed_data_dir)
        self.processed_data_dir.mkdir(parents=True, exist_ok=True)
    
    def save_to_csv(self, data: pd.DataFrame, filename: str) -> Path:
        """Save data to CSV file"""
        file_path = self.processed_data_dir / filename
        data.to_csv(file_path, index=False)
        return file_path
    
    def save_processed_data(self, data: pd.DataFrame) -> int:
        """Save processed data"""
        filename = f"processed_data_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv"
        file_path = self.save_to_csv(data, filename)
        print(f"Saved {len(data)} rows to {file_path}")
        return len(data)
    
    def load_processed_data(self) -> pd.DataFrame:
        """Load the most recent processed data"""
        csv_files = list(self.processed_data_dir.glob("processed_data_*.csv"))
        if not csv_files:
            return pd.DataFrame()
        
        # Get the most recent file
        latest_file = max(csv_files, key=lambda x: x.stat().st_mtime)
        return pd.read_csv(latest_file)
    
    def save_predictions(self, predictions: pd.DataFrame) -> Path:
        """Save predictions to CSV"""
        filename = f"predictions_{pd.Timestamp.now().strftime('%Y%m%d_%H%M%S')}.csv"
        return self.save_to_csv(predictions, filename)