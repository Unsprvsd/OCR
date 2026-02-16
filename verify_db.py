import sys
import os
from datetime import datetime

# Add the current directory to sys.path so we can import app modules
sys.path.append(os.getcwd())

from app.db.base import init_db, SessionLocal
from app.services.expense_service import create_expense, get_expenses

def main():
    print("Initializing Database...")
    init_db()
    print("Database initialized.")

    db = SessionLocal()
    
    # 1. Create a sample expense with items
    print("\nInserting sample expense...")
    sample_expense = {
        "vendor_name": "Migros Market",
        "date": datetime(2026, 1, 1),
        "total_amount": 3213.0,
        "currency": "TRY",
        "raw_text": "MIGROS ... 3213 TL",
        "parsed_json": {"vendor": "Migros", "total": 3213},
        "ai_category": "Groceries",
        "ai_confidence": 0.95,
        "items": [
            {
                "product_name": "Elma",
                "quantity": 1,
                "unit": "kg",
                "unit_price": 50.0,
                "total_price": 50.0,
                "item_category": "Fruit"
            },
            {
                "product_name": "Sogan",
                "quantity": 2,
                "unit": "kg",
                "unit_price": 50.0,
                "total_price": 100.0,
                "item_category": "Vegetable"
            }
        ]
    }

    try:
        expense = create_expense(db, sample_expense)
        print(f"Expense created with ID: {expense.id}")
        
        # 2. Verify Data
        print("\nVerifying data...")
        expenses = get_expenses(db)
        for e in expenses:
            print(f"Expense: {e.vendor_name} - {e.total_amount} {e.currency}")
            for item in e.items:
                print(f"  - Item: {item.product_name} ({item.quantity} {item.unit}) = {item.total_price}")
                
        print("\nVerification Successful!")
        
    except Exception as e:
        print(f"\nVerification Failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    main()
