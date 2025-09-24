#!/bin/bash

# Reversi Simulator Web UI Startup Script

echo "🎯 Starting Reversi Simulator Web UI..."
echo "======================================="

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    source venv/bin/activate
    echo "Installing Flask..."
    pip install flask
else
    source venv/bin/activate
fi

echo "Starting Flask web server..."
echo "Open your browser and navigate to: http://127.0.0.1:5000"
echo "Press Ctrl+C to stop the server"
echo "======================================="

# Run the Flask app
python3 app.py