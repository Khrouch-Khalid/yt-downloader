@echo off
title YouTube Downloader
color 0A

echo ==========================================
echo   YouTube Playlist Downloader
echo ==========================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python from https://python.org
    pause
    exit /b 1
)

:: Install yt-dlp if missing
echo [1/3] Checking yt-dlp...
python -c "import yt_dlp" >nul 2>&1
if errorlevel 1 (
    echo Installing yt-dlp...
    python -m pip install yt-dlp
)

:: Check ffmpeg
echo [2/3] Checking ffmpeg...
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo.
    echo [!] ffmpeg not found. Trying to install via winget...
    winget install --id Gyan.FFmpeg -e --silent >nul 2>&1
    if errorlevel 1 (
        echo.
        echo [!] Could not auto-install ffmpeg.
        echo     For best quality, install it manually:
        echo     1. Go to https://www.gyan.dev/ffmpeg/builds/
        echo     2. Download ffmpeg-release-essentials.zip
        echo     3. Extract and add the \bin folder to your PATH
        echo.
        echo     The app will still work but quality may be limited.
        echo.
    ) else (
        echo ffmpeg installed successfully!
    )
) else (
    echo ffmpeg OK!
)

echo [3/3] Starting server...
echo.
echo The app will open in your browser automatically.
echo Press Ctrl+C in this window to stop the server.
echo.

python server.py

pause
