import os

# Base directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
INVOICES_DIR = os.path.join(BASE_DIR, "invoices")
TRACKER_FILE = os.path.join(BASE_DIR, "invoice_tracker.json")

# Ensure output directories exist
os.makedirs(INVOICES_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

# Image Asset Paths
STAMP_ORIG_PATH = os.path.join(ASSETS_DIR, "stamp_orig.png")
SIGNATURE_ORIG_PATH = os.path.join(ASSETS_DIR, "signature_orig.png")
STAMP_SIGNATURE_PATH = os.path.join(ASSETS_DIR, "stamp_signature.png")

# Embedded Seller Info
SELLER_INFO = {
    "company_name": "JS TEXTILE",
    "proprietor": "Akhtar Hossain Mondal",
    "address": "VILL.- SOUTH KOLORAH, P.O-KOLORAH, P.S-DOMJUR, DIST.- HOWRAH-711411 (W.B.)",
    "mobile": "9836860042",
    "gstin": "19ATAPM2077J1ZH",
    "state": "West Bengal",
    "state_code": "19"
}

# Embedded Bank Details
BANK_DETAILS = {
    "bank_name": "STATE BANK OF INDIA",
    "account_no": "44279313225",
    "ifsc_code": "SBIN0010093"
}

# ==============================================================================
# FEATURE TOGGLE: Dynamic Spreadsheets vs Static In-Code Data
# Set to True in the future to turn dynamic spreadsheet integration back on.
# ==============================================================================
USE_DYNAMIC_SPREADSHEETS = False

# Static Customer Data
STATIC_CUSTOMERS = {
    "Israil Kaku": {
        "trade_name": "SAMRAT AJMIRA DRESSES",
        "gstin": "19DYKPM7087N1ZA",
        "address": "X, VILL SANKRAIL RAMCHANDRAPUR MALLICK PARA, P O SANKRAIL, Howrah, West Bengal, 711313"
    },
    "SUNTRACK": {
        "trade_name": "SUN TRUCK",
        "gstin": "19IMNPB6050E1ZZ",
        "address": "DAG NO 6153,6154, KHATIAN NO 3825, JL NO 051, PURBA SARDAR PARA, Munshidanga, Bankra, Howrah, West Bengal, 711403"
    },
    "PITAREX": {
        "trade_name": "PITAREX",
        "gstin": "19DVIPS0058C1ZI",
        "address": "GR FL, KHATIAN NO 3825, DAG NO 6153,6154 JL NO 051, MOUZA-NIBRA-PAR, N/A, BANKRA, DOMJUR, Bankra, Howrah, West Bengal, 711403"
    },
    "SAHANUR": {
        "trade_name": "S SAMAIRA GARMENTS",
        "gstin": "19FNOPS5829F1Z7",
        "address": "BANKRA MUNSHIDANGA PURBA SARDAR PARA,West Bank Medico,Munshidanga,Bankra,Howrah,West Bengal, 711403"
    }
}

# Static Goods Data with fixed Rates (15.25 for all initial goods)
STATIC_GOODS = {
    "White Ultra": {"rate": 15.25, "hsn_sac": "5407"},
    "Off White Ultra": {"rate": 15.25, "hsn_sac": "5407"},
    "Sea Green Ultra": {"rate": 15.25, "hsn_sac": "5407"},
    "Pink Ultra": {"rate": 15.25, "hsn_sac": "5407"},
    "Peach Ultra": {"rate": 15.25, "hsn_sac": "5407"},
    "Yellow Ultra": {"rate": 15.25, "hsn_sac": "5407"},
    "Gold Ultra": {"rate": 15.25, "hsn_sac": "5407"},
}

from data_manager import (
    load_customers, load_goods, DATA_DIR,
    CUSTOMERS_XLSX, CUSTOMERS_CSV, GOODS_XLSX, GOODS_CSV
)

def get_customers(dynamic=None):
    use_dyn = USE_DYNAMIC_SPREADSHEETS if dynamic is None else dynamic
    if use_dyn:
        return load_customers()
    return dict(STATIC_CUSTOMERS)

def get_goods(dynamic=None):
    use_dyn = USE_DYNAMIC_SPREADSHEETS if dynamic is None else dynamic
    if use_dyn:
        return load_goods()
    return dict(STATIC_GOODS)

# Active Customer and Goods mappings (Static by default)
CUSTOMERS = get_customers()
GOODS_DICT = get_goods()
GOODS_LIST = list(GOODS_DICT.keys())

# Terms of Delivery Text
TERMS_OF_DELIVERY = (
    "Inspection & Claims: Goods must be verified upon delivery. Any claims regarding meterage or defects "
    "must be raised within 7 days and before the fabric is cut or processed.\n"
    "Transit Risk: All deliveries are Ex-Warehouse; the risk of transit damage or loss passes to the buyer "
    "once the consignment is handed over to the carrier."
)

# Invoice Declaration
DECLARATION_TEXT = (
    "We declare that this invoice shows the actual price of the goods described "
    "and that all particulars are true and correct."
)
