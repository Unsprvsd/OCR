from datetime import datetime
from sqlalchemy.orm import Session
from app.models.expense import Expense, ExpenseItem
from app.models.analytics import MonthlySummary
from app.db.base import engine, Base

def create_tables():
    Base.metadata.create_all(bind=engine)

def create_expense(db: Session, data: dict):
    """
    Creates an Expense and its related ExpenseItems from a dictionary.
    Exepcted `data` format:
    {
        "vendor_name": "Migros",
        "date": datetime_obj,
        "total_amount": 100.0,
        "items": [
            {"product_name": "Apple", "total_price": 10.0, ...},
            ...
        ],
        ...
    }
    """
    # Extract items to process separately
    items_data = data.pop("items", [])
    
    # Create Expense
    expense = Expense(**data)
    db.add(expense)
    db.flush() # Flush to get the expense.id

    # Create Items
    for item in items_data:
        item["expense_id"] = expense.id
        db_item = ExpenseItem(**item)
        db.add(db_item)
    
    db.commit()
    db.refresh(expense)

    # Auto-sync to Google Sheets
    try:
        from app.services.sheets_sync import sync_to_sheets
        print("Triggering auto-sync to Google Sheets...")
        sync_to_sheets(db)
    except Exception as e:
        print(f"Auto-sync failed: {e}")

    return expense

def get_expenses(db: Session, skip: int = 0, limit: int = 100):
    return db.query(Expense).offset(skip).limit(limit).all()
