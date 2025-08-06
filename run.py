"""
Run script for InsightOCR application.
This script allows you to run either the original or improved version.
"""

import sys
import os

def run_original():
    """Run the original app.py version."""
    print("🚀 Starting original InsightOCR (app.py)...")
    print("-" * 50)
    import app
    
def run_improved():
    """Run the improved main.py version."""
    print("🚀 Starting improved InsightOCR (main.py)...")
    print("-" * 50)
    import main

def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        version = sys.argv[1].lower()
        if version in ['original', 'old', 'app']:
            run_original()
        elif version in ['improved', 'new', 'main']:
            run_improved()
        else:
            print(f"Unknown version: {version}")
            print("Usage: python run.py [original|improved]")
            sys.exit(1)
    else:
        # Default to improved version
        print("No version specified, running improved version...")
        print("To run original: python run.py original")
        print("To run improved: python run.py improved")
        print()
        run_improved()

if __name__ == "__main__":
    main()
