"""
Model training module for agricultural price pipeline.
Handles training and evaluation of machine learning models.
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import joblib
from pathlib import Path
from config.settings import config


class MultiModelTrainer:
    def __init__(self, pipeline_config=None):
        self.config = pipeline_config or config
        self.models = {
            'linear_regression': LinearRegression(),
            'random_forest': RandomForestRegressor(
                n_estimators=100,
                random_state=42
            ),
            'gradient_boosting': GradientBoostingRegressor(
                random_state=42
            )
        }
        self.trained_models = {}
        self.model_scores = {}
        self.models_dir = Path(self.config.data.models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)
    
    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare features for training"""
        # Select numeric columns for training
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        feature_columns = [col for col in numeric_columns if col not in ['modal_price', 'price']]
        
        # Remove columns with too many NaN values
        target_col = 'modal_price' if 'modal_price' in df.columns else 'price'
        feature_df = df[feature_columns + [target_col]].dropna()
        
        return feature_df
    
    def prepare_data(self, df: pd.DataFrame, target_column: str = 'modal_price', test_size: float = 0.2):
        """Prepare data for training"""
        feature_df = self.prepare_features(df)
        
        if feature_df.empty:
            raise ValueError("No valid features found for training")
        
        X = feature_df.drop(columns=[target_column])
        y = feature_df[target_column]
        
        return train_test_split(X, y, test_size=test_size, random_state=42)
    
    def train_model(self, model_name: str, X_train, y_train):
        """Train a specific model"""
        if model_name not in self.models:
            raise ValueError(f"Model {model_name} not available")
        
        model = self.models[model_name]
        model.fit(X_train, y_train)
        self.trained_models[model_name] = model
        return model
    
    def evaluate_model(self, model_name: str, X_test, y_test):
        """Evaluate trained model"""
        if model_name not in self.trained_models:
            raise ValueError(f"Model {model_name} not trained yet")
        
        model = self.trained_models[model_name]
        y_pred = model.predict(X_test)
        
        scores = {
            'mse': mean_squared_error(y_test, y_pred),
            'mae': mean_absolute_error(y_test, y_pred),
            'r2': r2_score(y_test, y_pred),
            'rmse': np.sqrt(mean_squared_error(y_test, y_pred))
        }
        
        self.model_scores[model_name] = scores
        return scores
    
    def train_all_models(self, df: pd.DataFrame) -> dict:
        """Train all available models"""
        results = {}
        
        try:
            X_train, X_test, y_train, y_test = self.prepare_data(df)
            
            for model_name in self.models.keys():
                try:
                    print(f"Training {model_name}...")
                    self.train_model(model_name, X_train, y_train)
                    scores = self.evaluate_model(model_name, X_test, y_test)
                    self.save_model(model_name)
                    
                    results[model_name] = {
                        'status': 'success',
                        'scores': scores
                    }
                    print(f"{model_name} - R2: {scores['r2']:.4f}, RMSE: {scores['rmse']:.2f}")
                    
                except Exception as e:
                    results[model_name] = {
                        'status': 'failed',
                        'error': str(e)
                    }
                    print(f"Failed to train {model_name}: {e}")
        
        except Exception as e:
            print(f"Data preparation failed: {e}")
            return {}
        
        return results
    
    def save_model(self, model_name: str, filename: str = None):
        """Save trained model to disk"""
        if model_name not in self.trained_models:
            raise ValueError(f"Model {model_name} not trained yet")
        
        if filename is None:
            filename = f"{model_name}_model.joblib"
        
        model_path = self.models_dir / filename
        joblib.dump(self.trained_models[model_name], model_path)
        return model_path
    
    def load_model(self, model_path: Path):
        """Load trained model from disk"""
        return joblib.load(model_path)
    
    def get_training_summary(self, results: dict) -> pd.DataFrame:
        """Get training summary as DataFrame"""
        summary_data = []
        for model_name, result in results.items():
            if result['status'] == 'success':
                scores = result['scores']
                summary_data.append({
                    'Model': model_name,
                    'R2': scores['r2'],
                    'RMSE': scores['rmse'],
                    'MAE': scores['mae'],
                    'Status': 'Success'
                })
            else:
                summary_data.append({
                    'Model': model_name,
                    'R2': None,
                    'RMSE': None,
                    'MAE': None,
                    'Status': 'Failed'
                })
        
        return pd.DataFrame(summary_data)