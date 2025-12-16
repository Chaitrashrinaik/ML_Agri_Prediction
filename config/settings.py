"""
Configuration settings for the Agricultural Price Prediction Pipeline.
"""

import os
from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime, timedelta


@dataclass
class APIConfig:
    """Configuration for data.gov.in Agmarknet API."""
    
    # Base URL for the Agmarknet API on data.gov.in
    base_url: str = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
    
    # API key - should be set via environment variable for security
    api_key: str = field(default_factory=lambda: os.getenv("DATA_GOV_API_KEY", ""))
    
    # Pagination settings
    default_limit: int = 1000
    max_records_per_request: int = 10000
    
    # Rate limiting (requests per minute)
    rate_limit: int = 30
    request_delay: float = 2.0  # seconds between requests
    
    # Retry settings
    max_retries: int = 3
    retry_delay: float = 5.0
    
    # Timeout settings
    request_timeout: int = 30


@dataclass
class DataConfig:
    """Configuration for data processing."""
    
    # Directories
    raw_data_dir: str = "data/raw"
    processed_data_dir: str = "data/processed"
    models_dir: str = "models"
    logs_dir: str = "logs"
    
    # Target commodities for prediction
    target_commodities: List[str] = field(default_factory=lambda: [
        "Tomato", "Onion", "Potato", "Rice", "Wheat",
        "Maize", "Groundnut", "Cotton", "Soyabean", "Tur"
    ])
    
    # Target states
    target_states: List[str] = field(default_factory=lambda: [
        "Maharashtra", "Karnataka", "Gujarat", "Madhya Pradesh",
        "Uttar Pradesh", "Punjab", "Rajasthan", "Andhra Pradesh",
        "Tamil Nadu", "West Bengal"
    ])
    
    # Date range for data fetching
    default_lookback_days: int = 365
    
    # Column mapping from API to standardized schema
    column_mapping: dict = field(default_factory=lambda: {
        "arrival_date": "date",
        "commodity": "commodity", 
        "market": "market",
        "state": "state",
        "modal_price": "price",
        "min_price": "min_price",
        "max_price": "max_price",
        "variety": "variety",
        "grade": "grade",
        "district": "district"
    })
    
    # Standardized schema
    required_columns: List[str] = field(default_factory=lambda: [
        "date", "commodity", "market", "state", "price"
    ])


@dataclass
class DatabaseConfig:
    """Configuration for PostgreSQL database."""
    
    host: str = field(default_factory=lambda: os.getenv("DB_HOST", "localhost"))
    port: int = field(default_factory=lambda: int(os.getenv("DB_PORT", "5432")))
    database: str = field(default_factory=lambda: os.getenv("DB_NAME", "agri_prices"))
    user: str = field(default_factory=lambda: os.getenv("DB_USER", "postgres"))
    password: str = field(default_factory=lambda: os.getenv("DB_PASSWORD", ""))
    
    # Table names
    raw_prices_table: str = "raw_mandi_prices"
    processed_prices_table: str = "processed_mandi_prices"
    predictions_table: str = "price_predictions"
    
    @property
    def connection_string(self) -> str:
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"


@dataclass
class MLConfig:
    """Configuration for machine learning models."""
    
    # Feature engineering
    lag_periods: List[int] = field(default_factory=lambda: [1, 2, 3, 7, 14, 21, 30])
    rolling_windows: List[int] = field(default_factory=lambda: [7, 14, 30])
    
    # Model training
    test_size: float = 0.2
    n_splits: int = 5  # For TimeSeriesSplit
    random_state: int = 42
    
    # Prediction horizon
    forecast_days: int = 15
    
    # Model hyperparameters (Random Forest)
    rf_params: dict = field(default_factory=lambda: {
        "n_estimators": 100,
        "max_depth": 15,
        "min_samples_split": 5,
        "min_samples_leaf": 2,
        "random_state": 42,
        "n_jobs": -1
    })
    
    # Minimum data points required for training
    min_training_samples: int = 60


@dataclass
class PipelineConfig:
    """Main pipeline configuration combining all settings."""
    
    api: APIConfig = field(default_factory=APIConfig)
    data: DataConfig = field(default_factory=DataConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    ml: MLConfig = field(default_factory=MLConfig)
    
    # Storage mode: 'csv' or 'postgresql'
    storage_mode: str = "csv"
    
    # Logging
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    def __post_init__(self):
        """Create necessary directories after initialization."""
        for directory in [
            self.data.raw_data_dir,
            self.data.processed_data_dir,
            self.data.models_dir,
            self.data.logs_dir
        ]:
            os.makedirs(directory, exist_ok=True)


# Global configuration instance
config = PipelineConfig()
