import os
import csv
import logging
from config import BASE_DIR

logger = logging.getLogger(__name__)

# Data folder path
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

CUSTOMERS_XLSX = os.path.join(DATA_DIR, "customers.xlsx")
CUSTOMERS_CSV = os.path.join(DATA_DIR, "customers.csv")
GOODS_XLSX = os.path.join(DATA_DIR, "goods.xlsx")
GOODS_CSV = os.path.join(DATA_DIR, "goods.csv")

# Default Customer Data
DEFAULT_CUSTOMERS = [
    {
        "customer_name": "Israil Kaku",
        "trade_name": "SAMRAT AJMIRA DRESSES",
        "gstin": "19DYKPM7087N1ZA",
        "address": "X, VILL SANKRAIL RAMCHANDRAPUR MALLICK PARA, P O SANKRAIL, Howrah, West Bengal, 711313"
    },
    {
        "customer_name": "SUNTRACK",
        "trade_name": "SUN TRUCK",
        "gstin": "19IMNPB6050E1ZZ",
        "address": "DAG NO 6153,6154, KHATIAN NO 3825, JL NO 051, PURBA SARDAR PARA, Munshidanga, Bankra, Howrah, West Bengal, 711403"
    },
    {
        "customer_name": "PITAREX",
        "trade_name": "PITAREX",
        "gstin": "19DVIPS0058C1ZI",
        "address": "GR FL, KHATIAN NO 3825, DAG NO 6153,6154 JL NO 051, MOUZA-NIBRA-PAR, N/A, BANKRA, DOMJUR, Bankra, Howrah, West Bengal, 711403"
    },
    {
        "customer_name": "SAHANUR",
        "trade_name": "S SAMAIRA GARMENTS",
        "gstin": "19FNOPS5829F1Z7",
        "address": "BANKRA MUNSHIDANGA PURBA SARDAR PARA,West Bank Medico,Munshidanga,Bankra,Howrah,West Bengal, 711403"
    }
]

# Default Goods Data with fixed Rate = 15.25
DEFAULT_GOODS = [
    {"item_name": "White Ultra", "rate": 15.25, "hsn_sac": "5407"},
    {"item_name": "Off White Ultra", "rate": 15.25, "hsn_sac": "5407"},
    {"item_name": "Sea Green Ultra", "rate": 15.25, "hsn_sac": "5407"},
    {"item_name": "Pink Ultra", "rate": 15.25, "hsn_sac": "5407"},
    {"item_name": "Peach Ultra", "rate": 15.25, "hsn_sac": "5407"},
    {"item_name": "Yellow Ultra", "rate": 15.25, "hsn_sac": "5407"},
    {"item_name": "Gold Ultra", "rate": 15.25, "hsn_sac": "5407"},
]


