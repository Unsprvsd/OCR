import gspread
from oauth2client.service_account import ServiceAccountCredentials
from sqlalchemy.orm import Session
from app.models.expense import Expense, ExpenseItem
import os
import json

SCOPE = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

CREDENTIALS_FILE = "credentials.json"
SHEET_NAME = "Financial Tracker"

def get_client():
    if not os.path.exists(CREDENTIALS_FILE):
        return None
    
    creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE, SCOPE)
    client = gspread.authorize(creds)
    return client

def sync_to_sheets(db: Session):
    client = get_client()
    if not client:
        print("Error: credentials.json not found.")
        return False

    try:
        # Open the spreadsheet
        try:
            sheet = client.open(SHEET_NAME)
        except gspread.SpreadsheetNotFound:
            print(f"Spreadsheet '{SHEET_NAME}' not found. Please create it and share with the service account.")
            return False

        # --- 1. Sync Expenses ---
        expenses = db.query(Expense).all()
        
        # Prepare data
        expense_header = ["ID", "Date", "Vendor", "Total", "Currency", "AI Category", "Confidence", "Invoice No"]
        expense_rows = []
        for e in expenses:
            expense_rows.append([
                e.id,
                e.date.strftime("%Y-%m-%d"),
                e.vendor_name,
                float(e.total_amount),
                e.currency,
                e.ai_category,
                e.ai_confidence,
                e.invoice_number
            ])

        try:
            ws_expenses = sheet.worksheet("Expenses")
            ws_expenses.clear()
        except gspread.WorksheetNotFound:
            ws_expenses = sheet.add_worksheet(title="Expenses", rows=100, cols=20)

        ws_expenses.append_row(expense_header)
        if expense_rows:
            ws_expenses.append_rows(expense_rows)
        
        # Format Header
        ws_expenses.format("A1:H1", {"textFormat": {"bold": True}})
        
        print(f"Synced {len(expense_rows)} expenses.")

        # --- 2. Sync Expense Items ---
        items = db.query(ExpenseItem).all()
        
        # Prepare data
        item_header = ["ID", "Expense ID", "Product", "Quantity", "Unit", "Unit Price", "Total Price", "Category"]
        item_rows = []
        for i in items:
            item_rows.append([
                i.id,
                i.expense_id,
                i.product_name,
                float(i.quantity),
                i.unit,
                float(i.unit_price) if i.unit_price else 0.0,
                float(i.total_price),
                i.item_category
            ])
            
        try:
            ws_items = sheet.worksheet("Items")
            ws_items.clear()
        except gspread.WorksheetNotFound:
            ws_items = sheet.add_worksheet(title="Items", rows=100, cols=20)
            
        ws_items.append_row(item_header)
        if item_rows:
            ws_items.append_rows(item_rows)

        # Format Header
        ws_items.format("A1:H1", {"textFormat": {"bold": True}})
        
        print(f"Synced {len(item_rows)} items.")
        return True

    except Exception as e:
        print(f"Error during sync: {e}")
        return False
