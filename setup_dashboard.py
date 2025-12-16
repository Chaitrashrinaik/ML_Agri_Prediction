#!/usr/bin/env python3
"""
Agricultural Price Dashboard Setup Script
========================================

This script sets up the complete real-time agricultural price monitoring system.

Features:
- Installs all dependencies
- Sets up the dashboard
- Configures automation
- Validates API connection
- Provides usage instructions
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def print_header():
    """Print setup header"""
    print("🌾" * 20)
    print("🌾 AGRICULTURAL PRICE DASHBOARD SETUP")
    print("🌾" * 20)
    print()

def check_python_version():
    """Check Python version compatibility"""
    print("🐍 Checking Python version...")
    
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ required")
        print(f"   Current version: {sys.version}")
        return False
    
    print(f"✅ Python {sys.version.split()[0]} - Compatible")
    return True

def install_dependencies():
    """Install required packages"""
    print("\n📦 Installing dependencies...")
    
    # Main requirements
    main_requirements = [
        "pandas>=2.0.0",
        "numpy>=1.24.0", 
        "requests>=2.31.0",
        "scikit-learn>=1.3.0",
        "streamlit>=1.28.0",
        "plotly>=5.15.0",
        "schedule>=1.2.0",
        "python-dateutil>=2.8.2"
    ]
    
    try:
        for package in main_requirements:
            print(f"   Installing {package.split('>=')[0]}...")
            subprocess.check_call([
                sys.executable, "-m", "pip", "install", package
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        print("✅ All dependencies installed successfully")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def setup_directories():
    """Create necessary directories"""
    print("\n📁 Setting up directories...")
    
    directories = [
        "data/raw",
        "data/processed", 
        "models",
        "logs",
        "automation",
        "dashboard"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"   ✅ {directory}/")
    
    print("✅ Directory structure created")

def validate_api_key():
    """Validate API key configuration"""
    print("\n🔑 Checking API key configuration...")
    
    api_key = os.getenv("DATA_GOV_API_KEY")
    
    if not api_key:
        print("⚠️  API key not found in environment variables")
        print("\n🔧 To set your API key:")
        
        if platform.system() == "Windows":
            print("   set DATA_GOV_API_KEY=579b464db66ec23bdd0000018b6fa4a91b50448363abcccd5f1f13be")
        else:
            print("   export DATA_GOV_API_KEY=579b464db66ec23bdd0000018b6fa4a91b50448363abcccd5f1f13be")
        
        return False
    
    print(f"✅ API key configured: {api_key[:20]}...")
    return True

def test_api_connection():
    """Test connection to Agmarknet API"""
    print("\n🌐 Testing API connection...")
    
    try:
        import requests
        
        api_key = os.getenv("DATA_GOV_API_KEY", "")
        base_url = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
        
        params = {
            "api-key": api_key,
            "format": "json",
            "limit": 1
        }
        
        response = requests.get(base_url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            total_records = data.get("total", 0)
            print(f"✅ API connection successful")
            print(f"   Total records available: {total_records:,}")
            return True
        else:
            print(f"❌ API connection failed: HTTP {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ API connection test failed: {e}")
        return False

def create_launcher_scripts():
    """Create convenient launcher scripts"""
    print("\n🚀 Creating launcher scripts...")
    
    # Windows batch file
    if platform.system() == "Windows":
        batch_content = f"""@echo off
echo 🌾 Starting Agricultural Price Dashboard...
set DATA_GOV_API_KEY=579b464db66ec23bdd0000018b6fa4a91b50448363abcccd5f1f13be
python run_dashboard.py
pause
"""
        with open("start_dashboard.bat", "w") as f:
            f.write(batch_content)
        print("   ✅ start_dashboard.bat")
    
    # Unix shell script
    shell_content = f"""#!/bin/bash
echo "🌾 Starting Agricultural Price Dashboard..."
export DATA_GOV_API_KEY=579b464db66ec23bdd0000018b6fa4a91b50448363abcccd5f1f13be
python run_dashboard.py
"""
    with open("start_dashboard.sh", "w") as f:
        f.write(shell_content)
    
    # Make shell script executable on Unix systems
    if platform.system() != "Windows":
        os.chmod("start_dashboard.sh", 0o755)
        print("   ✅ start_dashboard.sh")

def print_usage_instructions():
    """Print usage instructions"""
    print("\n" + "="*60)
    print("🎉 SETUP COMPLETE! 🎉")
    print("="*60)
    
    print("\n🚀 HOW TO USE:")
    print("\n1️⃣  START DASHBOARD:")
    if platform.system() == "Windows":
        print("   • Double-click: start_dashboard.bat")
        print("   • Or run: python run_dashboard.py")
    else:
        print("   • Run: ./start_dashboard.sh")
        print("   • Or run: python run_dashboard.py")
    
    print("\n2️⃣  START AUTOMATION (Optional):")
    print("   python automation/scheduler.py")
    
    print("\n3️⃣  MANUAL PIPELINE:")
    print("   python main.py --full")
    
    print("\n📊 DASHBOARD FEATURES:")
    print("   ✅ Real-time crop prices")
    print("   ✅ 15-day price forecasts") 
    print("   ✅ Historical price trends")
    print("   ✅ Risk assessment")
    print("   ✅ Interactive charts")
    print("   ✅ Multi-state, multi-commodity")
    print("   ✅ Automated data updates")
    
    print("\n🌐 DASHBOARD ACCESS:")
    print("   URL: http://localhost:8501")
    print("   Auto-opens in your browser")
    
    print("\n📱 AUTOMATION FEATURES:")
    print("   ✅ Every 30 min: Data updates")
    print("   ✅ Every 6 hours: Model retraining")
    print("   ✅ Daily: Full pipeline refresh")
    print("   ✅ Price change alerts")
    print("   ✅ Daily reports")
    
    print("\n🔧 TROUBLESHOOTING:")
    print("   • Check API key is set correctly")
    print("   • Ensure internet connection")
    print("   • Check logs in automation/scheduler.log")
    
    print("\n" + "="*60)

def main():
    """Main setup function"""
    print_header()
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("\n❌ Setup failed during dependency installation")
        sys.exit(1)
    
    # Setup directories
    setup_directories()
    
    # Check API key
    api_key_ok = validate_api_key()
    
    # Test API connection (if key is available)
    if api_key_ok:
        test_api_connection()
    
    # Create launcher scripts
    create_launcher_scripts()
    
    # Print usage instructions
    print_usage_instructions()
    
    print("\n🌾 Ready to monitor agricultural prices in real-time!")

if __name__ == "__main__":
    main()