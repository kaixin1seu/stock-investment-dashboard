#!/usr/bin/env python3
# Stock Prediction System Startup Script with Fixed Python Path
# Version: 1.0
# Date: 2026-01-10

import os
import sys
import subprocess
import time

# Fixed Python path provided by user
PYTHON_PATH = "C:\\Users\\啦啦啦啦啦\\python-sdk\\python3.13.2"
PYTHON_EXE = os.path.join(PYTHON_PATH, "python.exe")


def print_header():
    """Print the script header"""
    print("=" * 50)
    print("    Stock Prediction System Startup")
    print("    Using Python 3.13.2")
    print("=" * 50)
    print()


def check_python_exists():
    """Check if Python exists at the specified path"""
    print(f"Checking Python at: {PYTHON_EXE}")
    if not os.path.exists(PYTHON_EXE):
        print("ERROR: Python not found at the specified path!")
        print("Please check if the path is correct.")
        input("Press Enter to continue...")
        sys.exit(1)
    print("✓ Python found")


def get_python_version():
    """Get Python version"""
    result = subprocess.run([PYTHON_EXE, "--version"], 
                          capture_output=True, text=True)
    if result.returncode == 0:
        version = result.stdout.strip().split()[1]
        print(f"Detected Python version: {version}")
    else:
        print("ERROR: Failed to get Python version!")
        input("Press Enter to continue...")
        sys.exit(1)


def create_directories():
    """Create necessary project directories"""
    print("Creating project directories...")
    directories = ["data", "models", "models\\saved_models", "figures", "logs"]
    for directory in directories:
        if not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
    print("✓ Project directories created")


def create_virtual_environment():
    """Create virtual environment using fixed Python path"""
    print("Creating virtual environment...")
    venv_path = "python313_venv"
    if not os.path.exists(venv_path):
        result = subprocess.run([PYTHON_EXE, "-m", "venv", venv_path], 
                              capture_output=True, text=True)
        if result.returncode != 0:
            print("ERROR: Failed to create virtual environment!")
            print(f"Error details: {result.stderr}")
            input("Press Enter to continue...")
            sys.exit(1)
        print("✓ Virtual environment created")
    else:
        print("✓ Virtual environment already exists")
    return venv_path


def install_dependencies(venv_path):
    """Install dependencies in the virtual environment"""
    # Get virtual environment Python
    venv_python = os.path.join(venv_path, "Scripts", "python.exe")
    
    print("Upgrading pip...")
    subprocess.run([venv_python, "-m", "pip", "install", "--upgrade", "pip"], 
                  check=True)
    
    print("Installing dependencies...")
    
    # Use domestic mirror for faster downloads
    mirror_args = ["-i", "https://mirrors.aliyun.com/pypi/simple/", "--trusted-host", "mirrors.aliyun.com"]
    
    # Install dependencies in smaller batches, starting with smaller packages
    small_packages = ["python-dotenv", "psutil", "tushare"]
    medium_packages = ["pandas", "numpy", "seaborn"]
    large_packages = ["matplotlib", "scikit-learn"]
    
    all_packages = small_packages + medium_packages + large_packages + ["streamlit"]
    
    for package in all_packages:
        print(f"Installing {package}...")
        # Use longer timeout for each package
        subprocess.run(
            [venv_python, "-m", "pip", "install", package] + mirror_args + ["--timeout", "60"],
            check=True
        )
    
    print("✓ Dependencies installed successfully")
    return venv_python


def create_env_file():
    """Create .env file if it doesn't exist"""
    print("Checking .env file...")
    if not os.path.exists(".env"):
        print("Creating .env file...")
        with open(".env", "w") as f:
            f.write("# Stock Prediction System Configuration\n")
            f.write("TUSHARE_TOKEN=your_token_here\n")
            f.write("ALPHA_VANTAGE_KEY=your_key_here\n")
        print("✓ .env file created")
        print("Please edit .env file to add your TUSHARE_TOKEN")
    else:
        print("✓ .env file already exists")


def start_streamlit(venv_python):
    """Start Streamlit application"""
    print("\n" + "=" * 50)
    print("    Dependencies installed successfully!      ")
    print("=" * 50)
    print()
    print("Starting Stock Prediction System...")
    print("Access URL: http://localhost:8501")
    print("Press Ctrl+C to stop the application")
    print()
    
    # Start Streamlit
    try:
        subprocess.run([venv_python, "-m", "streamlit", "run", 
                      "streamlit_app.py", "--server.port", "8501", 
                      "--server.address", "0.0.0.0"], 
                      check=True)
    except KeyboardInterrupt:
        print("\nStreamlit application stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"\nERROR: Streamlit application failed to start! Error code: {e.returncode}")
        print("Possible reasons:")
        print("1. Port 8501 is already in use")
        print("2. Streamlit not properly installed")
        print("3. Issues with streamlit_app.py")
    except Exception as e:
        print(f"\nERROR: Unexpected error: {e}")


def main():
    """Main function"""
    try:
        print_header()
        check_python_exists()
        get_python_version()
        create_directories()
        venv_path = create_virtual_environment()
        venv_python = install_dependencies(venv_path)
        create_env_file()
        start_streamlit(venv_python)
        print("\nApplication stopped running")
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
    except Exception as e:
        print(f"\nERROR: Unexpected error occurred: {e}")
    finally:
        input("Press Enter to exit...")


if __name__ == "__main__":
    main()
