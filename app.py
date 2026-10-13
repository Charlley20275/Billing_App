import os
import sys
import json
import subprocess
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from tkcalendar import Calendar

from config import (
    SELLER_INFO, INVOICES_DIR, BASE_DIR, DATA_DIR,
    USE_DYNAMIC_SPREADSHEETS, get_customers, get_goods,
    STATIC_CUSTOMERS, STATIC_GOODS
)
from tracker import get_next_invoice_number, save_invoice_number
from calc import calculate_from_items, calculate_reverse_quantity, distribute_target_to_items
from pdf_gen import generate_pdf_invoice
from data_manager import load_customers, load_goods, CUSTOMERS_XLSX, GOODS_XLSX

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


class DatePickerWindow(ctk.CTkToplevel):
    """Popup window for selecting a date visually from a calendar widget."""
    def __init__(self, parent, target_entry):
        super().__init__(parent)
        self.title("Select Invoice Date")
        self.geometry("320x360")
        self.resizable(False, False)
        self.target_entry = target_entry

        # Modal setup
        self.transient(parent)
        self.grab_set()

        today = datetime.now()
        year, month, day = today.year, today.month, today.day
        current_val = target_entry.get().strip()
        if current_val:
            try:
                parsed = datetime.strptime(current_val, "%d/%m/%Y")
                year, month, day = parsed.year, parsed.month, parsed.day
            except ValueError:
                pass

        label = ctk.CTkLabel(self, text="Select Invoice Date", font=ctk.CTkFont(size=15, weight="bold"))
        label.pack(pady=(12, 5))

        self.cal = Calendar(
            self,
            selectmode='day',
            year=year,
            month=month,
            day=day,
            date_pattern='dd/mm/yyyy',
            background='#0D3B66',
            foreground='white',
            headersbackground='#1A2530',
            headersforeground='white',
            selectbackground='#2575FC',
            selectforeground='white',
            normalbackground='#F4F6F7',
            normalforeground='black',
            weekendbackground='#EAECEE',
            weekendforeground='black'
        )
        self.cal.pack(pady=10, padx=15, fill="both", expand=True)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=(5, 12))

        select_btn = ctk.CTkButton(
            btn_frame,
            text="Confirm Selection",
            fg_color="#0D3B66",
            hover_color="#1A2530",
            width=140,
            command=self.confirm_date
        )
        select_btn.pack(side="left", padx=5)

        cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Cancel",
            fg_color="#6c757d",
            hover_color="#5a6268",
            width=100,
            command=self.destroy
        )
        cancel_btn.pack(side="left", padx=5)

    def confirm_date(self):
        selected_date = self.cal.get_date()
        self.target_entry.delete(0, tk.END)
        self.target_entry.insert(0, selected_date)
        self.destroy()


class BillingAppGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("JS TEXTILE - Billing & GST Invoice Generator")
        self.geometry("1060x860")
        self.minsize(980, 780)

        # Customer & Goods Data (Static in-code by default, dynamic if enabled in config)
        self.customers_data = get_customers()
        self.goods_data = get_goods()

        # State Variables
        self.suggested_inv_num = get_next_invoice_number()
        self.last_generated_pdf = None
        self.session_history = []
        self._target_amount_val = None

        # Build UI Components
        self.create_header()
        self.create_main_content()
        self.create_history_section()

        # Set default values for goods rows
        self.set_default_item_inputs()
        
        # Initial customer card setup
        if self.customers_data:
            first_cust = list(self.customers_data.keys())[0]
            self.cust_dropdown.set(first_cust)
            self.on_customer_change(first_cust)

        # Initial live preview calculation
        self.update_estimated_preview()

    def create_header(self):
        """Top Header Banner with branding, spreadsheet tools, and appearance toggle."""
        header_frame = ctk.CTkFrame(self, corner_radius=10, fg_color=("#0D3B66", "#112233"))
        header_frame.pack(fill="x", padx=15, pady=(12, 6))

        title_box = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_box.pack(side="left", padx=20, pady=10)

        app_title = ctk.CTkLabel(
            title_box,
            text="JS TEXTILE",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="white"
        )
        app_title.pack(anchor="w")

        subtitle_text = "GST Invoice Generator & Desktop Billing App"
        if USE_DYNAMIC_SPREADSHEETS:
            subtitle_text += " (Dynamic Spreadsheets)"

        app_sub = ctk.CTkLabel(
            title_box,
            text=subtitle_text,
            font=ctk.CTkFont(size=12),
            text_color="#B0C4DE"
        )
        app_sub.pack(anchor="w")

        right_box = ctk.CTkFrame(header_frame, fg_color="transparent")
        right_box.pack(side="right", padx=15, pady=10)

        self.mode_switch = ctk.CTkSwitch(
            right_box,
            text="Dark Mode",
            command=self.toggle_mode,
            text_color="white",
            font=ctk.CTkFont(size=12)
        )
        self.mode_switch.pack(side="right", padx=10)
        if ctk.get_appearance_mode() == "Dark":
            self.mode_switch.select()

        # Spreadsheet Quick Actions in Header (shown when dynamic spreadsheets are enabled)
        if USE_DYNAMIC_SPREADSHEETS:
            open_sheets_btn = ctk.CTkButton(
                right_box,
                text="📂 Open Sheets",
                width=110,
                fg_color="#1E3D59",
                hover_color="#17252A",
                text_color="#E0E0E0",
                font=ctk.CTkFont(size=11),
                command=self.open_spreadsheets_folder
            )
            open_sheets_btn.pack(side="right", padx=6)

            reload_btn = ctk.CTkButton(
                right_box,
                text="🔄 Reload Sheets",
                width=115,
                fg_color="#2E7D32",
                hover_color="#1B5E20",
                text_color="white",
                font=ctk.CTkFont(size=11, weight="bold"),
                command=lambda: self.reload_spreadsheet_data(show_msg=True)
            )
            reload_btn.pack(side="right", padx=6)

    def toggle_mode(self):
        if self.mode_switch.get() == 1:
            ctk.set_appearance_mode("Dark")
        else:
            ctk.set_appearance_mode("Light")

    def open_spreadsheets_folder(self):
        """Opens the directory containing customers and goods spreadsheets."""
        try:
            if sys.platform == 'darwin':
                subprocess.run(["open", DATA_DIR])
            elif sys.platform == 'win32':
                os.startfile(DATA_DIR)
            else:
                subprocess.run(["xdg-open", DATA_DIR])
        except Exception as e:
            messagebox.showerror("Folder Error", f"Could not open spreadsheets directory: {e}")

    def reload_spreadsheet_data(self, show_msg=False):
        """Reloads customers and goods and refreshes UI."""
        try:
            self.customers_data = get_customers()
            self.goods_data = get_goods()

            cust_names = list(self.customers_data.keys())
            goods_names = list(self.goods_data.keys())

            # Update customer dropdown
            current_cust = self.cust_dropdown.get()
            self.cust_dropdown.configure(values=cust_names)
            if current_cust in cust_names:
                self.cust_dropdown.set(current_cust)
            elif cust_names:
                self.cust_dropdown.set(cust_names[0])
                self.on_customer_change(cust_names[0])

            # Update goods dropdowns and auto-fetch rates
            for i, row in enumerate(self.item_rows):
                cur_item = row['desc'].get()
                row['desc'].configure(values=goods_names)
                if cur_item in goods_names:
                    row['desc'].set(cur_item)
                elif goods_names:
                    row['desc'].set(goods_names[min(i, len(goods_names) - 1)])
                # Update rate
                selected_good = row['desc'].get()
                self.fetch_and_apply_rate(i, selected_good)

            # Update live preview
            self.update_estimated_preview()

            if show_msg:
                src_str = "spreadsheets" if USE_DYNAMIC_SPREADSHEETS else "static in-code config"
                messagebox.showinfo(
                    "Data Reloaded",
                    f"Successfully loaded data from {src_str}:\n• {len(cust_names)} Customers\n• {len(goods_names)} Goods with rates.\n\nChanges are now active!"
                )
        except Exception as e:
            messagebox.showerror("Reload Error", f"Failed to reload data: {e}")

    def create_main_content(self):
        """Main split layout: Form inputs on the left (scrollable), Breakdown preview on the right."""
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(fill="both", expand=True, padx=15, pady=4)

        # Left Column - Form Inputs (Scrollable to prevent any display cutoff)
        left_col = ctk.CTkScrollableFrame(main_frame, corner_radius=10)
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=4)

        # ==========================================
        # 1. Invoice Metadata Section
        # ==========================================
        meta_title = ctk.CTkLabel(left_col, text="1. Invoice Metadata", font=ctk.CTkFont(size=14, weight="bold"))
        meta_title.pack(anchor="w", padx=12, pady=(8, 4))

        meta_row = ctk.CTkFrame(left_col, fg_color="transparent")
        meta_row.pack(fill="x", padx=12, pady=(0, 6))

        # Invoice Number Input
        inv_box = ctk.CTkFrame(meta_row, fg_color="transparent")
        inv_box.pack(side="left", fill="x", expand=True, padx=(0, 5))
        ctk.CTkLabel(inv_box, text="Invoice No (Input):", font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w")
        self.inv_entry = ctk.CTkEntry(inv_box, placeholder_text="e.g. 19")
        self.inv_entry.insert(0, str(self.suggested_inv_num))
        self.inv_entry.pack(fill="x", pady=(2, 0))

        # Date Input
        date_box = ctk.CTkFrame(meta_row, fg_color="transparent")
        date_box.pack(side="right", fill="x", expand=True, padx=(5, 0))
        ctk.CTkLabel(date_box, text="Date (DD/MM/YYYY):", font=ctk.CTkFont(size=11, weight="bold")).pack(anchor="w")
        
        date_input_subrow = ctk.CTkFrame(date_box, fg_color="transparent")
        date_input_subrow.pack(fill="x", pady=(2, 0))
        
        today_str = datetime.now().strftime("%d/%m/%Y")
        self.date_entry = ctk.CTkEntry(date_input_subrow, placeholder_text="DD/MM/YYYY")
        self.date_entry.insert(0, today_str)
        self.date_entry.pack(side="left", fill="x", expand=True, padx=(0, 4))

        cal_btn = ctk.CTkButton(
            date_input_subrow,
            text="📅",
            width=36,
            fg_color="#0D3B66",
            hover_color="#1A2530",
            command=self.open_calendar
        )
        cal_btn.pack(side="right")

        # Customer Dropdown & Card
        cust_box = ctk.CTkFrame(left_col, fg_color="transparent")
        cust_box.pack(fill="x", padx=12, pady=(0, 4))
        
        cust_hdr_row = ctk.CTkFrame(cust_box, fg_color="transparent")
        cust_hdr_row.pack(fill="x")
        cust_hdr_text = "Customer (from Spreadsheet):" if USE_DYNAMIC_SPREADSHEETS else "Customer:"
        ctk.CTkLabel(cust_hdr_row, text=cust_hdr_text, font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", anchor="w")
        
        cust_keys = list(self.customers_data.keys())
        self.cust_dropdown = ctk.CTkOptionMenu(
            cust_box,
            values=cust_keys,
            command=self.on_customer_change,
            fg_color="#0D3B66",
            button_color="#1A2530",
            button_hover_color="#2575FC"
        )
        self.cust_dropdown.pack(fill="x", pady=(2, 0))

        # Customer Info Card
        self.cust_card = ctk.CTkFrame(left_col, fg_color=("#EAECEE", "#1E2A38"), corner_radius=6)
        self.cust_card.pack(fill="x", padx=12, pady=(4, 10))

        self.cust_trade_lbl = ctk.CTkLabel(self.cust_card, text="", font=ctk.CTkFont(size=12, weight="bold"), anchor="w")
        self.cust_trade_lbl.pack(fill="x", padx=8, pady=(4, 1))

        self.cust_gstin_lbl = ctk.CTkLabel(self.cust_card, text="", font=ctk.CTkFont(size=10), text_color=("#444444", "#A0AEC0"), anchor="w")
        self.cust_gstin_lbl.pack(fill="x", padx=8, pady=(0, 1))

        self.cust_addr_lbl = ctk.CTkLabel(self.cust_card, text="", font=ctk.CTkFont(size=10), text_color=("#555555", "#CBD5E0"), wraplength=420, justify="left", anchor="w")
        self.cust_addr_lbl.pack(fill="x", padx=8, pady=(0, 4))

        # ==========================================
        # 2. Goods & Rate Auto-Fetch Section
        # ==========================================
        goods_title_row = ctk.CTkFrame(left_col, fg_color="transparent")
        goods_title_row.pack(fill="x", padx=12, pady=(4, 2))
        
        goods_hdr_text = "2. Goods & Rates (Auto-Fetched from Sheet)" if USE_DYNAMIC_SPREADSHEETS else "2. Goods & Rates (Fixed Rates)"
        ctk.CTkLabel(goods_title_row, text=goods_hdr_text, font=ctk.CTkFont(size=14, weight="bold")).pack(side="left")
        ctk.CTkLabel(goods_title_row, text="Rate Fixed: 15.25", font=ctk.CTkFont(size=10, weight="bold"), text_color="#28a745").pack(side="right", padx=5)

        # Table Header Row in GUI
        tbl_hdr = ctk.CTkFrame(left_col, fg_color=("#D5D8DC", "#2C3E50"), corner_radius=4)
        tbl_hdr.pack(fill="x", padx=12, pady=(0, 4))

        ctk.CTkLabel(tbl_hdr, text="Description of Goods", font=ctk.CTkFont(size=11, weight="bold"), width=160, anchor="w").pack(side="left", padx=5, pady=3)
        ctk.CTkLabel(tbl_hdr, text="Quantity (mtrs)", font=ctk.CTkFont(size=11, weight="bold"), width=110, anchor="e").pack(side="left", padx=5, pady=3)
        ctk.CTkLabel(tbl_hdr, text="Rate (Auto)", font=ctk.CTkFont(size=11, weight="bold"), width=95, anchor="e").pack(side="left", padx=5, pady=3)

        self.item_rows = []
        goods_keys = list(self.goods_data.keys())

        for i in range(3):
            row_frame = ctk.CTkFrame(left_col, fg_color="transparent")
            row_frame.pack(fill="x", padx=12, pady=2)

            desc_om = ctk.CTkOptionMenu(
                row_frame,
                values=goods_keys,
                width=160,
                command=lambda val, idx=i: self.fetch_and_apply_rate(idx, val)
            )
            desc_om.pack(side="left", padx=(0, 5))

            qty_var = tk.StringVar()
            qty_var.trace_add("write", lambda *_: self.update_estimated_preview())

            qty_ent = ctk.CTkEntry(row_frame, textvariable=qty_var, placeholder_text="Qty (mtrs)", width=110)
            qty_ent.pack(side="left", padx=5)

            # Rate Entry: Auto-fetched from spreadsheet, styled as read-only
            rate_ent = ctk.CTkEntry(
                row_frame,
                placeholder_text="Rate (Rs)",
                width=95,
                fg_color=("#F0F3F4", "#2A363F"),
                text_color=("#1A5276", "#5DADE2")
            )
            rate_ent.pack(side="left", padx=5)

            self.item_rows.append({
                'desc': desc_om,
                'qty_var': qty_var,
                'qty_ent': qty_ent,
                'rate_ent': rate_ent
            })

        # ==========================================
        # 3. Target Bill Reverse Calculation Section
        # ==========================================
        target_helper_frame = ctk.CTkFrame(left_col, fg_color=("#E5E8E8", "#212F3D"), corner_radius=6)
        target_helper_frame.pack(fill="x", padx=12, pady=(8, 8))

        ctk.CTkLabel(
            target_helper_frame,
            text="Target Bill Reverse Calculation:",
            font=ctk.CTkFont(size=11, weight="bold")
        ).pack(side="left", padx=(8, 4), pady=6)
        
        self.target_amt_entry = ctk.CTkEntry(target_helper_frame, placeholder_text="e.g. 10000", width=105)
        self.target_amt_entry.pack(side="left", padx=4, pady=6)
        # Bind Return key to quick calculate
        self.target_amt_entry.bind("<Return>", lambda e: self.autofill_from_target())

        calc_qty_btn = ctk.CTkButton(
            target_helper_frame,
            text="⚡ Calculate Qty (Keep Rate Fixed)",
            width=165,
            fg_color="#0D3B66",
            hover_color="#1A2530",
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self.autofill_from_target
        )
        calc_qty_btn.pack(side="left", padx=6, pady=6)

        # ==========================================
        # 4. "Estimated Final Amount" Preview & Edit Section
        # ==========================================
        self.create_estimated_preview_section(left_col)

        # ==========================================
        # 5. Main Generate Button
        # ==========================================
        self.gen_btn = ctk.CTkButton(
            left_col,
            text="⚡ Generate PDF Invoice",
            font=ctk.CTkFont(size=15, weight="bold"),
            height=44,
            fg_color="#2575FC",
            hover_color="#1A5AD7",
            command=self.generate_bill
        )
        self.gen_btn.pack(fill="x", padx=12, pady=(10, 12))

        # ==========================================
        # Right Column - Output & Breakdown Preview
        # ==========================================
        right_col = ctk.CTkFrame(main_frame, corner_radius=10)
        right_col.pack(side="right", fill="both", expand=True, padx=(8, 0), pady=4)

        preview_title = ctk.CTkLabel(
            right_col,
            text="Tax Invoice Summary Preview",
            font=ctk.CTkFont(size=15, weight="bold")
        )
        preview_title.pack(anchor="w", padx=15, pady=(10, 6))

        # Preview Text Box / Table
        self.preview_box = ctk.CTkTextbox(
            right_col,
            font=ctk.CTkFont(family="Courier", size=11),
            wrap="none"
        )
        self.preview_box.pack(fill="both", expand=True, padx=15, pady=(0, 8))
        self.preview_box.insert("1.0", "Fill out the Invoice No, Date, Customer, and Goods.\n"
                                      "The item rate is fixed from the spreadsheet (15.25).\n"
                                      "Enter Target Bill (e.g. 10,000) to reverse calculate quantity,\n"
                                      "or edit quantity directly to view the Estimated Final Amount.\n"
                                      "Click 'Generate PDF Invoice' when ready.")
        self.preview_box.configure(state="disabled")

        # Action Buttons Box (Open PDF / Open Folder)
        action_row = ctk.CTkFrame(right_col, fg_color="transparent")
        action_row.pack(fill="x", padx=15, pady=(0, 10))

        self.open_pdf_btn = ctk.CTkButton(
            action_row,
            text="📄 Open Generated PDF",
            fg_color="#28a745",
            hover_color="#218838",
            state="disabled",
            command=self.open_pdf
        )
        self.open_pdf_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.open_folder_btn = ctk.CTkButton(
            action_row,
            text="📁 Open Invoices Folder",
            fg_color="#17a2b8",
            hover_color="#138496",
            command=self.open_folder
        )
        self.open_folder_btn.pack(side="right", fill="x", expand=True, padx=(4, 0))

    def create_estimated_preview_section(self, parent):
        """Creates the 'Estimated Final Amount' preview and edit card."""
        preview_card = ctk.CTkFrame(
            parent,
            fg_color=("#F2F4F4", "#1A252F"),
            corner_radius=8,
            border_width=1,
            border_color=("#BDC3C7", "#34495E")
        )
        preview_card.pack(fill="x", padx=12, pady=(4, 8))

        # Header Title
        hdr_box = ctk.CTkFrame(preview_card, fg_color="transparent")
        hdr_box.pack(fill="x", padx=10, pady=(8, 4))

        ctk.CTkLabel(
            hdr_box,
            text="📊 Estimated Final Amount Preview & Edit",
            font=ctk.CTkFont(size=13, weight="bold")
        ).pack(side="left")

        # Quick Adjust Buttons Bar
        adjust_bar = ctk.CTkFrame(hdr_box, fg_color="transparent")
        adjust_bar.pack(side="right")

        ctk.CTkLabel(adjust_bar, text="Quick Adjust:", font=ctk.CTkFont(size=10)).pack(side="left", padx=(0, 4))
        
        btn_m1 = ctk.CTkButton(
            adjust_bar, text="-1 m", width=36, height=22, font=ctk.CTkFont(size=10),
            fg_color="#7F8C8D", hover_color="#616A6B",
            command=lambda: self.adjust_quantity_step(-1.0)
        )
        btn_m1.pack(side="left", padx=1)

        btn_p1 = ctk.CTkButton(
            adjust_bar, text="+1 m", width=36, height=22, font=ctk.CTkFont(size=10),
            fg_color="#2980B9", hover_color="#1F618D",
            command=lambda: self.adjust_quantity_step(1.0)
        )
        btn_p1.pack(side="left", padx=1)

        btn_m01 = ctk.CTkButton(
            adjust_bar, text="-0.1", width=36, height=22, font=ctk.CTkFont(size=10),
            fg_color="#7F8C8D", hover_color="#616A6B",
            command=lambda: self.adjust_quantity_step(-0.1)
        )
        btn_m01.pack(side="left", padx=1)

        btn_p01 = ctk.CTkButton(
            adjust_bar, text="+0.1", width=36, height=22, font=ctk.CTkFont(size=10),
            fg_color="#2980B9", hover_color="#1F618D",
            command=lambda: self.adjust_quantity_step(0.1)
        )
        btn_p01.pack(side="left", padx=1)

        # Breakdown Grid Table
        grid_frame = ctk.CTkFrame(preview_card, fg_color=("#EAEDED", "#212F3D"), corner_radius=6)
        grid_frame.pack(fill="x", padx=10, pady=(2, 6))

        # Row 1: Quantity & Rate
        r1 = ctk.CTkFrame(grid_frame, fg_color="transparent")
        r1.pack(fill="x", padx=8, pady=(4, 1))
        self.est_qty_lbl = ctk.CTkLabel(r1, text="Total Quantity: 0.00 mtrs", font=ctk.CTkFont(size=11, weight="bold"), anchor="w")
        self.est_qty_lbl.pack(side="left", fill="x", expand=True)
        self.est_rate_lbl = ctk.CTkLabel(r1, text="Item Rate: Fixed (15.25)", font=ctk.CTkFont(size=11), anchor="e")
        self.est_rate_lbl.pack(side="right")

        # Row 2: Taxable & GST
        r2 = ctk.CTkFrame(grid_frame, fg_color="transparent")
        r2.pack(fill="x", padx=8, pady=(1, 1))
        self.est_taxable_lbl = ctk.CTkLabel(r2, text="Taxable Value: ₹ 0.00", font=ctk.CTkFont(size=11), anchor="w")
        self.est_taxable_lbl.pack(side="left", fill="x", expand=True)
        self.est_gst_lbl = ctk.CTkLabel(r2, text="GST 5%: ₹ 0.00", font=ctk.CTkFont(size=11), anchor="e")
        self.est_gst_lbl.pack(side="right")

        # Row 3: Round off & Target Difference
        r3 = ctk.CTkFrame(grid_frame, fg_color="transparent")
        r3.pack(fill="x", padx=8, pady=(1, 4))
        self.est_roundoff_lbl = ctk.CTkLabel(r3, text="Round Off: ₹ 0.00", font=ctk.CTkFont(size=10), text_color=("#566573", "#A6ACAF"), anchor="w")
        self.est_roundoff_lbl.pack(side="left", fill="x", expand=True)
        self.est_diff_lbl = ctk.CTkLabel(r3, text="", font=ctk.CTkFont(size=10, weight="bold"), anchor="e")
        self.est_diff_lbl.pack(side="right")

        # Big Estimated Final Amount Banner
        final_box = ctk.CTkFrame(
            preview_card,
            fg_color=("#D4EFDF", "#194D33"),
            corner_radius=6,
            border_width=1,
            border_color=("#27AE60", "#2ECC71")
        )
        final_box.pack(fill="x", padx=10, pady=(2, 8))

        ctk.CTkLabel(
            final_box,
            text="ESTIMATED FINAL AMOUNT:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#145A32", "#A9DFBF")
        ).pack(side="left", padx=10, pady=6)

        self.est_net_lbl = ctk.CTkLabel(
            final_box,
            text="₹ 0.00",
            font=ctk.CTkFont(size=19, weight="bold"),
            text_color=("#196F3D", "#2ECC71")
        )
        self.est_net_lbl.pack(side="right", padx=12, pady=6)

    def create_history_section(self):
        """Session History log frame at the bottom."""
        history_frame = ctk.CTkFrame(self, corner_radius=10)
        history_frame.pack(fill="x", padx=15, pady=(2, 10))

        lbl = ctk.CTkLabel(history_frame, text="Session Invoices History Log:", font=ctk.CTkFont(weight="bold"))
        lbl.pack(anchor="w", padx=15, pady=(4, 2))

        self.history_box = ctk.CTkTextbox(history_frame, height=55, font=ctk.CTkFont(size=11))
        self.history_box.pack(fill="x", padx=15, pady=(0, 6))
        self.history_box.insert("1.0", "No invoices generated yet in this session.")
        self.history_box.configure(state="disabled")

    def fetch_and_apply_rate(self, row_idx, selected_good):
        """Fetches the rate from goods spreadsheet and populates the rate field."""
        if selected_good in self.goods_data:
            rate_val = self.goods_data[selected_good].get('rate', 15.25)
        else:
            rate_val = 15.25

        rate_ent = self.item_rows[row_idx]['rate_ent']
        rate_ent.configure(state="normal")
        rate_ent.delete(0, tk.END)
        rate_ent.insert(0, f"{rate_val:.2f}")
        rate_ent.configure(state="readonly")

        self.update_estimated_preview()

    def set_default_item_inputs(self):
        """Sets default sample goods, quantities, and rates matching initial state."""
        defaults = [
            {'desc': 'Off White Ultra', 'qty': '410.00'},
            {'desc': 'Sea Green Ultra', 'qty': '420.00'},
            {'desc': 'Pink Ultra', 'qty': '410.00'}
        ]
        goods_keys = list(self.goods_data.keys())

        for i in range(3):
            # Pick valid good
            if i < len(defaults) and defaults[i]['desc'] in goods_keys:
                good_choice = defaults[i]['desc']
            elif goods_keys:
                good_choice = goods_keys[min(i, len(goods_keys) - 1)]
            else:
                good_choice = "Good"

            self.item_rows[i]['desc'].set(good_choice)
            self.fetch_and_apply_rate(i, good_choice)

            # Set quantity
            default_q = defaults[i]['qty'] if i < len(defaults) else "0.00"
            self.item_rows[i]['qty_var'].set(default_q)

    def open_calendar(self):
        DatePickerWindow(self, self.date_entry)

    def on_customer_change(self, choice):
        data = self.customers_data.get(choice, {})
        self.cust_trade_lbl.configure(text=f"Trade: {data.get('trade_name', '')}")
        self.cust_gstin_lbl.configure(text=f"GSTIN: {data.get('gstin', '')}")
        self.cust_addr_lbl.configure(text=f"Address: {data.get('address', '')}")

    def autofill_from_target(self):
        """
        Reverse calculates Quantity from Target Final Bill keeping item rate(s) FIXED.
        Updates the quantity fields and triggers estimated preview update.
        """
        amt_str = self.target_amt_entry.get().replace(",", "").strip()
        if not amt_str:
            messagebox.showwarning("Target Amount Required", "Please enter a target bill amount (e.g. 10000).")
            return

        try:
            target_amount = float(amt_str)
            if target_amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Amount", "Please enter a valid positive numeric amount (e.g. 10000).")
            return

        self._target_amount_val = target_amount

        # Check how many rows have valid quantities or if user wants 1 item vs 3 items
        active_items = []
        for i in range(3):
            desc = self.item_rows[i]['desc'].get().strip()
            r_str = self.item_rows[i]['rate_ent'].get().strip()
            try:
                rate = float(r_str)
            except ValueError:
                rate = 15.25
            
            # Check existing quantity in row
            q_str = self.item_rows[i]['qty_var'].get().strip()
            try:
                q_val = float(q_str) if q_str else 0.0
            except ValueError:
                q_val = 0.0

            active_items.append({'index': i, 'description': desc, 'rate': rate, 'current_qty': q_val})

        try:
            # If only row 0 has a positive qty and others are 0/empty, calculate for row 0
            # Otherwise distribute across all active rows
            non_zero_rows = [it for it in active_items if it['current_qty'] > 0]
            if len(non_zero_rows) == 1:
                target_rows = non_zero_rows
            else:
                target_rows = active_items

            items_to_calc = [{'description': it['description'], 'rate': it['rate']} for it in target_rows]
            distributed = distribute_target_to_items(target_amount, items_to_calc)

            # Apply calculated quantities back to corresponding rows
            for target_it, dist_res in zip(target_rows, distributed):
                row_idx = target_it['index']
                self.item_rows[row_idx]['qty_var'].set(f"{dist_res['qty']:.2f}")

            # If only 1 row was calculated, zero out remaining rows
            if len(target_rows) == 1:
                target_idx = target_rows[0]['index']
                for i in range(3):
                    if i != target_idx:
                        self.item_rows[i]['qty_var'].set("0.00")

            self.update_estimated_preview()

        except Exception as e:
            messagebox.showerror("Reverse Calculation Error", f"Failed to calculate quantity: {e}")

    def adjust_quantity_step(self, delta):
        """Micro-adjusts the primary active quantity by delta and updates preview."""
        # Find first non-zero row or row 0
        for i in range(3):
            try:
                cur_q = float(self.item_rows[i]['qty_var'].get().strip())
                if cur_q > 0 or i == 0:
                    new_q = max(0.01, round(cur_q + delta, 2))
                    self.item_rows[i]['qty_var'].set(f"{new_q:.2f}")
                    break
            except ValueError:
                continue
        self.update_estimated_preview()

    def update_estimated_preview(self):
        """Calculates live GST breakdown and updates the Estimated Final Amount preview."""
        raw_items = []
        tot_qty = 0.0

        for i in range(3):
            desc = self.item_rows[i]['desc'].get().strip()
            q_str = self.item_rows[i]['qty_var'].get().strip()
            r_str = self.item_rows[i]['rate_ent'].get().strip()

            try:
                qty = float(q_str) if q_str else 0.0
                rate = float(r_str) if r_str else 15.25
            except ValueError:
                continue

            if qty > 0 and rate > 0:
                raw_items.append({'description': desc, 'qty': qty, 'rate': rate})
                tot_qty += qty

        if not raw_items:
            self.est_qty_lbl.configure(text="Total Quantity: 0.00 mtrs")
            self.est_taxable_lbl.configure(text="Taxable Value: ₹ 0.00")
            self.est_gst_lbl.configure(text="GST 5%: ₹ 0.00")
            self.est_roundoff_lbl.configure(text="Round Off: ₹ 0.00")
            self.est_net_lbl.configure(text="₹ 0.00")
            self.est_diff_lbl.configure(text="")
            return

        try:
            items, summary = calculate_from_items(raw_items)
            net_amt = summary['net_after_tax']

            self.est_qty_lbl.configure(text=f"Total Quantity: {tot_qty:,.2f} mtrs ({len(raw_items)} item{'s' if len(raw_items)>1 else ''})")
            
            # Show rate description
            if len(raw_items) == 1:
                self.est_rate_lbl.configure(text=f"Item Rate: ₹ {raw_items[0]['rate']:.2f} / mtr")
            else:
                self.est_rate_lbl.configure(text=f"Rates: Fixed (₹ {raw_items[0]['rate']:.2f})")

            self.est_taxable_lbl.configure(text=f"Taxable Value: ₹ {summary['total_before_tax']:,.2f}")
            tot_gst = summary['cgst_amount'] + summary['sgst_amount']
            self.est_gst_lbl.configure(text=f"GST 5%: ₹ {tot_gst:,.2f} (CGST {summary['cgst_amount']:,.2f} + SGST {summary['sgst_amount']:,.2f})")
            
            sign = "+" if summary['round_off'] >= 0 else ""
            self.est_roundoff_lbl.configure(text=f"Round Off: {sign}₹ {summary['round_off']:.2f}")
            self.est_net_lbl.configure(text=f"₹ {net_amt:,.2f}")

            # Check target difference if target was entered
            target_str = self.target_amt_entry.get().replace(",", "").strip()
            if target_str:
                try:
                    t_val = float(target_str)
                    diff = round(net_amt - t_val, 2)
                    diff_sign = "+" if diff > 0 else ""
                    if diff == 0:
                        self.est_diff_lbl.configure(text="Target Match: Exact (Diff ₹ 0.00)", text_color="#2ECC71")
                    else:
                        self.est_diff_lbl.configure(text=f"Diff from Target: {diff_sign}₹ {diff:,.2f}", text_color="#E67E22")
                except ValueError:
                    self.est_diff_lbl.configure(text="")
            else:
                self.est_diff_lbl.configure(text="")

        except Exception:
            pass

    def generate_bill(self):
        """Core logic triggered when clicking 'Generate PDF Invoice'."""
        inv_no_str = self.inv_entry.get().strip()
        date_str = self.date_entry.get().strip()
        customer_alias = self.cust_dropdown.get().strip()

        # Validation
        if not inv_no_str:
            messagebox.showerror("Invalid Input", "Please enter an invoice number.")
            return

        if not date_str:
            messagebox.showerror("Invalid Input", "Please specify a valid date (DD/MM/YYYY).")
            return

        customer_data = self.customers_data.get(customer_alias)
        if not customer_data:
            messagebox.showerror("Invalid Customer", "Selected customer data is missing.")
            return

        # Collect active item inputs
        raw_items = []
        for i in range(3):
            desc = self.item_rows[i]['desc'].get().strip()
            q_str = self.item_rows[i]['qty_var'].get().strip()
            r_str = self.item_rows[i]['rate_ent'].get().strip()

            if not desc or not q_str:
                continue

            try:
                qty = float(q_str)
                rate = float(r_str)
                if qty > 0 and rate > 0:
                    raw_items.append({
                        'description': desc,
                        'qty': qty,
                        'rate': rate
                    })
            except ValueError:
                messagebox.showerror("Invalid Item Value", f"Quantity and Rate for row #{i+1} must be positive numbers.")
                return

        if not raw_items:
            messagebox.showerror("No Items", "Please specify at least one valid item with positive quantity.")
            return

        # Calculate GST Breakdown
        try:
            items, summary = calculate_from_items(raw_items)
        except Exception as e:
            messagebox.showerror("Calculation Error", f"Failed to calculate breakdown: {e}")
            return

        # Format Invoice Filename
        safe_inv_str = "".join(c if c.isalnum() else "_" for c in inv_no_str)
        safe_date_str = date_str.replace("/", "_").replace("-", "_")
        filename = f"Invoice_{safe_inv_str}_Sell_{safe_date_str}.pdf"
        filepath = os.path.join(INVOICES_DIR, filename)

        try:
            generate_pdf_invoice(
                filepath,
                inv_no_str,
                date_str,
                customer_data,
                items,
                summary
            )
        except Exception as e:
            messagebox.showerror("PDF Generation Error", f"Failed to generate PDF invoice: {e}")
            return

        # Update tracker if numeric invoice number
        if inv_no_str.isdigit():
            num_val = int(inv_no_str)
            save_invoice_number(num_val)
            self.suggested_inv_num = num_val + 1

        self.last_generated_pdf = filepath
        self.open_pdf_btn.configure(state="normal")

        # Update Preview Box
        self.update_preview_display(inv_no_str, date_str, customer_alias, customer_data, items, summary, filename)

        # Update Session History Log
        self.add_history_log(inv_no_str, date_str, customer_alias, summary['net_after_tax'], filename)

        # Success Dialog
        messagebox.showinfo(
            "Invoice Generated Successfully",
            f"Tax Invoice #{inv_no_str} generated successfully!\n\nNet Amount: Rs. {summary['net_after_tax']:,.2f}\nFile saved to:\n{filename}"
        )

    def update_preview_display(self, inv_no, date_str, cust_alias, cust_data, items, summary, filename):
        self.preview_box.configure(state="normal")
        self.preview_box.delete("1.0", tk.END)

        lines = [
            "=" * 60,
            f" TAX INVOICE: {inv_no} ({date_str})",
            "=" * 60,
            f"BUYER    : {cust_alias} ({cust_data['trade_name']})",
            f"GSTIN    : {cust_data['gstin']}",
            "-" * 60,
            f"{'SR':<3} | {'DESCRIPTION':<18} | {'QTY(mtrs)':>9} | {'RATE':>7} | {'TAXABLE VAL':>11}",
            "-" * 60
        ]

        for item in items:
            lines.append(
                f"{item['sr_no']:<3} | {item['description']:<18} | {item['qty']:>9.2f} | {item['rate']:>7.2f} | {item['taxable_value']:>11.2f}"
            )

        lines.extend([
            "-" * 60,
            f"Total Amount Before Tax : Rs. {summary['total_before_tax']:>12.2f}",
            f"Add: CGST 2.5%          : Rs. {summary['cgst_amount']:>12.2f}",
            f"Add: SGST 2.5%          : Rs. {summary['sgst_amount']:>12.2f}",
            f"Taxable Amount          : Rs. {summary['taxable_amount']:>12.2f}",
            f"Round Off (+/-)         : Rs. {summary['round_off']:>12.2f}",
            "=" * 60,
            f"NET AMOUNT AFTER TAX    : Rs. {summary['net_after_tax']:>12.2f}",
            "=" * 60,
            f"Stamp & Signature       : [J. S. TEXTILE Composite Attached]",
            f"Saved PDF Filename      : {filename}"
        ])

        self.preview_box.insert("1.0", "\n".join(lines))
        self.preview_box.configure(state="disabled")

    def add_history_log(self, inv_no, date_str, cust_alias, net_amt, filename):
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = f"[{timestamp}] Invoice #{inv_no} | Date: {date_str} | Customer: {cust_alias} | Net: Rs. {net_amt:,.2f} | File: {filename}"
        self.session_history.append(entry)

        self.history_box.configure(state="normal")
        self.history_box.delete("1.0", tk.END)
        self.history_box.insert("1.0", "\n".join(reversed(self.session_history)))
        self.history_box.configure(state="disabled")

    def open_pdf(self):
        """Opens the last generated PDF in system viewer."""
        if self.last_generated_pdf and os.path.exists(self.last_generated_pdf):
            try:
                if sys.platform == 'darwin':
                    subprocess.run(["open", self.last_generated_pdf])
                elif sys.platform == 'win32':
                    os.startfile(self.last_generated_pdf)
                else:
                    subprocess.run(["xdg-open", self.last_generated_pdf])
            except Exception as e:
                messagebox.showerror("Open File Error", f"Could not open PDF file: {e}")
        else:
            messagebox.showwarning("File Not Found", "No PDF file has been generated yet.")

    def open_folder(self):
        """Opens the directory containing generated invoices."""
        try:
            if sys.platform == 'darwin':
                subprocess.run(["open", INVOICES_DIR])
            elif sys.platform == 'win32':
                os.startfile(INVOICES_DIR)
            else:
                subprocess.run(["xdg-open", INVOICES_DIR])
        except Exception as e:
            messagebox.showerror("Error", f"Could not open directory: {e}")


def main():
    app = BillingAppGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
