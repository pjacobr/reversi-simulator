#!/bin/bash

# Reversi Pro Development Server Starter
# This script starts the development server with auto-reload

cd "$(dirname "$0")"

echo "🎯 Starting Reversi Pro Development Server"
echo "=========================================="

# Check if virtual environment exists
if [ ! -f "venv/bin/python3" ]; then
    echo "⚠️  Virtual environment not found!"
    echo "   Run: python3 -m venv venv && ./venv/bin/pip install -r requirements.txt"
    exit 1
fi

# Kill any existing server processes
echo "🔍 Checking for existing server processes..."
pkill -f "python3.*app.py" 2>/dev/null || true
pkill -f "python3.*dev_server.py" 2>/dev/null || true

# Start development server with auto-reload
echo "🚀 Starting development server with auto-reload..."
./venv/bin/python3 dev_server.py