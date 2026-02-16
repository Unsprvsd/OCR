import sys
import os
from app.db.base import SessionLocal
from app.services.sheets_sync import sync_to_sheets

# Ensure app modules are found
sys.path.append(os.getcwd())

def main():
    print("Starting Google Sheets Sync...")
    
    db = SessionLocal()
    try:
        success = sync_to_sheets(db)
        if success:
            print("\nSync Complete! Check your 'Financial Tracker' Google Sheet.")
        else:
            print("\nSync Failed. Check error messages above.")
    finally:
        db.close()

if __name__ == "__main__":
    main()
