"""
Agricultural Price Prediction Pipeline - Main Entry Point

This script orchestrates the complete pipeline from data ingestion
through prediction generation.

Usage:
    python main.py --full         # Run full pipeline
    python main.py --ingest       # Only ingest data
    python main.py --train        # Only train models
    python main.py --predict      # Only generate predictions
"""

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd


def setup_logging(log_level: str = "INFO", log_dir: str = "logs") -> None:
    """Configure logging for the pipeline."""
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    
    log_file = log_path / f"pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_file)
        ]
    )


# Import modules with error handling
def import_modules():
    """Import required modules with proper error handling."""
    modules = {}
    errors = []
    
    try:
        from config.settings import config, PipelineConfig
        modules['config'] = config
        modules['PipelineConfig'] = PipelineConfig
    except ImportError as e:
        errors.append(f"config.settings: {e}")
        # Create minimal config fallback
        from types import SimpleNamespace
        modules['config'] = SimpleNamespace(
            data=SimpleNamespace(logs_dir="logs"),
            log_format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        modules['PipelineConfig'] = type('PipelineConfig', (), {})
    
    try:
        from src.test_import import DataIngestionPipeline
        modules['DataIngestionPipeline'] = DataIngestionPipeline
    except ImportError as e:
        errors.append(f"src.test_import: {e}")
        modules['DataIngestionPipeline'] = None
    
    try:
        from src.data_cleaning import DataCleaner
        modules['DataCleaner'] = DataCleaner
    except ImportError as e:
        errors.append(f"src.data_cleaning: {e}")
        modules['DataCleaner'] = None
    
    try:
        from src.data_storage import DataStorage
        modules['DataStorage'] = DataStorage
    except ImportError as e:
        errors.append(f"src.data_storage: {e}")
        modules['DataStorage'] = None
    
    try:
        from src.feature_engineering import FeaturePipeline
        modules['FeaturePipeline'] = FeaturePipeline
    except ImportError as e:
        errors.append(f"src.feature_engineering: {e}")
        modules['FeaturePipeline'] = None
    
    try:
        from src.model_training import MultiModelTrainer
        modules['MultiModelTrainer'] = MultiModelTrainer
    except ImportError as e:
        errors.append(f"src.model_training: {e}")
        modules['MultiModelTrainer'] = None
    
    try:
        from src.prediction import BatchPredictor
        modules['BatchPredictor'] = BatchPredictor
    except ImportError as e:
        errors.append(f"src.prediction: {e}")
        modules['BatchPredictor'] = None
    
    return modules, errors


class AgriPricePipeline:
    """
    Main pipeline class that orchestrates all components.
    """
    
    def __init__(self, modules: dict, pipeline_config=None):
        """Initialize the pipeline."""
        self.config = pipeline_config or modules.get('config')
        self.logger = logging.getLogger(__name__)
        self.modules = modules
        
        # Initialize components (will be None if import failed)
        self.ingestion = None
        self.cleaner = None
        self.storage = None
        self.feature_pipeline = None
        self.trainer = None
        self.predictor = None
        
        # Try to initialize each component
        try:
            if modules['DataIngestionPipeline']:
                self.ingestion = modules['DataIngestionPipeline'](self.config)
        except Exception as e:
            self.logger.warning(f"Could not initialize DataIngestionPipeline: {e}")
        
        try:
            if modules['DataCleaner']:
                self.cleaner = modules['DataCleaner'](self.config)
        except Exception as e:
            self.logger.warning(f"Could not initialize DataCleaner: {e}")
        
        try:
            if modules['DataStorage']:
                self.storage = modules['DataStorage'](self.config)
        except Exception as e:
            self.logger.warning(f"Could not initialize DataStorage: {e}")
        
        try:
            if modules['FeaturePipeline']:
                self.feature_pipeline = modules['FeaturePipeline'](self.config)
        except Exception as e:
            self.logger.warning(f"Could not initialize FeaturePipeline: {e}")
        
        try:
            if modules['MultiModelTrainer']:
                self.trainer = modules['MultiModelTrainer'](self.config)
        except Exception as e:
            self.logger.warning(f"Could not initialize MultiModelTrainer: {e}")
        
        try:
            if modules['BatchPredictor']:
                self.predictor = modules['BatchPredictor'](self.config)
        except Exception as e:
            self.logger.warning(f"Could not initialize BatchPredictor: {e}")
    
    def run_ingestion(
        self,
        states: list = None,
        commodities: list = None,
        days: int = 365
    ) -> pd.DataFrame:
        """
        Run data ingestion phase.
        
        Args:
            states: Target states
            commodities: Target commodities
            days: Days of historical data
            
        Returns:
            Raw ingested DataFrame
        """
        self.logger.info("=" * 60)
        self.logger.info("PHASE 1: DATA INGESTION")
        self.logger.info("=" * 60)
        
        if self.ingestion is None:
            self.logger.error("DataIngestionPipeline not available")
            return pd.DataFrame()
        
        try:
            raw_df = self.ingestion.run_full_ingestion(
                states=states,
                commodities=commodities,
                lookback_days=days,
                save_raw=True
            )
            
            self.logger.info(f"Ingested {len(raw_df)} raw records")
            return raw_df
            
        except Exception as e:
            self.logger.error(f"Ingestion failed: {e}", exc_info=True)
            return pd.DataFrame()
    
    def run_cleaning(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        """
        Run data cleaning phase.
        
        Args:
            raw_df: Raw DataFrame from ingestion
            
        Returns:
            Cleaned DataFrame
        """
        self.logger.info("=" * 60)
        self.logger.info("PHASE 2: DATA CLEANING")
        self.logger.info("=" * 60)
        
        if self.cleaner is None:
            self.logger.error("DataCleaner not available")
            return raw_df
        
        try:
            cleaned_df = self.cleaner.clean(raw_df)
            
            # Generate quality report
            report = self.cleaner.get_data_quality_report(cleaned_df)
            self.logger.info(f"Data Quality Report: {report}")
            
            return cleaned_df
            
        except Exception as e:
            self.logger.error(f"Cleaning failed: {e}", exc_info=True)
            return raw_df
    
    def run_storage(self, cleaned_df: pd.DataFrame) -> None:
        """
        Run data storage phase.
        
        Args:
            cleaned_df: Cleaned DataFrame
        """
        self.logger.info("=" * 60)
        self.logger.info("PHASE 3: DATA STORAGE")
        self.logger.info("=" * 60)
        
        if self.storage is None:
            self.logger.error("DataStorage not available")
            return
        
        try:
            rows_saved = self.storage.save_processed_data(cleaned_df)
            self.logger.info(f"Saved {rows_saved} rows to storage")
        except Exception as e:
            self.logger.error(f"Storage failed: {e}", exc_info=True)
    
    def run_training(self, df: pd.DataFrame = None) -> dict:
        """
        Run model training phase.
        
        Args:
            df: DataFrame for training (loads from storage if None)
            
        Returns:
            Training results dictionary
        """
        self.logger.info("=" * 60)
        self.logger.info("PHASE 4: MODEL TRAINING")
        self.logger.info("=" * 60)
        
        if self.trainer is None:
            self.logger.error("MultiModelTrainer not available")
            return {}
        
        try:
            if df is None:
                if self.storage is None:
                    self.logger.error("Cannot load data: DataStorage not available")
                    return {}
                df = self.storage.load_processed_data()
            
            if df.empty:
                self.logger.error("No data available for training")
                return {}
            
            results = self.trainer.train_all_models(df)
            
            # Print summary
            summary = self.trainer.get_training_summary(results)
            self.logger.info("\nTraining Summary:")
            self.logger.info(f"\n{summary.to_string()}")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Training failed: {e}", exc_info=True)
            return {}
    
    def run_prediction(self, df: pd.DataFrame = None, days: int = 15) -> pd.DataFrame:
        """
        Run prediction phase.
        
        Args:
            df: Historical DataFrame (loads from storage if None)
            days: Number of days to forecast
            
        Returns:
            Predictions DataFrame
        """
        self.logger.info("=" * 60)
        self.logger.info("PHASE 5: PRICE PREDICTION")
        self.logger.info("=" * 60)
        
        if self.predictor is None:
            self.logger.error("BatchPredictor not available")
            return pd.DataFrame()
        
        try:
            if df is None:
                if self.storage is None:
                    self.logger.error("Cannot load data: DataStorage not available")
                    return pd.DataFrame()
                df = self.storage.load_processed_data()
            
            if df.empty:
                self.logger.error("No data available for prediction")
                return pd.DataFrame()
            
            predictions = self.predictor.predict_all(df, forecast_days=days)
            
            if not predictions.empty:
                # Save predictions
                if self.storage:
                    self.storage.save_predictions(predictions)
                
                # Print summary
                summary = self.predictor.get_prediction_summary(predictions)
                self.logger.info("\nPrediction Summary:")
                self.logger.info(f"\n{summary.to_string()}")
            
            return predictions
            
        except Exception as e:
            self.logger.error(f"Prediction failed: {e}", exc_info=True)
            return pd.DataFrame()
    
    def run_full_pipeline(
        self,
        states: list = None,
        commodities: list = None,
        lookback_days: int = 365,
        forecast_days: int = 15
    ) -> dict:
        """
        Run the complete pipeline end-to-end.
        
        Args:
            states: Target states
            commodities: Target commodities
            lookback_days: Days of historical data to fetch
            forecast_days: Days ahead to predict
            
        Returns:
            Dictionary with all results
        """
        start_time = datetime.now()
        self.logger.info("=" * 60)
        self.logger.info("STARTING FULL PIPELINE")
        self.logger.info(f"Time: {start_time}")
        self.logger.info("=" * 60)
        
        results = {
            'start_time': start_time,
            'status': 'running'
        }
        
        try:
            # Phase 1: Ingestion
            raw_df = self.run_ingestion(states, commodities, lookback_days)
            results['raw_records'] = len(raw_df)
            
            if raw_df.empty:
                self.logger.warning(
                    "No data ingested. Using existing stored data if available."
                )
                if self.storage:
                    raw_df = self.storage.load_processed_data()
                if raw_df.empty:
                    raise ValueError("No data available for pipeline")
            else:
                # Phase 2: Cleaning
                cleaned_df = self.run_cleaning(raw_df)
                results['cleaned_records'] = len(cleaned_df)
                
                # Phase 3: Storage
                self.run_storage(cleaned_df)
            
            # Load stored data for training/prediction
            processed_df = self.storage.load_processed_data() if self.storage else raw_df
            
            # Phase 4: Training
            training_results = self.run_training(processed_df)
            results['models_trained'] = len([
                r for r in training_results.values()
                if r.get('status') == 'success'
            ])
            
            # Phase 5: Prediction
            predictions = self.run_prediction(processed_df, forecast_days)
            results['predictions_generated'] = len(predictions)
            
            results['status'] = 'success'
            
        except Exception as e:
            self.logger.error(f"Pipeline failed: {e}", exc_info=True)
            results['status'] = 'failed'
            results['error'] = str(e)
        
        end_time = datetime.now()
        results['end_time'] = end_time
        results['duration'] = str(end_time - start_time)
        
        self.logger.info("=" * 60)
        self.logger.info("PIPELINE COMPLETE")
        self.logger.info(f"Duration: {results['duration']}")
        self.logger.info(f"Status: {results['status']}")
        self.logger.info("=" * 60)
        
        return results


def main():
    """Main entry point with CLI argument parsing."""
    parser = argparse.ArgumentParser(
        description="Agricultural Price Prediction Pipeline"
    )
    
    parser.add_argument(
        '--full', action='store_true',
        help='Run full pipeline'
    )
    parser.add_argument(
        '--ingest', action='store_true',
        help='Run data ingestion only'
    )
    parser.add_argument(
        '--train', action='store_true',
        help='Run model training only'
    )
    parser.add_argument(
        '--predict', action='store_true',
        help='Run prediction only'
    )
    parser.add_argument(
        '--days', type=int, default=365,
        help='Days of historical data (default: 365)'
    )
    parser.add_argument(
        '--forecast', type=int, default=15,
        help='Days to forecast (default: 15)'
    )
    parser.add_argument(
        '--states', nargs='+',
        help='Specific states to process'
    )
    parser.add_argument(
        '--commodities', nargs='+',
        help='Specific commodities to process'
    )
    parser.add_argument(
        '--log-level', default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Logging level'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    # Import modules with error handling
    logger.info("Importing modules...")
    modules, import_errors = import_modules()
    
    if import_errors:
        logger.warning("Some modules could not be imported:")
        for error in import_errors:
            logger.warning(f"  - {error}")
        logger.warning("Pipeline will run with available modules only.")
    
    # Initialize pipeline
    try:
        pipeline = AgriPricePipeline(modules)
    except Exception as e:
        logger.error(f"Failed to initialize pipeline: {e}", exc_info=True)
        sys.exit(1)
    
    # Run requested phase(s)
    try:
        if args.full or not any([args.ingest, args.train, args.predict]):
            pipeline.run_full_pipeline(
                states=args.states,
                commodities=args.commodities,
                lookback_days=args.days,
                forecast_days=args.forecast
            )
        else:
            if args.ingest:
                raw_df = pipeline.run_ingestion(
                    args.states, args.commodities, args.days
                )
                if not raw_df.empty:
                    cleaned_df = pipeline.run_cleaning(raw_df)
                    pipeline.run_storage(cleaned_df)
            
            if args.train:
                pipeline.run_training()
            
            if args.predict:
                pipeline.run_prediction(days=args.forecast)
                
    except Exception as e:
        logger.error(f"Pipeline execution failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()