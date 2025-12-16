"""
Agricultural Price Data Automation Scheduler
===========================================

This script automates the data pipeline to run at scheduled intervals:
- Fetches fresh data from Agmarknet API
- Retrains models with new data
- Updates predictions
- Sends alerts for significant price changes

Usage:
    python automation/scheduler.py

Schedule Options:
- Every 30 minutes: Real-time updates
- Every 6 hours: Model retraining
- Daily: Full pipeline refresh
"""

import schedule
import time
import logging
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from src.test_import import DataIngestionPipeline
from src.data_cleaning import DataCleaner
from src.model_training import MultiModelTrainer
from src.prediction import BatchPredictor
from src.data_storage import DataStorage

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('automation/scheduler.log'),
        logging.StreamHandler()
    ]
)

class AgriPipelineScheduler:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.ingestion = DataIngestionPipeline()
        self.cleaner = DataCleaner()
        self.trainer = MultiModelTrainer()
        self.predictor = BatchPredictor()
        self.storage = DataStorage()
        
        # Alert thresholds
        self.price_change_threshold = 10  # 10% price change alert
        self.volatility_threshold = 20    # 20% volatility alert
    
    def fetch_and_clean_data(self):
        """Fetch fresh data and clean it"""
        try:
            self.logger.info("🔄 Starting data ingestion...")
            
            # Fetch data for multiple states and commodities
            raw_data = self.ingestion.run_full_ingestion(
                states=['Maharashtra', 'Punjab', 'Uttar Pradesh', 'Karnataka', 'Gujarat', 'Rajasthan'],
                commodities=['Rice', 'Wheat', 'Onion', 'Tomato', 'Potato', 'Maize', 'Cotton'],
                lookback_days=90,
                save_raw=True
            )
            
            if raw_data.empty:
                self.logger.warning("⚠️ No new data fetched")
                return None
            
            self.logger.info(f"✅ Fetched {len(raw_data)} records")
            
            # Clean the data
            cleaned_data = self.cleaner.clean(raw_data)
            self.logger.info(f"✅ Cleaned data: {len(cleaned_data)} records")
            
            # Save processed data
            self.storage.save_processed_data(cleaned_data)
            
            return cleaned_data
            
        except Exception as e:
            self.logger.error(f"❌ Data ingestion failed: {e}")
            return None
    
    def retrain_models(self, data):
        """Retrain ML models with fresh data"""
        try:
            self.logger.info("🤖 Starting model retraining...")
            
            if data is None or data.empty:
                data = self.storage.load_processed_data()
            
            if data.empty:
                self.logger.warning("⚠️ No data available for training")
                return False
            
            # Train models
            results = self.trainer.train_all_models(data)
            
            successful_models = [
                model for model, result in results.items() 
                if result.get('status') == 'success'
            ]
            
            self.logger.info(f"✅ Successfully trained {len(successful_models)} models")
            
            # Log model performance
            for model_name, result in results.items():
                if result.get('status') == 'success':
                    scores = result.get('scores', {})
                    r2 = scores.get('r2', 0)
                    rmse = scores.get('rmse', 0)
                    self.logger.info(f"   {model_name}: R² = {r2:.3f}, RMSE = {rmse:.2f}")
            
            return len(successful_models) > 0
            
        except Exception as e:
            self.logger.error(f"❌ Model training failed: {e}")
            return False
    
    def generate_predictions(self, data):
        """Generate fresh predictions"""
        try:
            self.logger.info("🔮 Generating predictions...")
            
            if data is None or data.empty:
                data = self.storage.load_processed_data()
            
            if data.empty:
                self.logger.warning("⚠️ No data available for predictions")
                return None
            
            # Generate predictions
            predictions = self.predictor.predict_all(data, forecast_days=15)
            
            if not predictions.empty:
                # Save predictions
                self.storage.save_predictions(predictions)
                self.logger.info(f"✅ Generated {len(predictions)} predictions")
                
                # Check for significant price changes
                self.check_price_alerts(predictions)
                
                return predictions
            else:
                self.logger.warning("⚠️ No predictions generated")
                return None
                
        except Exception as e:
            self.logger.error(f"❌ Prediction generation failed: {e}")
            return None
    
    def check_price_alerts(self, predictions):
        """Check for significant price changes and send alerts"""
        try:
            # Load current data for comparison
            current_data = self.storage.load_processed_data()
            if current_data.empty:
                return
            
            price_col = 'modal_price' if 'modal_price' in current_data.columns else 'price'
            
            # Check each commodity-state combination
            for _, pred_row in predictions.iterrows():
                commodity = pred_row['commodity']
                state = pred_row['state']
                predicted_price = pred_row['predicted_price']
                
                # Get current price
                current_records = current_data[
                    (current_data['commodity'] == commodity) & 
                    (current_data['state'] == state)
                ]
                
                if not current_records.empty:
                    current_price = current_records[price_col].iloc[-1]
                    price_change = ((predicted_price - current_price) / current_price) * 100
                    
                    # Alert for significant price changes
                    if abs(price_change) > self.price_change_threshold:
                        alert_type = "📈 PRICE SURGE" if price_change > 0 else "📉 PRICE DROP"
                        self.logger.warning(
                            f"🚨 {alert_type}: {commodity} in {state} - "
                            f"Current: ₹{current_price:.0f}, "
                            f"Predicted: ₹{predicted_price:.0f} "
                            f"({price_change:+.1f}%)"
                        )
            
        except Exception as e:
            self.logger.error(f"❌ Alert checking failed: {e}")
    
    def run_quick_update(self):
        """Quick data update (every 30 minutes)"""
        self.logger.info("⚡ Running quick update...")
        data = self.fetch_and_clean_data()
        if data is not None:
            self.generate_predictions(data)
        self.logger.info("✅ Quick update completed")
    
    def run_model_retrain(self):
        """Model retraining (every 6 hours)"""
        self.logger.info("🔄 Running model retraining...")
        data = self.fetch_and_clean_data()
        if data is not None:
            if self.retrain_models(data):
                self.generate_predictions(data)
        self.logger.info("✅ Model retraining completed")
    
    def run_full_pipeline(self):
        """Full pipeline refresh (daily)"""
        self.logger.info("🚀 Running full pipeline refresh...")
        
        # Fetch comprehensive data
        data = self.fetch_and_clean_data()
        
        if data is not None:
            # Retrain models
            self.retrain_models(data)
            
            # Generate predictions
            self.generate_predictions(data)
            
            # Generate daily report
            self.generate_daily_report(data)
        
        self.logger.info("✅ Full pipeline refresh completed")
    
    def generate_daily_report(self, data):
        """Generate daily summary report"""
        try:
            self.logger.info("📊 Generating daily report...")
            
            price_col = 'modal_price' if 'modal_price' in data.columns else 'price'
            
            # Summary statistics
            total_records = len(data)
            unique_commodities = data['commodity'].nunique()
            unique_states = data['state'].nunique()
            avg_price = data[price_col].mean()
            
            # Top price changes
            commodity_prices = data.groupby('commodity')[price_col].agg(['mean', 'std']).round(2)
            
            report = f"""
📊 DAILY AGRICULTURAL PRICE REPORT - {datetime.now().strftime('%Y-%m-%d')}
{'='*60}

📈 DATA SUMMARY:
   • Total Records: {total_records:,}
   • Commodities Tracked: {unique_commodities}
   • States Covered: {unique_states}
   • Average Price: ₹{avg_price:.0f}/quintal

🏆 TOP COMMODITIES BY PRICE:
{commodity_prices.sort_values('mean', ascending=False).head().to_string()}

⚠️  HIGH VOLATILITY COMMODITIES:
{commodity_prices.sort_values('std', ascending=False).head().to_string()}

🔄 Next Update: {(datetime.now() + timedelta(hours=6)).strftime('%H:%M')}
{'='*60}
            """
            
            self.logger.info(report)
            
            # Save report to file
            report_file = Path("automation") / f"daily_report_{datetime.now().strftime('%Y%m%d')}.txt"
            with open(report_file, 'w') as f:
                f.write(report)
            
        except Exception as e:
            self.logger.error(f"❌ Report generation failed: {e}")
    
    def start_scheduler(self):
        """Start the automated scheduler"""
        self.logger.info("🚀 Starting Agricultural Price Automation Scheduler")
        self.logger.info("📅 Schedule:")
        self.logger.info("   • Every 30 minutes: Quick data update")
        self.logger.info("   • Every 6 hours: Model retraining")
        self.logger.info("   • Daily at 06:00: Full pipeline refresh")
        
        # Schedule jobs
        schedule.every(30).minutes.do(self.run_quick_update)
        schedule.every(6).hours.do(self.run_model_retrain)
        schedule.every().day.at("06:00").do(self.run_full_pipeline)
        
        # Run initial update
        self.logger.info("🔄 Running initial data update...")
        self.run_quick_update()
        
        # Keep the scheduler running
        self.logger.info("✅ Scheduler started successfully")
        self.logger.info("⏹️  Press Ctrl+C to stop")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            self.logger.info("👋 Scheduler stopped by user")

def main():
    """Main function"""
    # Create automation directory if it doesn't exist
    Path("automation").mkdir(exist_ok=True)
    
    # Check API key
    if not os.getenv("DATA_GOV_API_KEY"):
        print("⚠️  Warning: DATA_GOV_API_KEY not set")
        print("   Set your API key: export DATA_GOV_API_KEY=your_key")
    
    # Start scheduler
    scheduler = AgriPipelineScheduler()
    scheduler.start_scheduler()

if __name__ == "__main__":
    main()