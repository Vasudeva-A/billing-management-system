import io
from decimal import Decimal
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT

from core.models import ShopSetting


def generate_invoice_pdf(invoice):
    """
    Generate professional A4 GST Tax Invoice PDF using ReportLab.
    Returns bytes buffer ready for HTTP HttpResponse download.
    """
    buffer = io.BytesIO()
    shop = ShopSetting.get_settings()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#0f172a'),
        alignment=TA_LEFT
    )

    shop_meta_style = ParagraphStyle(
        'ShopMeta',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#475569')
    )

    invoice_header_style = ParagraphStyle(
        'InvoiceHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        alignment=TA_RIGHT,
        textColor=colors.HexColor('#1e293b')
    )

    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#2563eb')
    )

    cell_style = ParagraphStyle(
        'CellRegular',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#1e293b')
    )

    cell_bold = ParagraphStyle(
        'CellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#0f172a')
    )

    cell_right = ParagraphStyle(
        'CellRight',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        alignment=TA_RIGHT,
        textColor=colors.HexColor('#1e293b')
    )

    story = []

    # 1. Top Header: Shop Brand (Left) vs Tax Invoice Banner (Right)
    header_data = [
        [
            Paragraph(f"<b>{shop.shop_name}</b><br/><font size=8>{shop.tagline}</font>", title_style),
            Paragraph(f"<font color='#2563eb' size=14><b>TAX INVOICE</b></font><br/><b>Invoice No:</b> {invoice.invoice_number}<br/><b>Date:</b> {invoice.invoice_date.strftime('%d-%m-%Y %I:%M %p')}", invoice_header_style)
        ]
    ]
    header_table = Table(header_data, colWidths=[105 * mm, 75 * mm])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(header_table)

    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cbd5e1'), spaceBefore=4, spaceAfter=8))

    # 2. Shop Details & Customer Details Box
    seller_text = f"""
    <b>Address:</b> {shop.address}, {shop.city}, {shop.state} - {shop.pincode}<br/>
    <b>Phone:</b> {shop.phone_number} | <b>Email:</b> {shop.email}<br/>
    <b>GSTIN:</b> {shop.gstin or 'URP (Unregistered)'}
    """
    
    buyer_text = f"""
    <b>Billed To:</b> {invoice.customer_name}<br/>
    <b>Phone:</b> {invoice.customer_mobile or 'Walk-in'}<br/>
    <b>Address:</b> {invoice.customer_address or 'Counter Sale'}<br/>
    <b>GSTIN:</b> {invoice.customer_gstin or 'Unregistered Consumer'}
    """

    meta_table = Table([
        [
            Paragraph("<b>SELLER / SUPPLIER DETAILS</b>", section_heading),
            Paragraph("<b>BUYER / RECIPIENT DETAILS</b>", section_heading)
        ],
        [
            Paragraph(seller_text, shop_meta_style),
            Paragraph(buyer_text, shop_meta_style)
        ]
    ], colWidths=[90 * mm, 90 * mm])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f8fafc')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 10))

    # 3. Invoice Line Items Table
    item_rows = [
        [
            Paragraph("<b>#</b>", cell_bold),
            Paragraph("<b>Product Description</b>", cell_bold),
            Paragraph("<b>Unit</b>", cell_bold),
            Paragraph("<b>Qty</b>", cell_bold),
            Paragraph("<b>Rate (₹)</b>", cell_bold),
            Paragraph("<b>GST %</b>", cell_bold),
            Paragraph("<b>Amount (₹)</b>", ParagraphStyle('HRight', parent=cell_bold, alignment=TA_RIGHT))
        ]
    ]

    for idx, itm in enumerate(invoice.items.all(), 1):
        item_rows.append([
            Paragraph(str(idx), cell_style),
            Paragraph(f"<b>{itm.product_name}</b><br/><font size=7 color='#64748b'>SKU: {itm.product_sku or '-'}</font>", cell_style),
            Paragraph(itm.unit, cell_style),
            Paragraph(f"{itm.quantity}", cell_style),
            Paragraph(f"{itm.unit_price:.2f}", cell_style),
            Paragraph(f"{itm.gst_percentage:.0f}%", cell_style),
            Paragraph(f"{itm.total_amount:.2f}", cell_right)
        ])

    items_table = Table(
        item_rows,
        colWidths=[8 * mm, 74 * mm, 18 * mm, 18 * mm, 20 * mm, 18 * mm, 24 * mm]
    )
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('TOPPADDING', (0, 0), (-1, 0), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 1), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 8))

    # 4. Totals and Financial Summary Table
    summary_data = [
        [Paragraph("<b>Subtotal (Excl. Tax):</b>", cell_style), Paragraph(f"₹ {invoice.subtotal:.2f}", cell_right)],
        [Paragraph(f"<b>Discount ({invoice.get_discount_type_display()}):</b>", cell_style), Paragraph(f"- ₹ {invoice.discount_amount:.2f}", cell_right)],
        [Paragraph("<b>Total GST Tax:</b>", cell_style), Paragraph(f"+ ₹ {invoice.tax_amount:.2f}", cell_right)],
        [Paragraph("<b>Round Off:</b>", cell_style), Paragraph(f"₹ {invoice.round_off:.2f}", cell_right)],
        [Paragraph("<font size=10><b>GRAND TOTAL:</b></font>", cell_bold), Paragraph(f"<font size=10 color='#2563eb'><b>₹ {invoice.final_amount:.2f}</b></font>", cell_right)],
        [Paragraph("<b>Amount Received:</b>", cell_style), Paragraph(f"₹ {invoice.paid_amount:.2f}", cell_right)],
        [Paragraph("<b>Balance Due:</b>", cell_style), Paragraph(f"₹ {invoice.balance_amount:.2f}", cell_right)],
    ]

    # Payment Status Badge
    summary_table = Table(summary_data, colWidths=[40 * mm, 35 * mm])
    summary_table.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('BACKGROUND', (0, 4), (-1, 4), colors.HexColor('#f1f5f9')),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))

    payment_info = f"""
    <b>Payment Mode:</b> {invoice.get_payment_method_display()}<br/>
    <b>Status:</b> <b>{invoice.get_payment_status_display()}</b><br/>
    <b>Ref / UPI:</b> {invoice.payment_reference or 'N/A'}<br/>
    <br/>
    <b>Terms & Conditions:</b><br/>
    {shop.terms_and_conditions.replace(chr(10), '<br/>')}
    """

    bottom_block = Table([
        [
            Paragraph(payment_info, shop_meta_style),
            summary_table
        ]
    ], colWidths=[105 * mm, 75 * mm])
    bottom_block.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(bottom_block)
    story.append(Spacer(1, 14))

    # 5. Signatory Footer
    sign_block = Table([
        [
            Paragraph(f"<font size=8 color='#64748b'>{shop.receipt_footer_note}</font>", shop_meta_style),
            Paragraph("<b>For " + shop.shop_name + "</b><br/><br/><br/>______________________<br/>Authorized Signatory", ParagraphStyle('Sign', parent=cell_bold, alignment=TA_RIGHT))
        ]
    ], colWidths=[110 * mm, 70 * mm])
    sign_block.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'BOTTOM'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(sign_block)

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
