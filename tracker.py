import json
import os
from config import TRACKER_FILE

DEFAULT_START_INVOICE = 19

def get_next_invoice_number():
    """Reads the current invoice tracker and returns the next suggested invoice number."""
    if not os.path.exists(TRACKER_FILE):
        return DEFAULT_START_INVOICE
    try:
        with open(TRACKER_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            val = data.get("last_invoice_number", DEFAULT_START_INVOICE - 1)
            # Handle if stored as integer or string
            if isinstance(val, int):
                return val + 1
            elif isinstance(val, str) and val.isdigit():
                return int(val) + 1
            else:
                return DEFAULT_START_INVOICE
    except Exception:
        return DEFAULT_START_INVOICE

def save_invoice_number(val):
    """Saves the last used invoice number to invoice_tracker.json."""
    try:
        data = {"last_invoice_number": val}
        with open(TRACKER_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
        return True
    except Exception as e:
        print(f"Error saving invoice tracker: {e}")
        return False
