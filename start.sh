#!/bin/bash
# Quick start script for the alumni outreach tool

echo "🎓 Cansbridge Alumni Outreach Tool"
echo "===================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Check if .env exists
if [ ! -f ".env" ]; then
    echo ""
    echo "⚠️  No .env file found!"
    echo "Please create .env file:"
    echo "  cp .env.example .env"
    echo "  # Then edit .env with your API key"
    echo ""
    read -p "Press Enter to continue anyway..."
fi

# Start the app
echo ""
echo "🚀 Starting web server..."
echo "Open your browser to: http://localhost:5000"
echo ""
python app.py
