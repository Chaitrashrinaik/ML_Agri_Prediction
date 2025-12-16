#!/usr/bin/env python3
"""
Agricultural Price Dashboard Launcher
====================================

This script launches the real-time agricultural price dashboard.

Usage:
    python run_dashboard.py

Features:
- Real-time price monitoring
- 15-day forecasts
- Risk assessment
- Interactive charts
- Automated data updates
"""

import os
import sys
import subprocess
from pathlib import Path

def check_dependencies():
    """Check if required packages are installed"""
    required_packages = [
        'streamlit', 'plotly', 'pandas', 'numpy', 
        'requests', 'scikit-learn'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Missing required packages:")
        for package in missing_packages:
            print(f"   - {package}")
        print("\n📦 Install missing packages with:")
        print("   pip install -r dashboard/requirements.txt")
        return False
    
    return True

def check_api_key():
    """Check if API key is set"""
    api_key = os.getenv("DATA_GOV_API_KEY")
    if not api_key:
        print("⚠️  Warning: DATA_GOV_API_KEY environment variable not set")
        print("   The dashboard will work with cached data only")
        print("\n🔑 To set your API key:")
        print("   Windows: set DATA_GOV_API_KEY=your_api_key_here")
        print("   Linux/Mac: export DATA_GOV_API_KEY=your_api_key_here")
        return False
    else:
        print(f"✅ API Key configured: {api_key[:20]}...")
        return True

def main():
    """Main function to launch the dashboard"""
    print("🌾 Agricultural Price Dashboard Launcher")
    print("=" * 50)
    
    # Check dependencies
    print("📦 Checking dependencies...")
    if not check_dependencies():
        sys.exit(1)
    print("✅ All dependencies installed")
    
    # Check API key
    print("\n🔑 Checking API configuration...")
    api_key_ok = check_api_key()
    
    # Get dashboard path
    dashboard_path = Path(__file__).parent / "dashboard" / "app.py"
    
    if not dashboard_path.exists():
        print(f"❌ Dashboard file not found: {dashboard_path}")
        sys.exit(1)
    
    print(f"\n🚀 Starting dashboard...")
    print(f"📍 Dashboard location: {dashboard_path}")
    print("\n" + "="*50)
    print("🌐 Dashboard will open in your browser")
    print("🔄 Data updates every 30 minutes automatically")
    print("⏹️  Press Ctrl+C to stop the dashboard")
    print("="*50)
    
    try:
        # Launch Streamlit dashboard
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", 
            str(dashboard_path),
            "--server.port", "8501",
            "--server.address", "localhost",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\n\n👋 Dashboard stopped by user")
    except Exception as e:
        print(f"\n❌ Error launching dashboard: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()