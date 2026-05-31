#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════
# SecureVault — Development Server with Mock Services Setup (Windows)
# ═══════════════════════════════════════════════════════════════

@echo off
setlocal enabledelayedexpansion

echo.
echo [==== SecureVault Development Setup ====]
echo.

REM Check if venv exists
if not exist venv (
    echo Creating Python virtual environment...
    python -m venv venv
)

REM Activate venv
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing Python dependencies...
pip install -r requirements.txt

REM Set development environment
set FLASK_ENV=development
set FLASK_DEBUG=True

echo.
echo [==== Configuration ====]
echo FLASK_ENV: %FLASK_ENV%
echo FLASK_DEBUG: %FLASK_DEBUG%
echo Database: Mock MongoDB IIn-memory^)
echo Cache: Mock Redis IIn-memory^)
echo.
echo [+] Starting SecureVault Development Server...
echo [i] App will run at http://localhost:5000
echo [i] Debug endpoint available: /api/debug/get-otp
echo.

REM Run Flask development server
python run.py

pause
