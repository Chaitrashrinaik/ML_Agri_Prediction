"""
Feature engineering module for agricultural price pipeline.
Creates features for machine learning models.
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
from datetime import datetime, timedelta
from config.settings import config


class FeaturePipeline:
    def __init__(self, pipeline_config=None):
        self.config = pipeline_config or config
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
    
    def create_time_features(self, df: pd.DataFrame, date_column: str = 'arrival_date') -> pd.DataFrame:
        """Create time-based features from date column"""
        df[date_column] = pd.to_datetime(df[date_column])
        df['year'] = df[date_column].dt.year
        df['month'] = df[date_column].dt.month
        df['day'] = df[date_column].dt.day
        df['day_of_week'] = df[date_column].dt.dayofweek
        df['quarter'] = df[date_column].dt.quarter
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        return df
    
    def create_lag_features(self, df: pd.DataFrame, column: str, lags: list) -> pd.DataFrame:
        """Create lag features for time series"""
        date_col = 'arrival_date' if 'arrival_date' in df.columns else 'date'
        df_sorted = df.sort_values(date_col)
        for lag in lags:
            df_sorted[f'{column}_lag_{lag}'] = df_sorted.groupby(['commodity', 'state'])[column].shift(lag)
        return df_sorted
    
    def create_rolling_features(self, df: pd.DataFrame, column: str, windows: list) -> pd.DataFrame:
        """Create rolling window features"""
        date_col = 'arrival_date' if 'arrival_date' in df.columns else 'date'
        df_sorted = df.sort_values(date_col)
        for window in windows:
            df_sorted[f'{column}_rolling_mean_{window}'] = df_sorted.groupby(['commodity', 'state'])[column].rolling(window=window).mean().reset_index(0, drop=True)
            df_sorted[f'{column}_rolling_std_{window}'] = df_sorted.groupby(['commodity', 'state'])[column].rolling(window=window).std().reset_index(0, drop=True)
        return df_sorted
    
    def create_price_change_features(self, df: pd.DataFrame, price_column: str = 'modal_price') -> pd.DataFrame:
        """Create price change and volatility features"""
        date_col = 'arrival_date' if 'arrival_date' in df.columns else 'date'
        df_sorted = df.sort_values(date_col)
        df_sorted['price_change'] = df_sorted.groupby(['commodity', 'state'])[price_column].pct_change()
        df_sorted['price_change_abs'] = df_sorted['price_change'].abs()
        df_sorted['price_volatility'] = df_sorted.groupby(['commodity', 'state'])['price_change'].rolling(window=7).std().reset_index(0, drop=True)
        return df_sorted
    
    def encode_categorical(self, df: pd.DataFrame, columns: list) -> pd.DataFrame:
        """Encode categorical variables"""
        for col in columns:
            if col in df.columns:
                df[col + '_encoded'] = self.label_encoder.fit_transform(df[col].astype(str))
        return df
    
    def engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Complete feature engineering pipeline"""
        # Create time features
        df = self.create_time_features(df)
        
        # Create lag features
        price_col = 'modal_price' if 'modal_price' in df.columns else 'price'
        df = self.create_lag_features(df, price_col, [1, 7, 30])
        
        # Create rolling features
        df = self.create_rolling_features(df, price_col, [7, 30])
        
        # Create price change features
        df = self.create_price_change_features(df)
        
        # Encode categorical variables
        df = self.encode_categorical(df, ['commodity', 'state', 'market'])
        
        return df