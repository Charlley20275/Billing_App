import os
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm

from config import (
    SELLER_INFO, BANK_DETAILS, TERMS_OF_DELIVERY, DECLARATION_TEXT,
    STAMP_ORIG_PATH, SIGNATURE_ORIG_PATH, STAMP_SIGNATURE_PATH
)

def num_to_words_indian(num):
    """Converts a number to Indian Currency Format in words."""
    units = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
             "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
             "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
    
    def convert_below_thousand(n):
        if n == 0:
            return ""
        elif n < 20:
            return units[n]
        elif n < 100:
            return tens[n // 10] + (" " + units[n % 10] if n % 10 != 0 else "")
        else:
            return units[n // 100] + " Hundred" + (" " + convert_below_thousand(n % 100) if n % 100 != 0 else "")

    def convert_number(n):
        if n == 0:
            return "Zero"
        res = ""
        if n >= 10000000: # Crore
            res += convert_number(n // 10000000) + " Crore "
            n %= 10000000
        if n >= 100000: # Lakh
            res += convert_below_thousand(n // 100000) + " Lakh "
            n %= 100000
        if n >= 1000: # Thousand
            res += convert_below_thousand(n // 1000) + " Thousand "
            n %= 1000
        if n > 0:
            res += convert_below_thousand(n)
        return res.strip()

    rupees = int(num)
    paise = int(round((num - rupees) * 100))
    
    words = convert_number(rupees) + " Rupees Only"
    if paise > 0:
        words = convert_number(rupees) + " Rupees and " + convert_number(paise) + " Paise Only"
    return words

def create_composite_stamp_signature():
    """
    Creates a composite image placing the signature proportionate to the rubber stamp,
    with 'J. S. TEXTILE' above and 'Proprietor' below the signature.
    """
    if not (os.path.exists(STAMP_ORIG_PATH) and os.path.exists(SIGNATURE_ORIG_PATH)):
        return None
        
    try:
        stamp = PILImage.open(STAMP_ORIG_PATH).convert('RGBA')
        sig = PILImage.open(SIGNATURE_ORIG_PATH).convert('RGBA')

        # Transparent background for stamp (white > 200)
        stamp_pix = stamp.load()
        sw, sh = stamp.size
        for x in range(sw):
            for y in range(sh):
                r, g, b, a = stamp_pix[x, y]
                if r > 200 and g > 200 and b > 200:
                    stamp_pix[x, y] = (255, 255, 255, 0)

        # Transparent background for signature (white > 190)
        sig_pix = sig.load()
        gw, gh = sig.size
        for x in range(gw):
            for y in range(gh):
                r, g, b, a = sig_pix[x, y]
                if r > 190 and g > 190 and b > 190:
                    sig_pix[x, y] = (255, 255, 255, 0)

        # Scale down stamp so it is proportionate to signature
        # In target invoice: stamp width is roughly 54% of signature width
        target_stamp_w = int(gw * 0.54)
        target_stamp_h = int(sh * (target_stamp_w / sw))
        stamp_resized = stamp.resize((target_stamp_w, target_stamp_h), PILImage.Resampling.LANCZOS)

        cw = int(gw * 1.15)
        ch = int(target_stamp_h * 1.1)
        canvas = PILImage.new('RGBA', (cw, ch), (255, 255, 255, 0))

        # Position stamp towards the right
        stamp_x = cw - target_stamp_w - 15
        stamp_y = 5
        canvas.paste(stamp_resized, (stamp_x, stamp_y), stamp_resized)

        # Position signature across the middle
        sig_x = cw - gw - 25
        sig_y = int((ch - gh) / 2) + 5
        canvas.paste(sig, (sig_x, sig_y), sig)

        # Crop to tight non-transparent bounding box with 4px padding
        alpha = canvas.split()[3]
        bbox = alpha.getbbox()
        if bbox:
            pad = 4
            canvas = canvas.crop((
                max(0, bbox[0] - pad),
                max(0, bbox[1] - pad),
                min(canvas.width, bbox[2] + pad),
                min(canvas.height, bbox[3] + pad)
            ))

        canvas.save(STAMP_SIGNATURE_PATH, 'PNG')
        return STAMP_SIGNATURE_PATH
    except Exception as e:
        print(f"Error creating composite stamp signature: {e}")
        return None

def generate_pdf_invoice(filepath, invoice_no_str, date_str, customer_data, items, summary):
    """
    Generates a PDF invoice that precisely replicates the user's template.
    All outer widths are strictly set to 194mm (90mm + 104mm).
    """
    doc = SimpleDocTemplate(
        filepath,
        pagesize=A4,
        leftMargin=8 * mm,
        rightMargin=8 * mm,
        topMargin=8 * mm,
        bottomMargin=8 * mm
    )
    
    styles = getSampleStyleSheet()
    
    # Custom Typography Styles matching template format
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=15,
        alignment=1, # Center
        textColor=colors.black
    )
    
    small_text = ParagraphStyle(
        'SmallText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10.5,
        textColor=colors.black
    )
    
    small_bold = ParagraphStyle(
        'SmallBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10.5,
        textColor=colors.black
    )

    cell_center = ParagraphStyle(
        'CellCenter',
        parent=small_text,
        alignment=1
    )

    cell_right = ParagraphStyle(
        'CellRight',
        parent=small_text,
        alignment=2
    )

    cell_bold_right = ParagraphStyle(
        'CellBoldRight',
        parent=small_bold,
        alignment=2
    )

    cell_bold_center = ParagraphStyle(
        'CellBoldCenter',
        parent=small_bold,
        alignment=1
    )

    story = []
    
    # 1. Main Title Header Cell (Full 194mm width)
    title_table = Table(
        [[Paragraph("<b>TAX INVOICE</b>", title_style)]],
        colWidths=[194 * mm]
    )
    title_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    story.append(title_table)
    
    # 2. Seller Info & Metadata Grid (Upper Box: 90mm + 104mm = 194mm)
    seller_p = Paragraph(
        f"<b>{SELLER_INFO['company_name']}</b><br/>"
        f"Prop. - {SELLER_INFO['proprietor']}<br/>"
        f"{SELLER_INFO['address']}<br/>"
        f"MOB: {SELLER_INFO['mobile']}<br/><br/>"
        f"GSTIN: {SELLER_INFO['gstin']}",
        small_text
    )
    
    # Right Metadata sub-table
    meta_sub_data = [
        [Paragraph("Invoice No", small_text), Paragraph(f"<b>{invoice_no_str}</b>", cell_right),
         Paragraph("Date", small_text), Paragraph(f"<b>{date_str}</b>", cell_right)],
        [Paragraph("Reverse Charge", small_text), Paragraph("", cell_right),
         Paragraph("State", small_text), Paragraph(f"<b>{SELLER_INFO['state']}</b>", cell_right)],
        [Paragraph("State Code", small_text), Paragraph(f"<b>{SELLER_INFO['state_code']}</b>", cell_right),
         Paragraph("Challan no", small_text), Paragraph("", cell_right)],
        [Paragraph("Transportation Mode", small_text), Paragraph("", cell_right),
         Paragraph("Vehicle no", small_text), Paragraph("", cell_right)],
        [Paragraph("Date of supply", small_text), Paragraph("", cell_right),
         Paragraph("Place of Supply", small_text), Paragraph("", cell_right)],
    ]
    
    meta_sub_table = Table(meta_sub_data, colWidths=[33 * mm, 19 * mm, 24 * mm, 28 * mm])
    meta_sub_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, colors.black),
        ('LINEBELOW', (0, 0), (-1, -2), 0.5, colors.black),
        ('LINEAFTER', (1, 0), (1, -1), 0.5, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    
    upper_grid = Table(
        [[seller_p, meta_sub_table]],
        colWidths=[90 * mm, 104 * mm]
    )
    upper_grid.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 1, colors.black),
        ('TOPPADDING', (0, 0), (0, 0), 4),
        ('BOTTOMPADDING', (0, 0), (0, 0), 4),
        ('LEFTPADDING', (0, 0), (0, 0), 4),
        ('RIGHTPADDING', (0, 0), (0, 0), 4),
        ('TOPPADDING', (1, 0), (1, 0), 0),
        ('BOTTOMPADDING', (1, 0), (1, 0), 0),
        ('LEFTPADDING', (1, 0), (1, 0), 0),
        ('RIGHTPADDING', (1, 0), (1, 0), 0),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(upper_grid)
    
    # 3. Buyer & Terms Section (90mm + 104mm = 194mm)
    buyer_p = Paragraph(
        f"Buyer<br/>"
        f"<b>{customer_data['trade_name']}</b><br/>"
        f"{customer_data['address']}<br/>"
        f"GTSIN: {customer_data['gstin']}",
        small_text
    )
    
    terms_formatted = TERMS_OF_DELIVERY.replace("\n", "<br/>")
    terms_p = Paragraph(
        f"<b><font size=8.5>Terms of Delivery</font></b><br/>"
        f"{terms_formatted}",
        small_text
    )
    
    buyer_terms_grid = Table(
        [[buyer_p, terms_p]],
        colWidths=[90 * mm, 104 * mm]
    )
    buyer_terms_grid.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 1, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(buyer_terms_grid)
    
    # 4. Items Table (12+48+18+28+22+20+46 = 194mm)
    # Header: "Quantity (mtrs)" as requested
    headers = [
        Paragraph("Sr no.", cell_bold_center),
        Paragraph("Description of goods", small_bold),
        Paragraph("HSN/SAC", cell_bold_center),
        Paragraph("Quantity (mtrs)", cell_bold_right),
        Paragraph("Rate", cell_bold_right),
        Paragraph("Discount", cell_bold_center),
        Paragraph("Taxable Value", cell_bold_right)
    ]
    
    items_data = [headers]
    row_heights = [18]
    tot_qty = 0.0
    tot_taxable = 0.0
    
    for item in items:
        tot_qty += item['qty']
        tot_taxable += item['taxable_value']
        items_data.append([
            Paragraph(str(item['sr_no']), cell_bold_center),
            Paragraph(f"<b>{item['description']}</b>", small_text),
            Paragraph(str(item['hsn_sac']), cell_center),
            Paragraph(f"<b>{item['qty']:.2f}</b>", cell_bold_right),
            Paragraph(f"<b>{item['rate']:.2f}</b>", cell_bold_right),
            Paragraph(str(item['discount']), cell_center),
            Paragraph(f"<b>{item['taxable_value']:.2f}</b>", cell_bold_right)
        ])
        row_heights.append(15)
        
    # Calculate filler row height to match standard taller A4 portrait proportions
    target_items_table_h = 380
    used_height = 18 + len(items) * 15 + 16
    filler_height = max(30, target_items_table_h - used_height)

    # Blank filler row below listed goods (no horizontal grid lines; only vertical column dividers)
    items_data.append([
        Paragraph("", cell_center),
        Paragraph("", small_text),
        Paragraph("", cell_center),
        Paragraph("", cell_right),
        Paragraph("", cell_right),
        Paragraph("", cell_center),
        Paragraph("", cell_right)
    ])
    row_heights.append(filler_height)
        
    # Subtotal Row
    items_data.append([
        Paragraph("", cell_center),
        Paragraph("", small_text),
        Paragraph("", cell_center),
        Paragraph("", cell_right),
        Paragraph("", cell_right),
        Paragraph("<b>TOTAL</b>", cell_bold_center),
        Paragraph(f"<b>{summary['total_before_tax']:.2f}</b>", cell_bold_right)
    ])
    row_heights.append(16)
    
    items_table = Table(
        items_data,
        colWidths=[12 * mm, 48 * mm, 18 * mm, 28 * mm, 22 * mm, 20 * mm, 46 * mm],
        rowHeights=row_heights
    )
    items_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('LINEBEFORE', (0, 0), (-1, -1), 0.5, colors.black),
        ('LINEAFTER', (0, 0), (-1, -1), 0.5, colors.black),
        ('LINEBELOW', (0, 0), (-1, 0), 0.5, colors.black),      # Header bottom divider
        ('LINEABOVE', (0, -1), (-1, -1), 0.5, colors.black),    # Subtotal top divider
        ('LINEBELOW', (0, -1), (-1, -1), 1, colors.black),      # Subtotal bottom divider
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    story.append(items_table)
    
    # 5. Summary & Tax Calculations Section (90mm + 104mm = 194mm)
    words_text = num_to_words_indian(summary['net_after_tax'])
    words_p = Paragraph(
        f"Total invoice Amount in Words:<br/>"
        f"<i>{words_text}</i>",
        small_text
    )
    
    bank_p = Paragraph(
        f"<b>Bank Details:</b><br/>"
        f"Bank Name: &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<b>{BANK_DETAILS['bank_name']}</b><br/>"
        f"Bank A/C Name: &nbsp;&nbsp;<b>{BANK_DETAILS['account_no']}</b><br/>"
        f"IFSC Code: &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<b>{BANK_DETAILS['ifsc_code']}</b>",
        small_text
    )
    
    left_summary_table = Table(
        [
            [words_p],
            [bank_p]
        ],
        colWidths=[90 * mm]
    )
    left_summary_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 1, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    
    # Right Tax Table (64mm + 40mm = 104mm)
    tax_rows = [
        [Paragraph("Total Amount Before Tax:", small_text), Paragraph(f"{summary['total_before_tax']:.2f}", cell_right)],
        [Paragraph("Add: CGST 2.5%", small_text), Paragraph(f"{summary['cgst_amount']:.2f}", cell_right)],
        [Paragraph("Add SGST 2.5%", small_text), Paragraph(f"{summary['sgst_amount']:.2f}", cell_right)],
        [Paragraph("Add: IGST 5%", small_text), Paragraph(f"{summary['igst_amount']:.2f}", cell_right)],
        [Paragraph("Taxable Amount", small_text), Paragraph(f"{summary['taxable_amount']:.2f}", cell_right)],
        [Paragraph("Round Off (+/-)", small_text), Paragraph(f"{summary['round_off']:.2f}", cell_right)],
        [Paragraph("<b>Net Amount After Tax</b>", small_bold), Paragraph(f"<b>{summary['net_after_tax']:.2f}</b>", cell_bold_right)],
    ]
    right_tax_table = Table(tax_rows, colWidths=[64 * mm, 40 * mm])
    right_tax_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))
    
    bottom_summary_grid = Table(
        [[left_summary_table, right_tax_table]],
        colWidths=[90 * mm, 104 * mm]
    )
    bottom_summary_grid.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(bottom_summary_grid)
    
    # 6. Declaration & Stamp / Signature Section (90mm + 104mm = 194mm)
    dec_p = Paragraph(
        f"<b>Declaration</b><br/>"
        f"{DECLARATION_TEXT}",
        small_text
    )
    
    # Prepare Signatory Cell with Composite Stamp Signature Image
    signatory_elements = [
        Paragraph("<b>For JS TEXTILE</b>", cell_bold_center),
        Spacer(1, 1 * mm)
    ]
    
    comp_path = create_composite_stamp_signature()
    if comp_path and os.path.exists(comp_path):
        stamp_sig_img = RLImage(comp_path, width=48 * mm, height=14.1 * mm)
        stamp_sig_img.hAlign = 'RIGHT'
        signatory_elements.append(stamp_sig_img)
    else:
        signatory_elements.append(Spacer(1, 15 * mm))
        
    signatory_elements.append(Spacer(1, 1.5 * mm))
    signatory_table = Table(
        [[Paragraph("Authorised Signatory", small_text), Paragraph("", cell_bold_right)]],
        colWidths=[48 * mm, 48 * mm]
    )
    signatory_table.setStyle(TableStyle([
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    signatory_elements.append(signatory_table)
    
    footer_sign_grid = Table(
        [[dec_p, signatory_elements]],
        colWidths=[90 * mm, 104 * mm]
    )
    footer_sign_grid.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.black),
        ('INNERGRID', (0, 0), (-1, -1), 1, colors.black),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    story.append(footer_sign_grid)

    doc.build(story)
    return filepath
