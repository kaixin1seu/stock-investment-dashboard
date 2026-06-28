@echo off
REM Stock Prediction System Startup Tool with Fixed Python Path
REM Version: 1.0
REM Date: 2026-01-10

echo ==================================================
echo    Stock Prediction System Startup
 echo    Using Python 3.13.2
echo ==================================================
echo.

REM Fixed Python path provided by user
set "PYTHON_PATH=C:\Users\啦啦啦啦啦\python-sdk\python3.13.2"
set "PYTHON_EXE=%PYTHON_PATH%\python.exe"

REM Check if Python exists
echo Checking Python at: %PYTHON_EXE%
if not exist "%PYTHON_EXE%" (
    echo ERROR: Python not found at the specified path!
    echo Please check if the path is correct.
    pause
    exit /b 1
)

echo ✓ Python found

REM Get Python version
for /f "tokens=2" %%i in ('"%PYTHON_EXE%" --version') do set PYTHON_VERSION=%%i
echo Detected Python version: %PYTHON_VERSION%

REM Create necessary directories
echo Creating project directories...
mkdir data 2>nul
mkdir models 2>nul
mkdir models\saved_models 2>nul
mkdir figures 2>nul
mkdir logs 2>nul
echo ✓ Project directories created

REM Create virtual environment using fixed Python path
echo Creating virtual environment...
if not exist python313_venv (
    "%PYTHON_EXE%" -m venv python313_venv
    if %errorlevel% neq 0 (
        echo ERROR: Failed to create virtual environment!
        pause
        exit /b 1
    )
    echo ✓ Virtual environment created
)

echo Activating virtual environment...
call python313_venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
python -m pip install pandas numpy matplotlib scikit-learn seaborn psutil streamlit tushare python-dotenv

REM Check .env file
if not exist .env (
    echo Creating .env file...
    echo # Stock Prediction System Configuration > .env
    echo TUSHARE_TOKEN=your_token_here >> .env
    echo ALPHA_VANTAGE_KEY=your_key_here >> .env
    echo ✓ .env file created
    echo Please edit .env file to add your TUSHARE_TOKEN
)

echo.
echo ==================================================
echo    Dependencies installed successfully!
echo ==================================================
echo.
echo Starting Stock Prediction System...
echo Access URL: http://localhost:8501
echo Press Ctrl+C to stop the application
echo.

REM Start Streamlit
python -m streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0

REM Pause to view errors
echo.
echo Application stopped running
pause
