#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════
# SecureVault — Development Server with Mock Services Setup
# ═══════════════════════════════════════════════════════════════

set -e

echo ""
echo "[==== SecureVault Development Setup ====]"
echo ""

# Check if venv exists
if [ ! -d venv ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Set development environment
export FLASK_ENV=development
export FLASK_DEBUG=True

echo ""
echo "[==== Configuration ====]"
echo "FLASK_ENV: $FLASK_ENV"
echo "FLASK_DEBUG: $FLASK_DEBUG"
echo "Database: Mock MongoDB (in-memory)"
echo "Cache: Mock Redis (in-memory)"
echo ""
echo "[✓] Starting SecureVault Development Server..."
echo "[i] App will run at http://localhost:5000"
echo "[i] Debug endpoint available: /api/debug/get-otp"
echo ""

# Run Flask development server
python run.py
