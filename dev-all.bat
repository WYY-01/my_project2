@echo off
setlocal
title DocExtractor - One-Click Start

cls
echo ============================================================
echo   DocExtractor - One-Click Start
echo ============================================================
echo   Backend: http://localhost:8000 (Auto-reload enabled)
echo   Frontend: http://localhost:5173 (Vite HMR)
echo.
echo   Two windows will open for backend and frontend services.
echo   Close the window to stop the corresponding service.
echo ============================================================
echo.

REM ---------- Check Node.js installation ----------
echo [CHECK] Node.js environment...
node --version > nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js not found. Please install Node.js first.
    echo         Download: https://nodejs.org/
    pause
    exit /b 1
)
echo [OK] Node.js installed

REM ---------- Check frontend dependencies ----------
echo.
echo [CHECK] Frontend dependencies...
if not exist "%~dp0frontend\node_modules" (
    echo [!] Frontend dependencies not found, installing...
    echo     This may take a few minutes, please wait...
    start /wait "Install Frontend" /D "%~dp0frontend" cmd /c "npm install"
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install frontend dependencies.
        echo         Please check network connection and npm configuration.
        pause
        exit /b 1
    )
    echo [OK] Frontend dependencies installed
) else (
    echo [OK] Frontend dependencies exist
)

REM ---------- Check backend virtual environment ----------
echo.
echo [CHECK] Backend virtual environment...
if not exist "%~dp0backend\.venv\Scripts\python.exe" (
    echo [ERROR] Backend virtual environment not found.
    echo         Please run these commands in backend folder:
    echo         python -m venv .venv
    echo         .venv\Scripts\pip.exe install -r requirements.txt
    pause
    exit /b 1
)
echo [OK] Backend virtual environment ready

REM ---------- Start backend (development mode) ----------
echo.
echo [START] Backend service...
start "Backend - DocExtractor" /D "%~dp0backend" cmd /k "dev.bat"

REM Wait for backend to load bge model
echo [WAIT] Waiting for backend (4 seconds)...
timeout /t 4 /nobreak > nul

REM ---------- Start frontend (vite dev) ----------
echo.
echo [START] Frontend service...
start "Frontend - DocExtractor" /D "%~dp0frontend" cmd /k "npm run dev"

REM Wait for vite to be ready
echo [WAIT] Waiting for frontend (4 seconds)...
timeout /t 4 /nobreak > nul

REM Open browser
echo.
echo [OPEN] Browser...
start "" "http://localhost:5173"

echo.
echo ============================================================
echo   Startup completed!
echo ============================================================
echo   Backend: http://localhost:8000
echo   Frontend: http://localhost:5173
echo.
echo   If services don't start properly, check the popup windows.
echo   This window can be closed now.
echo ============================================================
pause

endlocal