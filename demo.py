"""
Demo runner script for Agentic Green Cloud Optimizer

Starts both FastAPI backend and Streamlit dashboard.
"""

import subprocess
import sys
import time
import threading
import signal
import os

def run_api():
    """Run the FastAPI backend."""
    print("Starting FastAPI backend on http://localhost:8000...")
    try:
        result = subprocess.run([
            sys.executable, "-m", "uvicorn",
            "api:app",
            "--host", "0.0.0.0",
            "--port", "8000",
            "--reload"
        ], capture_output=False)
        return result.returncode
    except Exception as e:
        print(f"Error starting API: {e}")
        return 1

def run_dashboard():
    """Run the Streamlit dashboard."""
    print("Starting Streamlit dashboard on http://localhost:8501...")
    time.sleep(2)  # Wait for API to start
    try:
        result = subprocess.run([
            sys.executable, "-c",
            "import streamlit.web.cli as stcli; import sys; sys.argv = ['streamlit', 'run', 'dashboard/app.py']; stcli.main()"
        ], capture_output=False)
        return result.returncode
    except Exception as e:
        print(f"Error starting dashboard: {e}")
        return 1

def main():
    """Main demo runner."""
    print("🚀 Starting Agentic Green Cloud Optimizer Demo")
    print("=" * 50)

    # Start API in background thread
    api_thread = threading.Thread(target=run_api, daemon=True)
    api_thread.start()

    # Start dashboard in background thread
    dashboard_thread = threading.Thread(target=run_dashboard, daemon=True)
    dashboard_thread.start()

    print("\n📊 Demo URLs:")
    print("   FastAPI Backend: http://localhost:8000")
    print("   Streamlit Dashboard: http://localhost:8501")
    print("   API Docs: http://localhost:8000/docs")
    print("\n🔄 Both services are starting up...")
    print("Press Ctrl+C to stop all services")

    try:
        # Keep main thread alive
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down demo...")
        sys.exit(0)

if __name__ == "__main__":
    main()