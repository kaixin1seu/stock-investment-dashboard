#!/usr/bin/env python3
# Simplest possible Streamlit runner
# Version: 1.0
# Date: 2026-01-10

import subprocess

# Just run Streamlit directly
subprocess.run(
    [
        "python313_venv\Scripts\python.exe",
        "-m", "streamlit", 
        "run", "streamlit_app.py",
        "--server.port", "8501",
        "--server.address", "0.0.0.0"
    ],
    check=True
)
