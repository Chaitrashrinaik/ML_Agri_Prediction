"""
Real-Time Agricultural Price Dashboard
=====================================

Features:
- Real-time crop prices from Agmarknet API
- 15-day price forecasts
- Historical price trends (15 days ago)
- Risk assessment and volatility analysis
- Interactive charts and visualizations
- Automated data updates
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import time
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from src.test_import import DataIngestionPipeline
from src.data_cleaning import DataCleaner
from src.model_training import MultiModelTrainer
from src.prediction import BatchPredictor
from src.data_storage import DataStorage

# Page configuration
st.set_page_config(
    page_title="🌾 Agricultural Price Dashboard",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #2E8B57;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f8f0;
        padding: 1rem;
        border-radius: 10px;
        border-left: 5px solid #2E8B57;
    }
    .risk-high { color: #ff4444; font-weight: bold; }
    .risk-medium { color: #ffaa00; font-weight: bold; }
    .risk-low { color: #44aa44; font-weight: bold; }
    .price-up { color: #44aa44; }
    .price-down { color: #ff4444; }
    .sidebar-info {
        background-color: #e8f5e8;
        padding: 1rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

class AgriDashboard:
    def __init__(self):
        self.api_key = os.getenv("DATA_GOV_API_KEY", "")
        self.ingestion = DataIngestionPipeline()
        self.cleaner = DataCleaner()
        self.storage = DataStorage()
        self.predictor = BatchPredictor()
        
        # Initialize session state
        if 'last_update' not in st.session_state:
            st.session_state.last_update = None
        if 'data_cache' not in st.session_state:
            st.session_state.data_cache = None
        if 'predictions_cache' not in st.session_state:
            st.session_state.predictions_cache = None
    
    def load_data(self, force_refresh=False):
        """Load and cache data with automatic refresh"""
        current_time = datetime.now()
        
        # Check if we need to refresh data (every 30 minutes)
        if (force_refresh or 
            st.session_state.last_update is None or 
            (current_time - st.session_state.last_update).seconds > 1800):
            
            with st.spinner("🔄 Fetching latest data from Agmarknet API..."):
                # Fetch fresh data
                raw_data = self.ingestion.run_full_ingestion(
                    states=['Maharashtra', 'Punjab', 'Uttar Pradesh', 'Karnataka', 'Gujarat'],
                    commodities=['Rice', 'Wheat', 'Onion', 'Tomato', 'Potato'],
                    lookback_days=60,
                    save_raw=True
                )
                
                if not raw_data.empty:
                    # Clean data
                    cleaned_data = self.cleaner.clean(raw_data)
                    
                    # Generate predictions
                    predictions = self.predictor.predict_all(cleaned_data, forecast_days=15)
                    
                    # Cache the data
                    st.session_state.data_cache = cleaned_data
                    st.session_state.predictions_cache = predictions
                    st.session_state.last_update = current_time
                    
                    st.success(f"✅ Data updated! Fetched {len(cleaned_data)} records")
                else:
                    st.error("❌ Failed to fetch data from API")
        
        return st.session_state.data_cache, st.session_state.predictions_cache
    
    def calculate_risk_assessment(self, df, commodity, state):
        """Calculate risk assessment based on price volatility"""
        commodity_data = df[
            (df['commodity'] == commodity) & 
            (df['state'] == state)
        ].copy()
        
        if len(commodity_data) < 7:
            return "Insufficient Data", 0
        
        # Calculate price volatility (coefficient of variation)
        price_col = 'modal_price' if 'modal_price' in df.columns else 'price'
        prices = commodity_data[price_col]
        volatility = (prices.std() / prices.mean()) * 100
        
        # Risk categories
        if volatility > 15:
            return "High Risk", volatility
        elif volatility > 8:
            return "Medium Risk", volatility
        else:
            return "Low Risk", volatility
    
    def get_price_trend(self, current_price, historical_avg):
        """Get price trend indicator"""
        if current_price > historical_avg * 1.05:
            return "📈", "price-up"
        elif current_price < historical_avg * 0.95:
            return "📉", "price-down"
        else:
            return "➡️", ""
    
    def create_price_chart(self, df, commodity, state):
        """Create interactive price trend chart"""
        commodity_data = df[
            (df['commodity'] == commodity) & 
            (df['state'] == state)
        ].copy()
        
        if commodity_data.empty:
            return None
        
        # Sort by date
        date_col = 'arrival_date' if 'arrival_date' in df.columns else 'date'
        price_col = 'modal_price' if 'modal_price' in df.columns else 'price'
        
        commodity_data[date_col] = pd.to_datetime(commodity_data[date_col], dayfirst=True)
        commodity_data = commodity_data.sort_values(date_col)
        
        # Create the chart
        fig = go.Figure()
        
        # Add price line
        fig.add_trace(go.Scatter(
            x=commodity_data[date_col],
            y=commodity_data[price_col],
            mode='lines+markers',
            name='Price',
            line=dict(color='#2E8B57', width=3),
            marker=dict(size=6)
        ))
        
        # Add min/max range if available
        if 'min_price' in commodity_data.columns and 'max_price' in commodity_data.columns:
            fig.add_trace(go.Scatter(
                x=commodity_data[date_col],
                y=commodity_data['max_price'],
                fill=None,
                mode='lines',
                line_color='rgba(0,100,80,0)',
                showlegend=False
            ))
            
            fig.add_trace(go.Scatter(
                x=commodity_data[date_col],
                y=commodity_data['min_price'],
                fill='tonexty',
                mode='lines',
                line_color='rgba(0,100,80,0)',
                name='Price Range',
                fillcolor='rgba(46,139,87,0.2)'
            ))
        
        fig.update_layout(
            title=f"{commodity} Price Trend in {state}",
            xaxis_title="Date",
            yaxis_title="Price (₹/Quintal)",
            hovermode='x unified',
            template='plotly_white'
        )
        
        return fig
    
    def create_forecast_chart(self, predictions, commodity, state):
        """Create forecast chart"""
        if predictions is None or predictions.empty:
            return None
        
        forecast_data = predictions[
            (predictions['commodity'] == commodity) & 
            (predictions['state'] == state)
        ].copy()
        
        if forecast_data.empty:
            return None
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=forecast_data['date'],
            y=forecast_data['predicted_price'],
            mode='lines+markers',
            name='Forecast',
            line=dict(color='#FF6B35', width=3, dash='dash'),
            marker=dict(size=8)
        ))
        
        fig.update_layout(
            title=f"15-Day Price Forecast: {commodity} in {state}",
            xaxis_title="Date",
            yaxis_title="Predicted Price (₹/Quintal)",
            template='plotly_white'
        )
        
        return fig
    
    def render_dashboard(self):
        """Render the main dashboard"""
        
        # Header
        st.markdown('<h1 class="main-header">🌾 Real-Time Agricultural Price Dashboard</h1>', 
                   unsafe_allow_html=True)
        
        # Sidebar controls
        st.sidebar.markdown('<div class="sidebar-info"><h3>🎛️ Dashboard Controls</h3></div>', 
                           unsafe_allow_html=True)
        
        # Auto-refresh toggle
        auto_refresh = st.sidebar.checkbox("🔄 Auto-refresh (30 min)", value=True)
        
        # Manual refresh button
        if st.sidebar.button("🔄 Refresh Data Now"):
            data, predictions = self.load_data(force_refresh=True)
        else:
            data, predictions = self.load_data()
        
        if data is None or data.empty:
            st.error("❌ No data available. Please check your API key and connection.")
            return
        
        # Commodity and state selection
        st.sidebar.markdown("### 📊 Select Data")
        available_commodities = sorted(data['commodity'].unique())
        available_states = sorted(data['state'].unique())
        
        selected_commodity = st.sidebar.selectbox("🌾 Commodity", available_commodities)
        selected_state = st.sidebar.selectbox("🏛️ State", available_states)
        
        # Data info
        st.sidebar.markdown(f"""
        <div class="sidebar-info">
        <h4>📈 Data Summary</h4>
        <p><strong>Total Records:</strong> {len(data)}</p>
        <p><strong>Last Updated:</strong> {st.session_state.last_update.strftime('%H:%M:%S') if st.session_state.last_update else 'Never'}</p>
        <p><strong>States:</strong> {len(available_states)}</p>
        <p><strong>Commodities:</strong> {len(available_commodities)}</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Main dashboard content
        col1, col2, col3, col4 = st.columns(4)
        
        # Get current data for selected commodity and state
        current_data = data[
            (data['commodity'] == selected_commodity) & 
            (data['state'] == selected_state)
        ]
        
        if current_data.empty:
            st.warning(f"No data available for {selected_commodity} in {selected_state}")
            return
        
        price_col = 'modal_price' if 'modal_price' in data.columns else 'price'
        current_price = current_data[price_col].iloc[-1]
        avg_price = current_data[price_col].mean()
        
        # Calculate 15 days ago price
        date_col = 'arrival_date' if 'arrival_date' in data.columns else 'date'
        current_data[date_col] = pd.to_datetime(current_data[date_col], dayfirst=True)
        fifteen_days_ago = datetime.now() - timedelta(days=15)
        historical_data = current_data[current_data[date_col] <= fifteen_days_ago]
        historical_price = historical_data[price_col].iloc[-1] if not historical_data.empty else current_price
        
        # Get forecast data
        forecast_data = None
        forecast_price = None
        if predictions is not None and not predictions.empty:
            forecast_data = predictions[
                (predictions['commodity'] == selected_commodity) & 
                (predictions['state'] == selected_state)
            ]
            if not forecast_data.empty:
                forecast_price = forecast_data['predicted_price'].mean()
        
        # Risk assessment
        risk_level, volatility = self.calculate_risk_assessment(data, selected_commodity, selected_state)
        
        # Price trend
        trend_icon, trend_class = self.get_price_trend(current_price, avg_price)
        
        # Display metrics
        with col1:
            st.markdown(f"""
            <div class="metric-card">
            <h4>💰 Current Price</h4>
            <h2 class="{trend_class}">₹{current_price:.0f} {trend_icon}</h2>
            <p>per Quintal</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            price_change = ((current_price - historical_price) / historical_price) * 100
            change_class = "price-up" if price_change > 0 else "price-down"
            change_icon = "📈" if price_change > 0 else "📉"
            
            st.markdown(f"""
            <div class="metric-card">
            <h4>📅 15 Days Ago</h4>
            <h2>₹{historical_price:.0f}</h2>
            <p class="{change_class}">{change_icon} {price_change:+.1f}%</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            if forecast_price:
                forecast_change = ((forecast_price - current_price) / current_price) * 100
                forecast_class = "price-up" if forecast_change > 0 else "price-down"
                forecast_icon = "📈" if forecast_change > 0 else "📉"
                
                st.markdown(f"""
                <div class="metric-card">
                <h4>🔮 15-Day Forecast</h4>
                <h2>₹{forecast_price:.0f}</h2>
                <p class="{forecast_class}">{forecast_icon} {forecast_change:+.1f}%</p>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="metric-card">
                <h4>🔮 15-Day Forecast</h4>
                <h2>N/A</h2>
                <p>Generating...</p>
                </div>
                """, unsafe_allow_html=True)
        
        with col4:
            risk_class = f"risk-{risk_level.split()[0].lower()}"
            risk_icon = "🔴" if "High" in risk_level else "🟡" if "Medium" in risk_level else "🟢"
            
            st.markdown(f"""
            <div class="metric-card">
            <h4>⚠️ Risk Assessment</h4>
            <h2 class="{risk_class}">{risk_icon} {risk_level}</h2>
            <p>Volatility: {volatility:.1f}%</p>
            </div>
            """, unsafe_allow_html=True)
        
        # Charts section
        st.markdown("---")
        
        chart_col1, chart_col2 = st.columns(2)
        
        with chart_col1:
            st.subheader("📈 Historical Price Trend")
            price_chart = self.create_price_chart(data, selected_commodity, selected_state)
            if price_chart:
                st.plotly_chart(price_chart, use_container_width=True)
            else:
                st.info("No historical data available for chart")
        
        with chart_col2:
            st.subheader("🔮 Price Forecast")
            if forecast_data is not None and not forecast_data.empty:
                forecast_chart = self.create_forecast_chart(predictions, selected_commodity, selected_state)
                if forecast_chart:
                    st.plotly_chart(forecast_chart, use_container_width=True)
                else:
                    st.info("Generating forecast chart...")
            else:
                st.info("No forecast data available")
        
        # Market overview table
        st.markdown("---")
        st.subheader("🏪 Market Overview")
        
        # Create summary table
        summary_data = []
        for commodity in available_commodities[:5]:  # Top 5 commodities
            for state in available_states[:3]:  # Top 3 states
                commodity_state_data = data[
                    (data['commodity'] == commodity) & 
                    (data['state'] == state)
                ]
                
                if not commodity_state_data.empty:
                    current_p = commodity_state_data[price_col].iloc[-1]
                    avg_p = commodity_state_data[price_col].mean()
                    risk, vol = self.calculate_risk_assessment(data, commodity, state)
                    
                    summary_data.append({
                        'Commodity': commodity,
                        'State': state,
                        'Current Price (₹)': f"₹{current_p:.0f}",
                        'Average Price (₹)': f"₹{avg_p:.0f}",
                        'Risk Level': risk,
                        'Volatility (%)': f"{vol:.1f}%"
                    })
        
        if summary_data:
            summary_df = pd.DataFrame(summary_data)
            st.dataframe(summary_df, use_container_width=True)
        
        # Auto-refresh mechanism
        if auto_refresh:
            time.sleep(1)  # Small delay
            st.rerun()

def main():
    """Main function to run the dashboard"""
    dashboard = AgriDashboard()
    dashboard.render_dashboard()

if __name__ == "__main__":
    main()