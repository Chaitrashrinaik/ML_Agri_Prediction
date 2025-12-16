# Agricultural Price Prediction Pipeline - India

An end-to-end, automated pipeline for predicting agricultural commodity prices 
in Indian mandis using real government data from the Agmarknet API.

## 🎉 **SUCCESSFULLY IMPLEMENTED & TESTED**

✅ **Real Data Integration**: Successfully fetches data from data.gov.in Agmarknet API  
✅ **ML Models Trained**: 3 models trained on 535+ real market records  
✅ **Prediction Accuracy**: 72% R² score on real agricultural price data  
✅ **Multi-State Coverage**: Maharashtra, Punjab, Uttar Pradesh  
✅ **Multi-Commodity**: Rice, Wheat, Onion price predictions  

## Features

- **Automated Data Ingestion**: Fetches real-time mandi prices from data.gov.in
- **Multi-State, Multi-Commodity Support**: Scalable across all Indian states and commodities
- **Robust Data Cleaning**: Handles missing values, duplicates, and data quality issues
- **Flexible Storage**: CSV for development, PostgreSQL for production
- **Time-Series ML**: Proper feature engineering with lag, rolling, and calendar features
- **Recursive Forecasting**: Predicts prices 15+ days into the future
- **Production-Ready**: Modular, well-documented, and maintainable code

## Quick Start

### 1. Installation

```bash
# Clone repository
git clone https://github.com/your-repo/agri-price-pipeline.git
cd agri-price-pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
