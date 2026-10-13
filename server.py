import os
import sys
import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
import urllib.parse

# Ensure Billing_App directory is in python path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from config import INVOICES_DIR, BASE_DIR
from pdf_gen import generate_pdf_invoice
from tracker import save_invoice_number

PORT = 5001


class BillingAppHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        if parsed_url.path == "/api/generate-invoice":
            content_length = int(self.headers.get("Content-Length", 0))
            post_data = self.rfile.read(content_length)

            try:
                payload = json.loads(post_data.decode("utf-8"))
                inv_no_str = str(payload.get("invoiceNumber", "1")).strip()
                date_str = str(payload.get("invoiceDate", "")).strip()

                # Reformat YYYY-MM-DD to DD/MM/YYYY if needed
                if "-" in date_str and len(date_str.split("-")[0]) == 4:
                    parts = date_str.split("-")
                    date_display = f"{parts[2]}/{parts[1]}/{parts[0]}"
                else:
                    date_display = date_str

                customer_raw = payload.get("customer", {})
                customer_data = {
                    "trade_name": customer_raw.get("tradeName", customer_raw.get("alias", "")),
                    "gstin": customer_raw.get("gstin", ""),
                    "address": customer_raw.get("address", "")
                }

                raw_items = payload.get("items", [])
                items = []
                for idx, it in enumerate(raw_items, 1):
                    items.append({
                        "sr_no": idx,
                        "description": it.get("description", f"Good {idx}"),
                        "hsn_sac": it.get("hsn_sac", "5407"),
                        "qty": float(it.get("qty", 0.0)),
                        "rate": float(it.get("rate", 15.25)),
                        "discount": it.get("discount", ""),
                        "taxable_value": float(it.get("taxableValue", it.get("taxable_value", 0.0)))
                    })

                summary_raw = payload.get("summary", {})
                summary = {
                    "total_before_tax": float(summary_raw.get("totalBeforeTax", 0.0)),
                    "cgst_amount": float(summary_raw.get("cgstAmount", 0.0)),
                    "sgst_amount": float(summary_raw.get("sgstAmount", 0.0)),
                    "igst_amount": float(summary_raw.get("igstAmount", 0.0)),
                    "taxable_amount": float(summary_raw.get("taxableAmount", summary_raw.get("totalBeforeTax", 0.0) + summary_raw.get("cgstAmount", 0.0) + summary_raw.get("sgstAmount", 0.0))),
                    "round_off": float(summary_raw.get("roundOff", 0.0)),
                    "net_after_tax": float(summary_raw.get("netAmount", 0.0))
                }

                safe_inv = "".join(c if c.isalnum() else "_" for c in inv_no_str)
                safe_date = date_display.replace("/", "_").replace("-", "_")
                filename = f"Invoice_{safe_inv}_Sell_{safe_date}.pdf"
                filepath = os.path.join(INVOICES_DIR, filename)

                generate_pdf_invoice(
                    filepath,
                    inv_no_str,
                    date_display,
                    customer_data,
                    items,
                    summary
                )

                if inv_no_str.isdigit():
                    save_invoice_number(int(inv_no_str))

                with open(filepath, "rb") as f:
                    pdf_bytes = f.read()

                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(pdf_bytes)))
                self.end_headers()
                self.wfile.write(pdf_bytes)
                return

            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
                return

        self.send_response(404)
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def run_server(port=PORT):
    server_address = ("", port)
    httpd = HTTPServer(server_address, BillingAppHandler)
    print(f"Billing App Web Server running on http://localhost:{port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    run_server(port)
