#!/usr/bin/env python3
"""
DoorDash Restaurant Picker - Main Application Entry Point

A desktop GUI app that helps users randomly pick DoorDash-affiliated 
restaurants near an address, with persistent preferences between sessions.

Author: DoorDasher
License: MIT
"""
import sys
import os

# Ensure the app directory is in the path
APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)


def check_dependencies():
    """Check if required dependencies are installed."""
    missing = []
    
    try:
        import customtkinter
    except ImportError:
        missing.append("customtkinter")
    
    try:
        import geopy
    except ImportError:
        missing.append("geopy")
    
    if missing:
        print("=" * 50)
        print("Missing required dependencies!")
        print("Please install them with:")
        print(f"  pip install {' '.join(missing)}")
        print("=" * 50)
        return False
    
    return True


def main():
    """Main application entry point."""
    # Check dependencies
    if not check_dependencies():
        input("Press Enter to exit...")
        sys.exit(1)
    
    # Import after dependency check
    from persistence import PersistenceManager
    from ui_main import MainWindow
    
    # Initialize persistence
    db_path = os.path.join(APP_DIR, "doordasher.db")
    persistence = PersistenceManager(db_path)
    
    # Ensure sample data directory exists
    sample_dir = os.path.join(APP_DIR, "sample_data")
    if not os.path.exists(sample_dir):
        os.makedirs(sample_dir)
    
    # Create and run the main window
    app = MainWindow(persistence)
    app.mainloop()


if __name__ == "__main__":
    main()
