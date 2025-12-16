"""
Data cleaning module for agricultural price pipeline.
Handles data preprocessing, cleaning, and validation.
"""

import pandas as pd
import numpy as np
from typing import Optional
from config.settings import config


class DataCleaner:
    def __init__(self, pipeline_config=None):
        self.config = pipeline_config or config
    
    def remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate rows from dataframe"""
        return df.drop_duplicates()
    
    def handle_missing_values(self, df: pd.DataFrame, strategy: str = 'mean') -> pd.DataFrame:
        """Handle missing values using specified strategy"""
        if strategy == 'mean':
            numeric_columns = df.select_dtypes(include=[np.number]).columns
            df[numeric_columns] = df[numeric_columns].fillna(df[numeric_columns].mean())
        elif strategy == 'median':
            numeric_columns = df.select_dtypes(include=[np.number]).columns
            df[numeric_columns] = df[numeric_columns].fillna(df[numeric_columns].median())
        elif strategy == 'drop':
            df = df.dropna()
        return df
    
    def remove_outliers(self, df: pd.DataFrame, columns: list, method: str = 'iqr') -> pd.DataFrame:
        """Remove outliers using IQR or Z-score method"""
        if method == 'iqr':
            for col in columns:
                if col in df.columns:
                    Q1 = df[col].quantile(0.25)
                    Q3 = df[col].quantile(0.75)
                    IQR = Q3 - Q1
                    lower_bound = Q1 - 1.5 * IQR
                    upper_bound = Q3 + 1.5 * IQR
                    df = df[(df[col] >= lower_bound) & (df[col] <= upper_bound)]
        return df
    
    def validate_data_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate and convert data types"""
        # Convert date column if exists
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
        
        # Convert price columns to numeric
        price_columns = ['price', 'min_price', 'max_price']
        for col in price_columns:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        return df
    
    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """Complete data cleaning pipeline"""
        df = self.remove_duplicates(df)
        df = self.validate_data_types(df)
        df = self.handle_missing_values(df)
        
        # Remove outliers from price columns
        price_columns = ['price', 'min_price', 'max_price']
        existing_price_cols = [col for col in price_columns if col in df.columns]
        if existing_price_cols:
            df = self.remove_outliers(df, existing_price_cols)
        
        return df
    
    def get_data_quality_report(self, df: pd.DataFrame) -> dict:
        """Generate data quality report"""
        return {
            'total_records': len(df),
            'missing_values': df.isnull().sum().to_dict(),
            'duplicate_records': df.duplicated().sum(),
            'data_types': df.dtypes.to_dict()
        }