# Stock Prediction System Startup Script with Fixed Python Path
# Version: 1.0
# Date: 2026-01-10

Write-Host "=================================================="
Write-Host "    Stock Prediction System Startup"
Write-Host "    Using Python 3.13.2"
Write-Host "=================================================="
Write-Host ""

# Fixed Python path provided by user
$pythonPath = "C:\Users\啦啦啦啦啦\python-sdk\python3.13.2"
$pythonExe = "$pythonPath\python.exe"

# Check if Python exists
Write-Host "Checking Python at: $pythonExe"
if (-not (Test-Path $pythonExe)) {
    Write-Host "ERROR: Python not found at the specified path!" -ForegroundColor Red
    Write-Host "Please check if the path is correct." -ForegroundColor Yellow
    Read-Host -Prompt "Press Enter to continue..."
    exit 1
}

Write-Host "✓ Python found" -ForegroundColor Green

# Get Python version
$pythonVersion = & $pythonExe --version 2>&1 | ForEach-Object { $_.split()[1] }
Write-Host "Detected Python version: $pythonVersion"

# Create necessary directories
Write-Host "Creating project directories..."
$directories = @("data", "models", "models\saved_models", "figures", "logs")
foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
}
Write-Host "✓ Project directories created" -ForegroundColor Green

# Create virtual environment using fixed Python path
Write-Host "Creating virtual environment..."
$venvPath = "python313_venv"
if (-not (Test-Path $venvPath)) {
    & $pythonExe -m venv $venvPath
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Failed to create virtual environment!" -ForegroundColor Red
        Read-Host -Prompt "Press Enter to continue..."
        exit 1
    }
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
}

# Activate virtual environment
Write-Host "Activating virtual environment..."
$activateScript = "$venvPath\Scripts\Activate.ps1"
. $activateScript

# Upgrade pip
Write-Host "Upgrading pip..."
python -m pip install --upgrade pip

# Install dependencies
Write-Host "Installing dependencies..."
python -m pip install pandas numpy matplotlib scikit-learn seaborn psutil streamlit tushare python-dotenv

# Check .env file
Write-Host "Checking .env file..."
if (-not (Test-Path ".env")) {
    Write-Host "Creating .env file..."
    @"
# Stock Prediction System Configuration
TUSHARE_TOKEN=your_token_here
ALPHA_VANTAGE_KEY=your_key_here
"@ | Out-File ".env" -Encoding ASCII
    Write-Host "✓ .env file created" -ForegroundColor Green
    Write-Host "Please edit .env file to add your TUSHARE_TOKEN" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "==================================================" -ForegroundColor Green
Write-Host "    Dependencies installed successfully!      " -ForegroundColor Green
Write-Host "==================================================" -ForegroundColor Green
Write-Host ""
Write-Host "Starting Stock Prediction System..."
Write-Host "Access URL: http://localhost:8501" -ForegroundColor Yellow
Write-Host "Press Ctrl+C to stop the application" -ForegroundColor Yellow
Write-Host ""

# Start Streamlit
python -m streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0

# Handle exit
if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "ERROR: Streamlit application failed to start!" -ForegroundColor Red
    Write-Host "Possible reasons: " -ForegroundColor Yellow
    Write-Host "1. Port 8501 is already in use" -ForegroundColor Yellow
    Write-Host "2. Streamlit not properly installed" -ForegroundColor Yellow
    Write-Host "3. Issues with streamlit_app.py" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Application stopped running" -ForegroundColor Yellow
Read-Host -Prompt "Press Enter to continue..."