def ensure_spreadsheets_exist():
    """Creates default Excel (.xlsx) and CSV (.csv) spreadsheets if not present."""
    # 1. Customers CSV
    if not os.path.exists(CUSTOMERS_CSV):
        try:
            with open(CUSTOMERS_CSV, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Customer Name", "Trade Name", "GSTIN", "Address"])
                for c in DEFAULT_CUSTOMERS:
                    writer.writerow([c["customer_name"], c["trade_name"], c["gstin"], c["address"]])
        except Exception as e:
            logger.error(f"Error creating customers.csv: {e}")

    # 2. Customers Excel
    if not os.path.exists(CUSTOMERS_XLSX):
        try:
            import openpyxl
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Customers"
            ws.append(["Customer Name", "Trade Name", "GSTIN", "Address"])
            for c in DEFAULT_CUSTOMERS:
                ws.append([c["customer_name"], c["trade_name"], c["gstin"], c["address"]])
            # Set column widths
            ws.column_dimensions['A'].width = 18
            ws.column_dimensions['B'].width = 28
            ws.column_dimensions['C'].width = 20
            ws.column_dimensions['D'].width = 60
            wb.save(CUSTOMERS_XLSX)
        except Exception as e:
            logger.error(f"Error creating customers.xlsx: {e}")

    # 3. Goods CSV
    if not os.path.exists(GOODS_CSV):
        try:
            with open(GOODS_CSV, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Item Name", "Rate", "HSN_SAC"])
                for g in DEFAULT_GOODS:
                    writer.writerow([g["item_name"], g["rate"], g["hsn_sac"]])
        except Exception as e:
            logger.error(f"Error creating goods.csv: {e}")

    # 4. Goods Excel
    if not os.path.exists(GOODS_XLSX):
        try:
            import openpyxl
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Goods"
            ws.append(["Item Name", "Rate", "HSN_SAC"])
            for g in DEFAULT_GOODS:
                ws.append([g["item_name"], g["rate"], g["hsn_sac"]])
            ws.column_dimensions['A'].width = 25
            ws.column_dimensions['B'].width = 12
            ws.column_dimensions['C'].width = 12
            wb.save(GOODS_XLSX)
        except Exception as e:
            logger.error(f"Error creating goods.xlsx: {e}")


def load_customers():
    """
    Dynamically loads customer records from Excel or CSV spreadsheet.
    Returns: dict { customer_alias: { 'trade_name': ..., 'gstin': ..., 'address': ... } }
    """
    ensure_spreadsheets_exist()
    customers = {}

    # Prefer XLSX if it exists and has openpyxl, otherwise fall back to CSV
    loaded = False
    if os.path.exists(CUSTOMERS_XLSX):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(CUSTOMERS_XLSX, data_only=True)
            ws = wb.active
            rows = list(ws.iter_rows(values_only=True))
            if rows and len(rows) > 1:
                header = [str(h).strip().lower() if h is not None else "" for h in rows[0]]
                # Map headers
                name_idx = next((i for i, h in enumerate(header) if "customer" in h or "alias" in h or "name" in h), 0)
                trade_idx = next((i for i, h in enumerate(header) if "trade" in h), 1)
                gstin_idx = next((i for i, h in enumerate(header) if "gst" in h), 2)
                addr_idx = next((i for i, h in enumerate(header) if "address" in h), 3)

                for r in rows[1:]:
                    if not r or not any(r):
                        continue
                    c_name = str(r[name_idx]).strip() if name_idx < len(r) and r[name_idx] is not None else ""
                    if not c_name:
                        continue
                    trade = str(r[trade_idx]).strip() if trade_idx < len(r) and r[trade_idx] is not None else ""
                    gstin = str(r[gstin_idx]).strip() if gstin_idx < len(r) and r[gstin_idx] is not None else ""
                    addr = str(r[addr_idx]).strip() if addr_idx < len(r) and r[addr_idx] is not None else ""

                    customers[c_name] = {
                        "trade_name": trade,
                        "gstin": gstin,
                        "address": addr
                    }
                if customers:
                    loaded = True
        except Exception as e:
            logger.warning(f"Could not load customers from Excel ({e}), falling back to CSV.")

    if not loaded and os.path.exists(CUSTOMERS_CSV):
        try:
            with open(CUSTOMERS_CSV, "r", encoding="utf-8", errors="replace") as f:
                reader = csv.reader(f)
                header = next(reader, None)
                if header:
                    header = [h.strip().lower() for h in header]
                    name_idx = next((i for i, h in enumerate(header) if "customer" in h or "alias" in h or "name" in h), 0)
                    trade_idx = next((i for i, h in enumerate(header) if "trade" in h), 1)
                    gstin_idx = next((i for i, h in enumerate(header) if "gst" in h), 2)
                    addr_idx = next((i for i, h in enumerate(header) if "address" in h), 3)

                    for r in reader:
                        if not r or not any(r):
                            continue
                        c_name = r[name_idx].strip() if name_idx < len(r) else ""
                        if not c_name:
                            continue
                        trade = r[trade_idx].strip() if trade_idx < len(r) else ""
                        gstin = r[gstin_idx].strip() if gstin_idx < len(r) else ""
                        addr = r[addr_idx].strip() if addr_idx < len(r) else ""

                        customers[c_name] = {
                            "trade_name": trade,
                            "gstin": gstin,
                            "address": addr
                        }
        except Exception as e:
            logger.error(f"Error loading customers from CSV: {e}")

    # Fallback to default if empty
    if not customers:
        for c in DEFAULT_CUSTOMERS:
            customers[c["customer_name"]] = {
                "trade_name": c["trade_name"],
                "gstin": c["gstin"],
                "address": c["address"]
            }

    return customers


def load_goods():
    """
    Dynamically loads goods and their Rates from Excel or CSV spreadsheet.
    Returns: dict { item_name: { 'rate': float, 'hsn_sac': str } }
    """
    ensure_spreadsheets_exist()
    goods = {}

    loaded = False
    if os.path.exists(GOODS_XLSX):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(GOODS_XLSX, data_only=True)
            ws = wb.active
            rows = list(ws.iter_rows(values_only=True))
            if rows and len(rows) > 1:
                header = [str(h).strip().lower() if h is not None else "" for h in rows[0]]
                name_idx = next((i for i, h in enumerate(header) if "item" in h or "good" in h or "desc" in h or "name" in h), 0)
                rate_idx = next((i for i, h in enumerate(header) if "rate" in h or "price" in h), 1)
                hsn_idx = next((i for i, h in enumerate(header) if "hsn" in h or "sac" in h), 2)

                for r in rows[1:]:
                    if not r or not any(r):
                        continue
                    item_name = str(r[name_idx]).strip() if name_idx < len(r) and r[name_idx] is not None else ""
                    if not item_name:
                        continue

                    # Rate parse
                    try:
                        rate_val = float(r[rate_idx]) if rate_idx < len(r) and r[rate_idx] is not None else 15.25
                    except (ValueError, TypeError):
                        rate_val = 15.25

                    hsn_val = str(r[hsn_idx]).strip() if hsn_idx < len(r) and r[hsn_idx] is not None else "5407"

                    goods[item_name] = {
                        "rate": rate_val,
                        "hsn_sac": hsn_val
                    }
                if goods:
                    loaded = True
        except Exception as e:
            logger.warning(f"Could not load goods from Excel ({e}), falling back to CSV.")

    if not loaded and os.path.exists(GOODS_CSV):
        try:
            with open(GOODS_CSV, "r", encoding="utf-8", errors="replace") as f:
                reader = csv.reader(f)
                header = next(reader, None)
                if header:
                    header = [h.strip().lower() for h in header]
                    name_idx = next((i for i, h in enumerate(header) if "item" in h or "good" in h or "desc" in h or "name" in h), 0)
                    rate_idx = next((i for i, h in enumerate(header) if "rate" in h or "price" in h), 1)
                    hsn_idx = next((i for i, h in enumerate(header) if "hsn" in h or "sac" in h), 2)

                    for r in reader:
                        if not r or not any(r):
                            continue
                        item_name = r[name_idx].strip() if name_idx < len(r) else ""
                        if not item_name:
                            continue

                        try:
                            rate_val = float(r[rate_idx]) if rate_idx < len(r) and r[rate_idx].strip() else 15.25
                        except (ValueError, TypeError):
                            rate_val = 15.25

                        hsn_val = r[hsn_idx].strip() if hsn_idx < len(r) else "5407"

                        goods[item_name] = {
                            "rate": rate_val,
                            "hsn_sac": hsn_val
                        }
        except Exception as e:
            logger.error(f"Error loading goods from CSV: {e}")

    # Fallback if empty
    if not goods:
        for g in DEFAULT_GOODS:
            goods[g["item_name"]] = {
                "rate": g["rate"],
                "hsn_sac": g["hsn_sac"]
            }

    return goods
